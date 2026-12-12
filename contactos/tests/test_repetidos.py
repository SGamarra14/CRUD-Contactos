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

PROVEEDOR = {"tipo": "proveedor", "tipo_documento": "ruc", "razon_social": "Servicios S.A.C."}


@fotos_en_memoria
class ServicioTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()

    def crear(self, confirmar_repetido=False, **cambios):
        return services.crear_contacto(
            **datos_de_contacto(**cambios),
            usuario=self.usuario,
            ip="203.0.113.5",
            confirmar_repetido=confirmar_repetido,
        )

    def test_en_el_mismo_tipo_no_se_puede_repetir_ni_confirmando(self):
        existente = guardar_contacto(self.usuario)
        casos = [
            ("cliente", "cliente"),
            ("cliente", "ambos"),
            ("ambos", "cliente"),
            ("ambos", "proveedor"),
            ("ambos", "ambos"),
            ("proveedor", "ambos"),
            ("proveedor", "proveedor"),
        ]
        antes = fotos_guardadas()
        for tipo_existente, tipo in casos:
            Contacto.objects.update(tipo=tipo_existente)
            with self.subTest(existente=tipo_existente, nuevo=tipo):
                with self.assertRaises(services.DocumentoOcupado) as contexto:
                    self.crear(tipo=tipo, confirmar_repetido=True)
                self.assertEqual(list(contexto.exception.contactos), [existente])
        self.assertEqual(Contacto.objects.count(), 1)
        self.assertEqual(fotos_guardadas(), antes)

    def test_dos_proveedores_no_pueden_compartir_un_ruc(self):
        self.crear(**PROVEEDOR, numero_documento="20123456786")
        with self.assertRaises(services.DocumentoOcupado):
            self.crear(**PROVEEDOR, numero_documento="20123456786", confirmar_repetido=True)

    def test_en_otro_tipo_sin_confirmar_no_guarda_e_indica_quien_lo_tiene(self):
        existente = guardar_contacto(self.usuario)
        antes = fotos_guardadas()
        with self.assertRaises(services.DocumentoRepetido) as contexto:
            self.crear(tipo="proveedor")
        self.assertEqual(list(contexto.exception.contactos), [existente])
        self.assertEqual(Contacto.objects.count(), 1)
        self.assertEqual(fotos_guardadas(), antes)

    def test_cualquier_usuario_puede_confirmar_y_guardar(self):
        guardar_contacto(self.usuario)
        self.crear(tipo="proveedor", confirmar_repetido=True)
        self.assertEqual(Contacto.objects.filter(numero_documento="12345678").count(), 2)

    def test_un_contacto_eliminado_no_impide_usar_su_documento(self):
        guardar_contacto(self.usuario, deleted_at=timezone.now())
        self.crear()

    def test_entre_proveedores_advierte_de_un_dni_y_el_ruc_que_lo_contiene(self):
        guardar_contacto(self.usuario, tipo="proveedor")
        for tipo in ("proveedor", "ambos"):
            Contacto.objects.update(tipo=tipo)
            with self.subTest(existente=tipo), self.assertRaises(services.DocumentoRepetido):
                self.crear(**PROVEEDOR, numero_documento="10123456781")

        Contacto.objects.update(**PROVEEDOR, numero_documento="10123456781")
        for tipo in ("proveedor", "ambos"):
            with self.subTest(nuevo=tipo), self.assertRaises(services.DocumentoRepetido):
                self.crear(tipo=tipo)
        self.crear(tipo="proveedor", confirmar_repetido=True)

    def test_el_dni_de_un_cliente_y_un_ruc_que_lo_contiene_no_generan_advertencia(self):
        cliente = guardar_contacto(self.usuario)
        self.crear(**PROVEEDOR, numero_documento="10123456781")
        cliente.delete()
        self.crear()

    def test_documentos_distintos_no_generan_advertencia(self):
        guardar_contacto(self.usuario)
        self.crear(numero_documento="12345679")
        self.crear(**PROVEEDOR, numero_documento="20123456786")


@fotos_en_memoria
class PeticionDirectaTests(TestCase):
    """Envía los datos al servidor sin pasar por la pantalla ni por su JavaScript."""

    def setUp(self):
        self.usuario = crear_usuario()
        self.client.force_login(self.usuario)
        self.existente = guardar_contacto(self.usuario, nombres="Luis", apellidos="Paredes")

    def enviar(self, **cambios):
        datos = {"tipo": "proveedor", **cambios}
        return self.client.post("/contactos/nuevo/", formulario_enviado(**datos))

    def test_en_el_mismo_tipo_explica_el_impedimento_sin_permitir_confirmar(self):
        respuesta = self.enviar(tipo="cliente", confirmar_repetido="dni:12345678")
        self.assertContains(respuesta, "ya lo tiene otro contacto del mismo tipo")
        self.assertContains(respuesta, "Luis Paredes")
        self.assertContains(respuesta, f'href="/contactos/{self.existente.pk}/"')
        self.assertNotContains(respuesta, 'name="confirmar_repetido"')
        self.assertContains(respuesta, 'value="Quispe"')
        self.assertEqual(Contacto.objects.count(), 1)

    def test_sin_confirmar_muestra_la_advertencia_y_no_guarda(self):
        respuesta = self.enviar()
        self.assertContains(respuesta, "Luis Paredes")
        self.assertContains(respuesta, f'href="/contactos/{self.existente.pk}/"')
        self.assertContains(respuesta, 'name="confirmar_repetido" value="dni:12345678"')
        self.assertContains(respuesta, 'value="Quispe"')
        self.assertEqual(Contacto.objects.count(), 1)

    def test_con_la_confirmacion_guarda(self):
        respuesta = self.enviar(confirmar_repetido="dni:12345678")
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Contacto.objects.count(), 2)

    def test_confirmar_otro_documento_no_vale(self):
        for valor in ("dni:87654321", "on", "true"):
            with self.subTest(valor=valor):
                self.assertContains(self.enviar(confirmar_repetido=valor), "ya está registrado")
        self.assertEqual(Contacto.objects.count(), 1)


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
            except (services.DocumentoOcupado, services.DocumentoRepetido) as error:
                return type(error).__name__
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=len(tipos)) as hilos:
            return sorted(hilos.map(crear, tipos))

    def test_en_el_mismo_tipo_solo_se_guarda_uno(self):
        resultados = self.crear_a_la_vez("cliente", "cliente", "cliente")
        self.assertEqual(resultados, ["DocumentoOcupado", "DocumentoOcupado", "guardado"])

    def test_en_otro_tipo_el_segundo_recibe_la_advertencia(self):
        resultados = self.crear_a_la_vez("cliente", "proveedor")
        self.assertEqual(resultados, ["DocumentoRepetido", "guardado"])
