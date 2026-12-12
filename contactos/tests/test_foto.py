from django.test import Client, TestCase
from django.utils import timezone

from contactos import services
from contactos.models import Contacto
from contactos.tests.utiles import (
    bytes_de_imagen,
    crear_editor,
    datos_de_contacto,
    foto,
    fotos_en_memoria,
)
from cuentas.tests.utiles import crear_admin


@fotos_en_memoria
class FotoTests(TestCase):
    def setUp(self):
        self.usuario = crear_editor()
        self.client.force_login(self.usuario)
        self.png = bytes_de_imagen("PNG")
        self.contacto = services.crear_contacto(
            **datos_de_contacto(foto=foto(self.png, nombre="dni-12345678.html")),
            usuario=self.usuario,
            ip="203.0.113.5",
        )
        self.ruta = f"/contactos/{self.contacto.pk}/foto/"

    def test_con_sesion_se_recibe_con_su_tipo_real(self):
        respuesta = self.client.get(self.ruta)
        self.assertEqual(b"".join(respuesta.streaming_content), self.png)
        self.assertEqual(respuesta["Content-Type"], "image/png")
        self.assertEqual(respuesta["X-Content-Type-Options"], "nosniff")
        self.assertEqual(respuesta["Cache-Control"], "private, no-store")

    def test_el_nombre_original_no_se_conserva(self):
        self.assertNotIn("12345678", self.contacto.foto.name)
        self.assertNotIn("12345678", self.client.get(self.ruta)["Content-Disposition"])

    def test_sin_sesion_no_se_ve(self):
        anonimo = Client()
        self.assertRedirects(anonimo.get(self.ruta), f"/entrar/?next={self.ruta}")

    def test_el_archivo_no_tiene_una_direccion_directa(self):
        for prefijo in ("/", "/media/", "/static/"):
            with self.subTest(prefijo=prefijo):
                respuesta = self.client.get(prefijo + self.contacto.foto.name)
                self.assertEqual(respuesta.status_code, 404)

    def test_la_de_un_contacto_eliminado_solo_la_ve_un_administrador(self):
        Contacto.todos.update(deleted_at=timezone.now())
        self.assertEqual(self.client.get(self.ruta).status_code, 404)
        self.client.force_login(crear_admin())
        self.assertEqual(self.client.get(self.ruta).status_code, 200)
