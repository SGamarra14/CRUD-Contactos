import io

from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from cuentas.models import AuditoriaCuenta, Usuario
from cuentas.tests.utiles import CONTRASENA, crear_usuario


@override_settings(SEED_ADMIN_EMAIL="Admin@example.com", SEED_ADMIN_PASSWORD=CONTRASENA)
class CrearUsuarioPruebaTests(TestCase):
    def ejecutar(self):
        salida = io.StringIO()
        call_command("crear_usuario_prueba", stdout=salida)
        return salida.getvalue()

    def test_crea_un_administrador_activo_y_lo_audita(self):
        salida = self.ejecutar()
        admin = Usuario.objects.get(email="admin@example.com")
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_active)
        self.assertTrue(admin.check_password(CONTRASENA))
        self.assertEqual(AuditoriaCuenta.objects.get(cuenta=admin).origen, "consola")
        self.assertNotIn(CONTRASENA, salida)

    def test_si_ya_existe_no_cambia_nada(self):
        crear_usuario("admin@example.com")
        antes = Usuario.objects.values().get()
        self.assertIn("ya existe", self.ejecutar())
        self.assertEqual(Usuario.objects.values().get(), antes)

    def test_exige_las_dos_variables(self):
        for variable in ("SEED_ADMIN_EMAIL", "SEED_ADMIN_PASSWORD"):
            with self.subTest(variable=variable), override_settings(**{variable: ""}):
                with self.assertRaises(CommandError):
                    self.ejecutar()
        self.assertFalse(Usuario.objects.exists())

    @override_settings(SEED_ADMIN_PASSWORD="corta")
    def test_aplica_las_reglas_de_contrasena(self):
        with self.assertRaises(CommandError):
            self.ejecutar()
        self.assertFalse(Usuario.objects.exists())
