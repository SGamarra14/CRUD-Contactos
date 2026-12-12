from django.contrib.sessions.models import Session
from django.test import Client, TestCase

from cuentas.models import AuditoriaCuenta
from cuentas.tests.utiles import CONTRASENA, crear_admin, crear_usuario

NUEVA = "Otra-Clave-De-Prueba-37"


class AdminContrasenaTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.cuenta = crear_usuario()
        self.client.force_login(self.admin)

    def cambiar(self, cuenta, cliente=None, **cambios):
        datos = {"password1": NUEVA, "password2": NUEVA, **cambios}
        ruta = f"/admin/cuentas/usuario/{cuenta.pk}/password/"
        return (cliente or self.client).post(ruta, datos, follow=True)

    def test_se_llega_desde_la_ficha_de_la_cuenta(self):
        ficha = f"/admin/cuentas/usuario/{self.cuenta.pk}/change/"
        self.assertContains(self.client.get(ficha), 'href="../password/"')
        pagina = self.client.get(f"/admin/cuentas/usuario/{self.cuenta.pk}/password/")
        self.assertContains(pagina, 'name="password2"')
        self.assertNotContains(pagina, 'name="usable_password"')

    def test_cambia_la_de_otra_cuenta_y_cierra_sus_sesiones(self):
        cliente = Client()
        cliente.force_login(self.cuenta)
        pagina = self.cambiar(self.cuenta)
        self.assertContains(pagina, "Se cambió la contraseña de usuario@example.com")
        self.assertRedirects(cliente.get("/contactos/"), "/entrar/?next=/contactos/")
        self.cuenta.refresh_from_db()
        self.assertTrue(self.cuenta.check_password(NUEVA))
        registro = AuditoriaCuenta.objects.get()
        self.assertEqual(
            (registro.accion, registro.cuenta, registro.actor),
            ("cambiar_contrasena", self.cuenta, self.admin),
        )

    def test_cambiar_la_propia_cierra_tambien_la_sesion_actual(self):
        Client().force_login(self.admin)
        self.assertRedirects(self.cambiar(self.admin), "/entrar/")
        # Solo queda la sesión anónima que guarda el token de seguridad de /entrar/, si la hay.
        self.assertFalse(
            [s for s in Session.objects.all() if "_auth_user_id" in s.get_decoded()]
        )

    def test_explica_los_errores_y_no_cambia_nada(self):
        casos = [
            ({"password1": "Corta-91", "password2": "Corta-91"}, "10 caracteres"),
            ({"password1": "password123", "password2": "password123"}, "demasiado común"),
            ({"password2": "Otra-Distinta-37"}, "no coinciden"),
            ({"password1": "", "password2": "", "usable_password": "false"}, "obligatorio"),
        ]
        for cambios, mensaje in casos:
            with self.subTest(cambios=cambios):
                self.assertContains(self.cambiar(self.cuenta, **cambios), mensaje)
        self.cuenta.refresh_from_db()
        self.assertTrue(self.cuenta.check_password(CONTRASENA))
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_un_usuario_normal_no_puede_ni_cambiar_la_suya(self):
        cliente = Client()
        cliente.force_login(self.cuenta)
        self.assertEqual(self.cambiar(self.cuenta, cliente).status_code, 403)

    def test_una_cuenta_inexistente_responde_404(self):
        ruta = "/admin/cuentas/usuario/999999/password/"
        datos = {"password1": NUEVA, "password2": NUEVA}
        self.assertEqual(self.client.post(ruta, datos).status_code, 404)
