from django.test import TestCase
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

    def test_sin_confirmar_no_guarda_e_indica_quien_lo_tiene(self):
        existente = guardar_contacto(self.usuario)
        antes = fotos_guardadas()
        with self.assertRaises(services.DocumentoRepetido) as contexto:
            self.crear()
        self.assertEqual(list(contexto.exception.contactos), [existente])
        self.assertEqual(Contacto.objects.count(), 1)
        self.assertEqual(fotos_guardadas(), antes)

    def test_cualquier_usuario_puede_confirmar_y_guardar(self):
        guardar_contacto(self.usuario)
        self.crear(confirmar_repetido=True)
        self.assertEqual(Contacto.objects.filter(numero_documento="12345678").count(), 2)

    def test_un_contacto_eliminado_no_genera_advertencia(self):
        guardar_contacto(self.usuario, deleted_at=timezone.now())
        self.crear()

    def test_un_dni_y_el_ruc_que_lo_contiene_cuentan_como_repetidos(self):
        guardar_contacto(self.usuario, numero_documento="12345678")
        with self.assertRaises(services.DocumentoRepetido):
            self.crear(**PROVEEDOR, numero_documento="10123456781")

        Contacto.objects.update(**PROVEEDOR, numero_documento="10123456781")
        with self.assertRaises(services.DocumentoRepetido):
            self.crear(numero_documento="12345678")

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
        return self.client.post("/contactos/nuevo/", formulario_enviado(**cambios))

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
