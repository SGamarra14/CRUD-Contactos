from django.contrib.sessions.models import Session
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client, TestCase
from django.utils import timezone

from cuentas import services
from cuentas.models import AuditoriaCuenta
from cuentas.tests.utiles import CONTRASENA, crear_admin, crear_usuario

NUEVA = "Otra-Clave-De-Prueba-37"
IP = "198.51.100.9"


class CambiarContrasenaTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.cuenta = crear_usuario()

    def cambiar(self, contrasena=NUEVA, actor=None):
        services.cambiar_contrasena(
            self.cuenta.pk, contrasena=contrasena, actor=actor or self.admin, ip=IP
        )
        self.cuenta.refresh_from_db()

    def test_la_nueva_sirve_y_la_anterior_no(self):
        self.cambiar()
        self.assertTrue(self.cuenta.check_password(NUEVA))
        self.assertFalse(self.cuenta.check_password(CONTRASENA))

    def test_registra_quien_y_cuando_sin_la_contrasena(self):
        inicio = timezone.now()
        self.cambiar()
        self.assertEqual(self.cuenta.password_cambiado_por, self.admin)
        self.assertGreaterEqual(self.cuenta.password_cambiado_at, inicio)
        registro = AuditoriaCuenta.objects.values().get()
        self.assertEqual(registro["accion"], "cambiar_contrasena")
        self.assertEqual((registro["actor_id"], registro["ip"]), (self.admin.pk, IP))
        self.assertNotIn(NUEVA, str(registro))
        self.assertNotIn(self.cuenta.password, str(registro))

    def test_cierra_todas_sus_sesiones(self):
        Client().force_login(self.cuenta)
        Client().force_login(self.cuenta)
        self.cambiar()
        self.assertFalse(Session.objects.exists())

    def test_rechaza_las_cortas_y_las_comunes(self):
        for contrasena in ("Corta-91", "password123", ""):
            with self.subTest(contrasena=contrasena), self.assertRaises(ValidationError):
                self.cambiar(contrasena)
        self.cuenta.refresh_from_db()
        self.assertTrue(self.cuenta.check_password(CONTRASENA))
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_solo_un_administrador_puede_ni_siquiera_la_propia(self):
        with self.assertRaises(PermissionDenied):
            self.cambiar(actor=self.cuenta)
        self.assertTrue(self.cuenta.check_password(CONTRASENA))

    def test_no_desbloquea_la_cuenta(self):
        services.bloquear(self.cuenta.pk, actor=self.admin, ip=IP)
        self.cambiar()
        self.assertEqual(self.cuenta.estado, "bloqueado")
