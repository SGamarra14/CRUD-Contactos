import io
import logging
from unittest.mock import patch

from django.db import IntegrityError
from django.test import Client, TestCase

from contactos import services
from contactos.models import Contacto
from contactos.tests.utiles import formulario_enviado, fotos_en_memoria
from cuentas.tests.utiles import crear_usuario

DOCUMENTO = "1234567"
TELEFONO = "987654321"
CORREO = "Rosa@example.com"


@fotos_en_memoria
class LogsSinDatosPersonalesTests(TestCase):
    """PostgreSQL incluye la fila rechazada en su mensaje de error. No debe llegar al log.

    Para provocar un error real, se anula la limpieza de un dato: llega inválido a la base de datos
    y una restricción lo rechaza.
    """

    def setUp(self):
        self.usuario = crear_usuario()

    def crear(self, cliente):
        return cliente.post("/contactos/nuevo/", formulario_enviado())

    def test_un_error_de_la_base_de_datos_no_escribe_los_datos_rechazados(self):
        documento_invalido = {
            "nombres": "Rosa",
            "apellidos": "Quispe",
            "tipo": "cliente",
            "tipo_documento": "dni",
            "numero_documento": DOCUMENTO,
            "razon_social": "",
        }
        casos = [
            ("_limpiar_datos", documento_invalido, DOCUMENTO),
            ("_limpiar_telefonos", {TELEFONO: {"pais": "PE", "tipo": "movil"}}, TELEFONO),
            ("_limpiar_correos", [CORREO], CORREO),
        ]
        for funcion, invalido, dato in casos:
            with self.subTest(dato=dato), patch.object(services, funcion, return_value=invalido):
                # El mensaje original sí lo contiene; si no, esta prueba no demostraría nada.
                cliente = Client()
                cliente.force_login(self.usuario)
                with self.assertRaises(IntegrityError) as contexto:
                    self.crear(cliente)
                self.assertIn(dato, str(contexto.exception))

                cliente.raise_request_exception = False
                (manejador,) = logging.getLogger().handlers
                salida = io.StringIO()
                consola = manejador.setStream(salida)
                try:
                    respuesta = self.crear(cliente)
                finally:
                    manejador.setStream(consola)

                self.assertEqual(respuesta.status_code, 500)
                self.assertNotContains(respuesta, dato, status_code=500)
                self.assertIn("IntegrityError (mensaje omitido)", salida.getvalue())
                for texto in (dato, "Quispe", "rosa@example.com"):
                    self.assertNotIn(texto, salida.getvalue())
        self.assertFalse(Contacto.todos.exists())
