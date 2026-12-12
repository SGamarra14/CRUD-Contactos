from django.test import Client, TestCase
from django.utils import timezone

from cuentas.models import AuditoriaCuenta, AuditoriaPermisos, Usuario
from cuentas.tests.utiles import crear_admin, crear_usuario

OPERACIONES = {
    "bloquear",
    "desbloquear",
    "desactivar",
    "reactivar",
    "dar-admin",
    "quitar-admin",
}


class EstadoYRolTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.client.force_login(self.admin)

    def ruta(self, cuenta, operacion=None):
        return f"/usuarios/{cuenta.pk}/" + (f"{operacion}/" if operacion else "")

    def operar(self, operacion, cuenta):
        return self.client.post(self.ruta(cuenta, operacion), follow=True)

    def guardado(self, cuenta):
        return Usuario.objects.filter(pk=cuenta.pk).values().get()

    def assertRechazada(self, operacion, cuenta, motivo):
        antes = self.guardado(cuenta)
        pagina = self.operar(operacion, cuenta)
        self.assertRedirects(pagina, self.ruta(cuenta))
        self.assertContains(pagina, motivo)
        self.assertEqual(self.guardado(cuenta), antes)
        self.assertFalse(AuditoriaCuenta.objects.exists())

    # --- Estado ---

    def test_cada_operacion_cambia_el_estado_y_queda_registrada(self):
        cuenta = crear_usuario()
        for operacion, estado in [
            ("bloquear", "bloqueado"),
            ("desbloquear", "activo"),
            ("desactivar", "inactivo"),
            ("reactivar", "activo"),
        ]:
            with self.subTest(operacion=operacion):
                pagina = self.operar(operacion, cuenta)
                self.assertRedirects(pagina, self.ruta(cuenta))
                self.assertContains(pagina, "la cuenta")
                cuenta.refresh_from_db()
                self.assertEqual(cuenta.estado, estado)
                registro = AuditoriaCuenta.objects.first()
                self.assertEqual(
                    (registro.accion, registro.cuenta, registro.actor, registro.ip),
                    (operacion, cuenta, self.admin, "127.0.0.1"),
                )

    def test_bloquear_y_desactivar_cierran_sus_sesiones(self):
        for operacion in ("bloquear", "desactivar"):
            with self.subTest(operacion=operacion):
                cuenta = crear_usuario(f"{operacion}@example.com")
                cliente = Client()
                cliente.force_login(cuenta)
                self.operar(operacion, cuenta)
                self.assertRedirects(cliente.get("/contactos/"), "/entrar/?next=/contactos/")

    def test_un_estado_que_no_corresponde_se_rechaza_con_el_motivo(self):
        activa = crear_usuario()
        bloqueada = crear_usuario(
            "rosa@example.com", estado="bloqueado", bloqueado_at=timezone.now()
        )
        for operacion, cuenta, motivo in [
            ("desbloquear", activa, "La cuenta está en estado activo."),
            ("reactivar", activa, "La cuenta está en estado activo."),
            ("bloquear", bloqueada, "La cuenta está en estado bloqueado."),
        ]:
            with self.subTest(operacion=operacion):
                self.assertRechazada(operacion, cuenta, motivo)

    def test_el_ultimo_administrador_activo_se_rechaza_con_el_motivo(self):
        crear_admin("inactiva@example.com", estado="inactivo")
        for operacion in ("bloquear", "desactivar", "quitar-admin"):
            with self.subTest(operacion=operacion):
                self.assertRechazada(operacion, self.admin, "Es el último administrador activo.")

    # --- Rol ---

    def test_dar_el_rol_retira_los_permisos_y_quitarlo_no_los_devuelve(self):
        cuenta = crear_usuario(permisos=["ver_cliente"])
        self.assertContains(self.operar("dar-admin", cuenta), "Ahora es administrador.")
        self.assertTrue(self.guardado(cuenta)["is_staff"])
        self.assertEqual(AuditoriaPermisos.objects.get().permisos_despues, [])
        self.assertContains(self.operar("quitar-admin", cuenta), "Ya no es administrador.")
        self.assertFalse(self.guardado(cuenta)["is_staff"])
        self.assertFalse(cuenta.user_permissions.exists())
        acciones = AuditoriaCuenta.objects.values_list("accion", flat=True)
        self.assertEqual(list(acciones), ["quitar_admin", "dar_admin"])

    # --- Cuenta propia ---

    def test_quien_se_quita_el_rol_va_a_contactos(self):
        crear_admin("otra@example.com")
        pagina = self.operar("quitar-admin", self.admin)
        self.assertRedirects(pagina, "/contactos/")
        self.assertContains(pagina, "Ya no eres administrador.")
        self.assertEqual(self.client.get("/usuarios/").status_code, 403)

    def test_quien_se_bloquea_o_desactiva_vuelve_al_inicio_de_sesion(self):
        crear_admin("otra@example.com")
        for operacion in ("bloquear", "desactivar"):
            with self.subTest(operacion=operacion):
                propia = crear_admin(f"{operacion}@example.com")
                self.client.force_login(propia)
                self.assertRedirects(self.operar(operacion, propia), "/entrar/")

    # --- Pantalla y acceso ---

    def test_solo_muestra_las_que_corresponden(self):
        casos = {
            "activo": {"bloquear", "desactivar", "dar-admin"},
            "bloqueado": {"desbloquear", "desactivar", "dar-admin"},
            "inactivo": {"reactivar", "dar-admin"},
        }
        for estado, esperadas in casos.items():
            fecha = timezone.now() if estado == "bloqueado" else None
            cuenta = crear_usuario(f"{estado}@example.com", estado=estado, bloqueado_at=fecha)
            self.assertMuestra(cuenta, esperadas)
        self.assertMuestra(self.admin, {"bloquear", "desactivar", "quitar-admin"})

    def assertMuestra(self, cuenta, esperadas):
        with self.subTest(cuenta=cuenta.email):
            html = self.client.get(self.ruta(cuenta)).content.decode()
            visibles = {o for o in OPERACIONES if f'href="{self.ruta(cuenta, f"confirmar/{o}")}"' in html}
            self.assertEqual(visibles, esperadas)

    def test_solo_acepta_post_de_un_administrador_y_una_cuenta_que_exista(self):
        cuenta = crear_usuario()
        for operacion in OPERACIONES:
            with self.subTest(operacion=operacion):
                self.client.force_login(self.admin)
                ruta = self.ruta(cuenta, operacion)
                self.assertEqual(self.client.get(ruta).status_code, 405)
                inexistente = self.client.post(f"/usuarios/999999/{operacion}/")
                self.assertEqual(inexistente.status_code, 404)
                self.client.force_login(cuenta)
                self.assertEqual(self.client.post(ruta).status_code, 403)
        cuenta.refresh_from_db()
        self.assertEqual((cuenta.estado, cuenta.is_staff), ("activo", False))
        self.assertFalse(AuditoriaCuenta.objects.exists())
