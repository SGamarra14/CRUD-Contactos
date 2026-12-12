from django.contrib.sessions.models import Session
from django.test import Client, RequestFactory, TestCase
from django.urls import resolve
from django.views.debug import SafeExceptionReporterFilter

from cuentas.models import AuditoriaCuenta
from cuentas.tests.utiles import CONTRASENA, crear_admin, crear_usuario

NUEVA = "Otra-Clave-De-Prueba-37"


class ContrasenaTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.cuenta = crear_usuario()
        self.client.force_login(self.admin)

    def ruta(self, cuenta):
        return f"/usuarios/{cuenta.pk}/contrasena/"

    def cambiar(self, cuenta, cliente=None, **cambios):
        datos = {"password1": NUEVA, "password2": NUEVA, **cambios}
        return (cliente or self.client).post(self.ruta(cuenta), datos, follow=True)

    def test_se_llega_desde_la_pagina_de_la_cuenta(self):
        pagina = self.client.get(f"/usuarios/{self.cuenta.pk}/")
        self.assertContains(pagina, f'href="{self.ruta(self.cuenta)}"')
        pagina = self.client.get(self.ruta(self.cuenta))
        self.assertContains(pagina, 'name="password2"')
        # Django permitiría dejar la cuenta sin contraseña.
        self.assertNotContains(pagina, "usable_password")

    def test_cambia_la_de_otra_cuenta_y_cierra_sus_sesiones(self):
        cliente = Client()
        cliente.force_login(self.cuenta)
        pagina = self.cambiar(self.cuenta)
        self.assertRedirects(pagina, f"/usuarios/{self.cuenta.pk}/")
        self.assertContains(pagina, "Se cambió la contraseña de usuario@example.com.")
        self.assertRedirects(cliente.get("/contactos/"), "/entrar/?next=/contactos/")
        self.cuenta.refresh_from_db()
        self.assertTrue(self.cuenta.check_password(NUEVA))
        registro = AuditoriaCuenta.objects.get()
        self.assertEqual(
            (registro.accion, registro.cuenta, registro.actor, registro.ip),
            ("cambiar_contrasena", self.cuenta, self.admin, "127.0.0.1"),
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
                pagina = self.cambiar(self.cuenta, **cambios)
                self.assertContains(pagina, mensaje)
                self.assertNotContains(pagina, cambios.get("password1") or NUEVA)
        self.cuenta.refresh_from_db()
        self.assertTrue(self.cuenta.check_password(CONTRASENA))
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_un_usuario_normal_no_puede_ni_cambiar_la_suya(self):
        cliente = Client()
        cliente.force_login(self.cuenta)
        self.assertEqual(self.cambiar(self.cuenta, cliente).status_code, 403)
        self.cuenta.refresh_from_db()
        self.assertTrue(self.cuenta.check_password(CONTRASENA))

    def test_una_cuenta_inexistente_responde_404(self):
        datos = {"password1": NUEVA, "password2": NUEVA}
        respuesta = self.client.post("/usuarios/999999/contrasena/", datos)
        self.assertEqual(respuesta.status_code, 404)

    def test_los_informes_de_error_ocultan_la_contrasena(self):
        # Distintas, para que la vista muestre el formulario sin guardar nada.
        datos = {"password1": NUEVA, "password2": f"{NUEVA}-9"}
        for ruta in (self.ruta(self.cuenta), "/usuarios/nuevo/"):
            with self.subTest(ruta=ruta):
                peticion = RequestFactory().post(ruta, datos)
                peticion.user = self.admin
                peticion.session = self.client.session
                vista = resolve(ruta)
                vista.func(peticion, *vista.args, **vista.kwargs)
                filtro = SafeExceptionReporterFilter()
                filtro.is_active = lambda _: True
                self.assertNotIn(NUEVA, str(filtro.get_post_parameters(peticion)))
