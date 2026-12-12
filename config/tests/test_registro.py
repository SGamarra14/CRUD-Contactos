import io
import logging

from django.conf import settings
from django.test import SimpleTestCase

from config.registro import FormateadorSinDatos


class FormateadorSinDatosTests(SimpleTestCase):
    def registrar(self, funcion):
        """Ejecuta una función que falla y devuelve lo que se escribe en el log."""
        salida = io.StringIO()
        handler = logging.StreamHandler(salida)
        handler.setFormatter(FormateadorSinDatos())
        logger = logging.Logger("prueba")
        logger.addHandler(handler)
        try:
            funcion()
        except Exception:
            logger.exception("No se pudo guardar")
        return salida.getvalue()

    def test_omite_el_mensaje_y_conserva_el_tipo_y_el_lugar(self):
        def falla():
            valor = "12345678"
            raise ValueError(f"Fila rechazada: {valor}")

        texto = self.registrar(falla)
        self.assertNotIn("12345678", texto)
        self.assertIn("No se pudo guardar", texto)
        self.assertIn("ValueError (mensaje omitido)", texto)
        self.assertIn("test_registro.py", texto)

    def test_omite_tambien_los_mensajes_de_las_excepciones_encadenadas(self):
        def falla():
            correo = "rosa@example.com"
            try:
                raise KeyError(correo)
            except KeyError as error:
                raise ValueError(correo) from error

        texto = self.registrar(falla)
        self.assertNotIn("rosa@example.com", texto)
        self.assertIn("KeyError (mensaje omitido)", texto)

    def test_todos_los_logs_de_django_usan_este_formato(self):
        self.assertEqual(logging.getLogger("django").handlers, [])
        formatos = [type(h.formatter) for h in logging.getLogger().handlers]
        self.assertEqual(formatos, [FormateadorSinDatos])
        self.assertEqual(settings.LOGGING["root"]["handlers"], ["consola"])
