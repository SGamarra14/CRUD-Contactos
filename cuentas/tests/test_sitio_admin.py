from django.test import TestCase

from cuentas.models import Usuario
from cuentas.tests.utiles import CONTRASENA, crear_admin, crear_usuario


class SitioAdminTests(TestCase):
    def test_sin_sesion_lleva_a_nuestro_inicio_de_sesion_y_vuelve(self):
        respuesta = self.client.get("/admin/", follow=True)
        self.assertEqual(respuesta.redirect_chain[-1], ("/entrar/?next=/admin/", 302))
        crear_admin()
        respuesta = self.client.post(
            "/entrar/?next=/admin/", {"username": "admin@example.com", "password": CONTRASENA}
        )
        self.assertRedirects(respuesta, "/admin/")

    def test_su_inicio_de_sesion_no_permite_probar_contrasenas(self):
        crear_admin()
        datos = {"username": "admin@example.com", "password": CONTRASENA}
        respuesta = self.client.post("/admin/login/", datos)
        self.assertRedirects(respuesta, "/entrar/?next=/admin/")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_no_redirige_a_otro_sitio_despues_de_entrar(self):
        crear_admin()
        destino = self.client.get("/admin/login/?next=https://malicioso.example/").url
        datos = {"username": "admin@example.com", "password": CONTRASENA}
        self.assertRedirects(
            self.client.post(destino, datos), "/contactos/", fetch_redirect_response=False
        )

    def test_un_usuario_normal_recibe_403(self):
        self.client.force_login(crear_usuario())
        for ruta in ("/admin/", "/admin/login/", "/admin/password_change/", "/admin/no-existe/"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(ruta).status_code, 403)

    def test_quitar_el_rol_rige_en_la_siguiente_peticion(self):
        admin = crear_admin()
        self.client.force_login(admin)
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        Usuario.objects.update(is_staff=False)
        self.assertEqual(self.client.get("/admin/").status_code, 403)

    def test_no_existe_cambiar_mi_contrasena(self):
        self.client.force_login(crear_admin())
        self.assertNotContains(self.client.get("/admin/"), "password_change")
        for ruta in ("/admin/password_change/", "/admin/password_change/done/"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(ruta).status_code, 404)
                self.assertEqual(self.client.post(ruta).status_code, 404)

    def test_el_enlace_a_administracion_solo_lo_ve_un_administrador(self):
        self.client.force_login(crear_usuario())
        self.assertNotContains(self.client.get("/contactos/"), "/admin/")
        self.client.force_login(crear_admin())
        self.assertContains(self.client.get("/contactos/cliente/"), 'href="/admin/"')
