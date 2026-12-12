import os
import subprocess
import sys

from django.conf import settings
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import include, path

from config.ip import obtener_ip
from cuentas.tests.utiles import crear_usuario


def pagina_interna(request):
    return HttpResponse("contenido interno")


# Rutas mínimas para probar la configuración sin depender de las pantallas del proyecto.
urlpatterns = [path("interna/", pagina_interna), path("", include("cuentas.urls"))]


@override_settings(ROOT_URLCONF="config.tests.test_seguridad")
class AccesoPorDefectoTests(TestCase):
    def test_una_vista_sin_marcar_exige_sesion(self):
        respuesta = self.client.get("/interna/")
        self.assertRedirects(
            respuesta, "/entrar/?next=/interna/", fetch_redirect_response=False
        )

    def test_un_envio_sin_sesion_no_recuerda_la_direccion(self):
        respuesta = self.client.post("/interna/")
        self.assertRedirects(respuesta, "/entrar/", fetch_redirect_response=False)

    def test_con_sesion_se_puede_ver(self):
        self.client.force_login(crear_usuario())
        self.assertContains(self.client.get("/interna/"), "contenido interno")

    def test_cabeceras_de_seguridad(self):
        self.client.force_login(crear_usuario())
        respuesta = self.client.get("/interna/")
        self.assertEqual(respuesta["X-Content-Type-Options"], "nosniff")
        self.assertEqual(respuesta["X-Frame-Options"], "DENY")
        self.assertEqual(respuesta["Referrer-Policy"], "same-origin")

    def test_la_cookie_de_sesion_persiste_y_no_es_accesible_desde_javascript(self):
        self.client.force_login(crear_usuario())
        cookie = self.client.get("/interna/").cookies["sessionid"]
        self.assertEqual(cookie["max-age"], settings.SESSION_COOKIE_AGE)
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")


class CookiesSegurasTests(SimpleTestCase):
    def valores(self, debug):
        codigo = (
            "from config import settings as s;"
            "print(s.SESSION_COOKIE_SECURE, s.CSRF_COOKIE_SECURE)"
        )
        resultado = subprocess.run(
            [sys.executable, "-c", codigo],
            cwd=settings.BASE_DIR,
            env={**os.environ, "DEBUG": debug, "SECRET_KEY": "una-clave-propia"},
            capture_output=True,
            text=True,
            check=True,
        )
        return resultado.stdout.split()

    def test_solo_viajan_por_https_fuera_de_desarrollo(self):
        self.assertEqual(self.valores("False"), ["True", "True"])
        self.assertEqual(self.valores("True"), ["False", "False"])


class IpTests(SimpleTestCase):
    def test_ignora_una_cabecera_falsificada(self):
        request = RequestFactory().get(
            "/", REMOTE_ADDR="203.0.113.5", headers={"X-Forwarded-For": "198.51.100.9"}
        )
        self.assertEqual(obtener_ip(request), "203.0.113.5")
