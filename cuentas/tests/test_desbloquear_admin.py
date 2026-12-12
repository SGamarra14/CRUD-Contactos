import io

from django.core.management import CommandError, call_command
from django.test import TestCase
from django.utils import timezone

from cuentas.models import AuditoriaCuenta, Usuario
from cuentas.tests.utiles import CONTRASENA, crear_admin, crear_usuario


class DesbloquearAdminTests(TestCase):
    def ejecutar(self, correo="admin@example.com"):
        salida = io.StringIO()
        call_command("desbloquear_admin", correo, stdout=salida)
        return salida.getvalue()

    def test_el_unico_administrador_bloqueado_por_intentos_recupera_el_acceso(self):
        admin = crear_admin()
        datos = {"username": "admin@example.com", "password": "incorrecta"}
        for _ in range(5):
            self.client.post("/entrar/", datos)
        admin.refresh_from_db()
        self.assertEqual(admin.estado, "bloqueado")

        self.assertIn("desbloqueado", self.ejecutar("Admin@example.com"))
        admin.refresh_from_db()
        self.assertEqual((admin.estado, admin.intentos_fallidos), ("activo", 0))
        registro = AuditoriaCuenta.objects.first()
        self.assertEqual(
            (registro.accion, registro.origen, registro.actor, registro.ip),
            ("desbloquear", "consola", None, None),
        )
        self.client.post("/entrar/", {**datos, "password": CONTRASENA})
        self.assertIn("_auth_user_id", self.client.session)

    def test_en_los_demas_casos_explica_el_motivo_y_no_cambia_nada(self):
        crear_admin()
        crear_admin("baja@example.com", estado="inactivo")
        crear_usuario(estado="bloqueado", bloqueado_at=timezone.now())
        antes = list(Usuario.objects.values())
        for correo, motivo in [
            ("nadie@example.com", "No existe"),
            ("usuario@example.com", "No existe un administrador"),
            ("admin@example.com", "activo"),
            ("baja@example.com", "inactivo"),
        ]:
            with self.subTest(correo=correo):
                with self.assertRaisesMessage(CommandError, motivo):
                    self.ejecutar(correo)
        self.assertEqual(list(Usuario.objects.values()), antes)
        self.assertFalse(AuditoriaCuenta.objects.exists())
