from concurrent.futures import ThreadPoolExecutor

from django.db import connection
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from contactos import services
from contactos.models import Contacto
from contactos.tests.utiles import (
    datos_de_contacto,
    formulario_enviado,
    fotos_en_memoria,
    fotos_guardadas,
    guardar_contacto,
)
from cuentas.tests.utiles import crear_usuario


@fotos_en_memoria
class ServicioTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()

    def crear(self, **cambios):
        return services.crear_contacto(
            **datos_de_contacto(**cambios), usuario=self.usuario, ip="203.0.113.5"
        )

    def test_en_el_mismo_tipo_no_se_puede_repetir(self):
        guardar_contacto(self.usuario)
        antes = fotos_guardadas()
        for tipo in ("cliente", "proveedor"):
            Contacto.objects.update(tipo=tipo)
            with self.subTest(tipo=tipo):
                with self.assertRaisesMessage(
                    services.DniOcupado, f"Ya existe un {tipo} con este DNI."
                ):
                    self.crear(tipo=tipo)
        self.assertEqual(Contacto.objects.count(), 1)
        self.assertEqual(fotos_guardadas(), antes)

    def test_en_otro_tipo_se_puede_repetir(self):
        guardar_contacto(self.usuario)
        self.crear(tipo="proveedor")
        self.assertEqual(Contacto.objects.filter(dni="12345678").count(), 2)

    def test_un_contacto_eliminado_no_impide_usar_su_dni(self):
        guardar_contacto(self.usuario, deleted_at=timezone.now())
        self.crear()


@fotos_en_memoria
class FormularioTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()
        self.client.force_login(self.usuario)
        self.existente = guardar_contacto(self.usuario, nombres="Luis", apellidos="Paredes")

    def enviar(self, tipo):
        return self.client.post("/contactos/nuevo/", formulario_enviado(tipo=tipo))

    def test_en_el_mismo_tipo_lo_rechaza_sin_decir_quien_tiene_el_dni(self):
        respuesta = self.enviar("cliente")
        self.assertEqual(
            respuesta.context["formulario"].errors, {"dni": ["Ya existe un cliente con este DNI."]}
        )
        self.assertContains(respuesta, "Ya existe un cliente con este DNI.")
        self.assertNotContains(respuesta, "Paredes")
        self.assertNotContains(respuesta, f"/contactos/{self.existente.pk}/")
        self.assertContains(respuesta, 'value="Quispe"')
        self.assertEqual(Contacto.objects.count(), 1)

    def test_en_otro_tipo_lo_guarda_sin_avisar(self):
        respuesta = self.client.post(
            "/contactos/nuevo/", formulario_enviado(tipo="proveedor"), follow=True
        )
        self.assertContains(respuesta, "Contacto creado.")
        self.assertNotContains(respuesta, "Paredes")
        self.assertEqual(Contacto.objects.count(), 2)


@fotos_en_memoria
class GuardadosSimultaneosTests(TransactionTestCase):
    def crear_a_la_vez(self, *tipos):
        usuario = crear_usuario()

        def crear(tipo):
            try:
                services.crear_contacto(
                    **datos_de_contacto(tipo=tipo), usuario=usuario, ip="203.0.113.5"
                )
                return "guardado"
            except services.DniOcupado:
                return "rechazado"
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=len(tipos)) as hilos:
            return sorted(hilos.map(crear, tipos))

    def test_en_el_mismo_tipo_solo_se_guarda_uno(self):
        resultados = self.crear_a_la_vez("cliente", "cliente", "cliente")
        self.assertEqual(resultados, ["guardado", "rechazado", "rechazado"])

    def test_en_otro_tipo_se_guardan_los_dos(self):
        resultados = self.crear_a_la_vez("cliente", "proveedor")
        self.assertEqual(resultados, ["guardado", "guardado"])
