from django.test import Client, TestCase

from cuentas.models import AuditoriaCuenta, Usuario
from cuentas.tests.utiles import CONTRASENA, crear_admin, crear_usuario

ALTA = "/usuarios/nuevo/"


class AltaTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.client.force_login(self.admin)

    def crear(self, **cambios):
        datos = {
            "email": "Nueva@Example.com",
            "first_name": "Rosa",
            "last_name": "Quispe",
            "password1": CONTRASENA,
            "password2": CONTRASENA,
        }
        return self.client.post(ALTA, {**datos, **cambios}, follow=True)

    def test_un_usuario_nuevo_no_tiene_permisos_y_se_continua_en_su_matriz(self):
        self.assertContains(self.client.get(ALTA), 'name="is_staff"')
        pagina = self.crear()
        cuenta = Usuario.objects.get(email="nueva@example.com")
        self.assertRedirects(pagina, f"/usuarios/{cuenta.pk}/permisos/")
        self.assertContains(pagina, "Se creó la cuenta nueva@example.com.")
        self.assertEqual((cuenta.first_name, cuenta.is_staff), ("Rosa", False))
        self.assertFalse(cuenta.user_permissions.exists())
        registro = AuditoriaCuenta.objects.get()
        self.assertEqual(
            (registro.accion, registro.cuenta, registro.actor, registro.ip),
            ("crear", cuenta, self.admin, "127.0.0.1"),
        )

    def test_la_cuenta_creada_puede_entrar(self):
        self.crear()
        datos = {"username": "nueva@example.com", "password": CONTRASENA}
        self.assertEqual(Client().post("/entrar/", datos).url, "/contactos/")

    def test_un_administrador_nuevo_no_pasa_por_la_matriz(self):
        pagina = self.crear(is_staff="on")
        cuenta = Usuario.objects.get(email="nueva@example.com")
        self.assertTrue(cuenta.is_staff)
        self.assertRedirects(pagina, f"/usuarios/{cuenta.pk}/")

    def test_explica_cada_error_en_su_campo_y_no_crea_nada(self):
        comun, corta = "password123", "Corta-91"
        casos = [
            ("email", {"email": "ADMIN@example.com"}, "Ya existe una cuenta con este correo."),
            ("email", {"email": "sin-arroba"}, "correo electrónico válid"),
            ("password2", {"password1": corta, "password2": corta}, "10 caracteres"),
            ("password2", {"password1": comun, "password2": comun}, "demasiado común"),
            ("password2", {"password2": "Otra-Clave-91"}, "no coinciden"),
            ("first_name", {"first_name": ""}, "obligatorio"),
            ("last_name", {"last_name": " "}, "obligatorio"),
        ]
        for campo, cambios, mensaje in casos:
            with self.subTest(cambios=cambios):
                pagina = self.crear(**cambios)
                self.assertContains(pagina, mensaje)
                self.assertEqual(list(pagina.context["formulario"].errors), [campo])
                self.assertNotContains(pagina, cambios.get("password1", CONTRASENA))
        self.assertEqual(Usuario.objects.count(), 1)
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_no_se_puede_dar_otros_privilegios_a_mano(self):
        self.crear(is_superuser="on", estado="inactivo", user_permissions="1")
        cuenta = Usuario.objects.get(email="nueva@example.com")
        self.assertFalse(cuenta.is_superuser)
        self.assertEqual(cuenta.estado, "activo")
        self.assertFalse(cuenta.user_permissions.exists())


class EdicionTests(TestCase):
    def setUp(self):
        self.admin = crear_admin(first_name="Ana", last_name="Díaz")
        self.cuenta = crear_usuario(first_name="Rosa", last_name="Quispe")
        self.client.force_login(self.admin)

    def editar(self, cuenta, **cambios):
        datos = {"email": cuenta.email, "first_name": "Rosa", "last_name": "Quispe"}
        ruta = f"/usuarios/{cuenta.pk}/editar/"
        return self.client.post(ruta, {**datos, **cambios}, follow=True)

    def guardado(self):
        return Usuario.objects.filter(pk=self.cuenta.pk).values().get()

    def test_corrige_el_correo_y_el_nombre_y_cierra_sus_sesiones(self):
        cliente = Client()
        cliente.force_login(self.cuenta)
        self.assertContains(
            self.client.get(f"/usuarios/{self.cuenta.pk}/editar/"), 'value="Quispe"'
        )
        pagina = self.editar(
            self.cuenta, email="Rosa.Quispe@Example.com", last_name="Quispe Díaz"
        )
        self.assertRedirects(pagina, f"/usuarios/{self.cuenta.pk}/")
        self.assertContains(pagina, "Se guardó la cuenta rosa.quispe@example.com.")
        # Desde ahora entra con el correo nuevo.
        self.assertRedirects(cliente.get("/contactos/"), "/entrar/?next=/contactos/")
        datos = {"username": "rosa.quispe@example.com", "password": CONTRASENA}
        self.assertEqual(Client().post("/entrar/", datos).url, "/contactos/")
        datos["username"] = "usuario@example.com"
        self.assertContains(Client().post("/entrar/", datos), "incorrectos")

        auditoria = self.client.get("/admin/cuentas/auditoriacuenta/")
        self.assertContains(auditoria, "correo: usuario@example.com → rosa.quispe@example.com")
        self.assertContains(auditoria, "apellidos: Quispe → Quispe Díaz")

    def test_quien_edita_sus_propios_datos_vuelve_al_inicio_de_sesion(self):
        pagina = self.editar(self.admin, email="nuevo@example.com")
        self.assertRedirects(pagina, "/entrar/")
        self.assertContains(pagina, "Se guardó la cuenta nuevo@example.com.")

    def test_explica_cada_error_en_su_campo_y_no_cambia_nada(self):
        antes = self.guardado()
        for campo, valor, mensaje in [
            ("email", "ADMIN@example.com", "Ya existe una cuenta con este correo."),
            ("email", "sin-arroba", "correo electrónico válid"),
            ("first_name", " ", "obligatorio"),
            ("last_name", "", "obligatorio"),
        ]:
            with self.subTest(campo=campo, valor=valor):
                pagina = self.editar(self.cuenta, **{campo: valor})
                self.assertContains(pagina, mensaje)
                self.assertEqual(list(pagina.context["formulario"].errors), [campo])
        self.assertEqual(self.guardado(), antes)
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_ignora_el_rol_el_estado_y_la_contrasena(self):
        antes = self.guardado()
        pagina = self.editar(
            self.cuenta, is_staff="on", is_superuser="on", estado="inactivo", password="x"
        )
        self.assertContains(pagina, "Se guardó")
        self.assertEqual(self.guardado(), antes)

    def test_una_cuenta_inexistente_responde_404(self):
        self.assertEqual(self.client.get("/usuarios/999999/editar/").status_code, 404)

    def test_un_usuario_normal_no_puede_ni_con_la_suya(self):
        self.client.force_login(self.cuenta)
        antes = self.guardado()
        self.assertEqual(self.editar(self.cuenta, last_name="Otro").status_code, 403)
        self.assertEqual(self.client.post(ALTA, {}).status_code, 403)
        self.assertEqual(self.guardado(), antes)
