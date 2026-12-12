from django.contrib.admin.models import LogEntry
from django.test import Client, TestCase
from django.utils import timezone

from cuentas.models import AuditoriaCuenta, Usuario
from cuentas.tests.utiles import CONTRASENA, crear_admin, crear_usuario

LISTADO = "/admin/cuentas/usuario/"
ALTA = f"{LISTADO}add/"


class AdminCuentasTests(TestCase):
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

    def accion(self, nombre, *cuentas, cliente=None):
        datos = {"action": nombre, "_selected_action": [c.pk for c in cuentas]}
        return (cliente or self.client).post(LISTADO, datos, follow=True)

    def editar(self, cuenta, **cambios):
        datos = {"email": cuenta.email, "first_name": "Rosa", "last_name": "Quispe", **cambios}
        return self.client.post(f"{LISTADO}{cuenta.pk}/change/", datos, follow=True)

    def cambiar_rol(self, cuenta, es_admin):
        return self.editar(cuenta, **({"is_staff": "on"} if es_admin else {}))

    # --- Alta ---

    def test_la_cuenta_creada_puede_entrar(self):
        self.assertContains(self.client.get(ALTA), "Administrador")
        self.assertContains(self.crear(), "nueva@example.com")
        cuenta = Usuario.objects.get(email="nueva@example.com")
        self.assertEqual((cuenta.first_name, cuenta.is_staff), ("Rosa", False))
        registro = AuditoriaCuenta.objects.get()
        self.assertEqual(
            (registro.accion, registro.cuenta, registro.actor), ("crear", cuenta, self.admin)
        )
        datos = {"username": "nueva@example.com", "password": CONTRASENA}
        self.assertEqual(Client().post("/entrar/", datos).url, "/contactos/")

    def test_se_puede_crear_un_administrador(self):
        self.crear(is_staff="on")
        self.assertTrue(Usuario.objects.get(email="nueva@example.com").is_staff)

    def test_el_alta_explica_los_errores_y_no_crea_nada(self):
        casos = [
            ({"email": "ADMIN@example.com"}, "Ya existe una cuenta con este correo."),
            ({"password1": "Corta-91", "password2": "Corta-91"}, "10 caracteres"),
            ({"password1": "password123", "password2": "password123"}, "demasiado común"),
            ({"password2": "Otra-Clave-91"}, "no coinciden"),
            ({"first_name": ""}, "obligatorio"),
        ]
        for cambios, mensaje in casos:
            with self.subTest(cambios=cambios):
                self.assertContains(self.crear(**cambios), mensaje)
        self.assertEqual(Usuario.objects.count(), 1)

    # --- Estados ---

    def test_las_cuatro_acciones(self):
        cuenta = crear_usuario()
        for nombre, estado in [
            ("bloquear", "bloqueado"),
            ("desbloquear", "activo"),
            ("desactivar", "inactivo"),
            ("reactivar", "activo"),
        ]:
            with self.subTest(accion=nombre):
                self.assertContains(self.accion(nombre, cuenta), "Cuentas")
                cuenta.refresh_from_db()
                self.assertEqual(cuenta.estado, estado)

    def test_con_varias_informa_cada_rechazo_y_hace_las_demas(self):
        bloqueada = crear_usuario(
            "rosa@example.com", estado="bloqueado", bloqueado_at=timezone.now()
        )
        activa = crear_usuario("luis@example.com")
        pagina = self.accion("desbloquear", bloqueada, activa)
        self.assertContains(pagina, "Cuentas desbloqueadas: 1.")
        self.assertContains(pagina, "No se cambió luis@example.com. La cuenta está en estado activo.")

    def test_una_accion_conserva_los_filtros_del_listado(self):
        datos = {"action": "bloquear", "_selected_action": [crear_usuario().pk]}
        ruta = f"{LISTADO}?rol=usuario"
        self.assertRedirects(self.client.post(ruta, datos), ruta)

    def test_el_ultimo_administrador_se_rechaza_con_el_motivo(self):
        for nombre in ("bloquear", "desactivar"):
            with self.subTest(accion=nombre):
                self.assertContains(self.accion(nombre, self.admin), "último administrador")
        self.assertContains(self.cambiar_rol(self.admin, False), "último administrador")
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active and self.admin.is_staff)
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_quien_se_desactiva_a_si_mismo_vuelve_al_inicio_de_sesion(self):
        crear_admin("otra@example.com")
        self.assertRedirects(self.accion("desactivar", self.admin), "/entrar/")

    # --- Rol ---

    def test_dar_y_quitar_el_rol(self):
        cuenta = crear_usuario()
        self.assertContains(self.cambiar_rol(cuenta, True), "Se guardó la cuenta")
        cuenta.refresh_from_db()
        self.assertTrue(cuenta.is_staff)
        self.cambiar_rol(cuenta, False)
        cuenta.refresh_from_db()
        self.assertFalse(cuenta.is_staff)
        acciones = AuditoriaCuenta.objects.filter(accion__endswith="_admin")
        self.assertEqual(acciones.count(), 2)

    def test_quien_se_quita_el_rol_vuelve_a_contactos(self):
        crear_admin("otra@example.com")
        # Con el mismo nombre que envía el formulario, para que solo cambie el rol.
        Usuario.objects.filter(pk=self.admin.pk).update(first_name="Rosa", last_name="Quispe")
        self.assertRedirects(self.cambiar_rol(self.admin, False), "/contactos/")

    # --- Correo y nombre ---

    def test_corregir_el_correo_y_el_nombre(self):
        cuenta = crear_usuario(first_name="Rosa", last_name="Quispe")
        cliente = Client()
        cliente.force_login(cuenta)
        pagina = self.editar(cuenta, email="Rosa.Quispe@Example.com", last_name="Quispe Díaz")
        self.assertContains(pagina, "Se guardó la cuenta rosa.quispe@example.com.")
        # Su sesión se cerró, y desde ahora entra con el correo nuevo.
        self.assertRedirects(cliente.get("/contactos/"), "/entrar/?next=/contactos/")
        datos = {"username": "rosa.quispe@example.com", "password": CONTRASENA}
        self.assertEqual(Client().post("/entrar/", datos).url, "/contactos/")
        datos["username"] = "usuario@example.com"
        self.assertContains(Client().post("/entrar/", datos), "incorrectos")

        auditoria = self.client.get("/admin/cuentas/auditoriacuenta/")
        self.assertContains(auditoria, "correo: usuario@example.com → rosa.quispe@example.com")
        self.assertContains(auditoria, "apellidos: Quispe → Quispe Díaz")

    def test_quien_edita_sus_propios_datos_vuelve_al_inicio_de_sesion(self):
        pagina = self.editar(self.admin, email="nuevo@example.com", is_staff="on")
        self.assertRedirects(pagina, "/entrar/")
        self.assertContains(pagina, "Se guardó la cuenta nuevo@example.com.")

    def test_editar_explica_los_errores_y_no_cambia_nada(self):
        cuenta = crear_usuario(first_name="Rosa", last_name="Quispe")
        for cambios, mensaje in [
            ({"email": "ADMIN@example.com"}, "Ya existe una cuenta con este correo."),
            ({"email": "sin-arroba"}, "correo electrónico válid"),
            ({"first_name": " "}, "obligatorio"),
        ]:
            with self.subTest(cambios=cambios):
                self.assertContains(self.editar(cuenta, **cambios), mensaje)
        cuenta.refresh_from_db()
        self.assertEqual((cuenta.email, cuenta.first_name), ("usuario@example.com", "Rosa"))
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_si_se_rechaza_el_rol_tampoco_cambian_los_datos(self):
        pagina = self.editar(self.admin, email="nuevo@example.com")
        self.assertContains(pagina, "último administrador")
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.email, "admin@example.com")
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_al_editar_se_ignora_el_estado_y_la_contrasena(self):
        cuenta = crear_usuario(first_name="Rosa", last_name="Quispe")
        antes = Usuario.objects.filter(pk=cuenta.pk).values().get()
        pagina = self.editar(cuenta, estado="inactivo", is_superuser="on", password="x")
        self.assertContains(pagina, "Se guardó")
        self.assertEqual(Usuario.objects.filter(pk=cuenta.pk).values().get(), antes)

    # --- Listado ---

    def test_filtra_por_estado_y_rol_y_no_tiene_buscador(self):
        crear_usuario("rosa@example.com", estado="inactivo")
        crear_usuario("luis@example.com")
        pagina = self.client.get(LISTADO)
        self.assertNotContains(pagina, 'id="searchbar"')
        self.assertContains(pagina, "luis@example.com")
        self.assertNotContains(pagina, "full name")
        filtrada = self.client.get(f"{LISTADO}?estado__exact=inactivo")
        self.assertContains(filtrada, "rosa@example.com")
        self.assertNotContains(filtrada, "luis@example.com")
        filtrada = self.client.get(f"{LISTADO}?rol=usuario")
        self.assertEqual(filtrada.context["cl"].result_count, 2)

    def test_no_se_puede_borrar_una_cuenta(self):
        cuenta = crear_usuario()
        self.assertNotContains(self.client.get(LISTADO), "delete_selected")
        ruta = f"{LISTADO}{cuenta.pk}/delete/"
        self.assertEqual(self.client.post(ruta, {"post": "yes"}).status_code, 403)
        self.accion("delete_selected", cuenta)
        self.assertTrue(Usuario.objects.filter(pk=cuenta.pk).exists())

    def test_no_usa_el_historial_de_django(self):
        self.crear()
        self.cambiar_rol(Usuario.objects.get(email="nueva@example.com"), True)
        self.assertFalse(LogEntry.objects.exists())

    # --- Permisos ---

    def test_un_usuario_normal_no_puede_hacer_nada(self):
        cuenta = crear_usuario()
        cliente = Client()
        cliente.force_login(cuenta)
        ficha = f"{LISTADO}{cuenta.pk}/change/"
        for ruta in (LISTADO, ALTA, ficha):
            with self.subTest(ruta=ruta):
                self.assertEqual(cliente.get(ruta).status_code, 403)
        self.assertEqual(cliente.post(ficha, {"is_staff": "on"}).status_code, 403)
        self.assertEqual(self.accion("bloquear", self.admin, cliente=cliente).status_code, 403)
        self.assertFalse(AuditoriaCuenta.objects.exists())
        cuenta.refresh_from_db()
        self.assertFalse(cuenta.is_staff)
