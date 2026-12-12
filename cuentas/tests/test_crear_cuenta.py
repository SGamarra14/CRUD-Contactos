from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from cuentas import services
from cuentas.models import AuditoriaCuenta, Usuario
from cuentas.tests.utiles import CONTRASENA, crear_admin, crear_usuario


class CrearCuentaTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()

    def crear(self, **cambios):
        datos = {
            "correo": "rosa@example.com",
            "contrasena": CONTRASENA,
            "nombres": "Rosa",
            "apellidos": "Quispe",
            "es_admin": False,
            "actor": self.admin,
            "ip": "203.0.113.5",
        }
        return services.crear_cuenta(**{**datos, **cambios})

    def assertNoCreada(self):
        self.assertFalse(Usuario.objects.filter(email="rosa@example.com").exists())

    def test_crea_la_cuenta_y_registra_quien_y_desde_donde(self):
        cuenta = self.crear(correo=" Rosa@Example.com ")
        self.assertEqual(cuenta.email, "rosa@example.com")
        self.assertEqual(cuenta.estado, Usuario.Estado.ACTIVO)
        self.assertEqual(cuenta.password_cambiado_por, self.admin)
        registro = AuditoriaCuenta.objects.get(cuenta=cuenta)
        self.assertEqual(registro.accion, "crear")
        self.assertEqual(registro.origen, "web")
        self.assertEqual(registro.actor, self.admin)
        self.assertEqual(registro.ip, "203.0.113.5")

    def test_guarda_la_contrasena_con_argon2(self):
        cuenta = self.crear()
        self.assertTrue(cuenta.password.startswith("argon2"))
        self.assertTrue(cuenta.check_password(CONTRASENA))

    def test_rechaza_contrasenas_cortas_o_comunes(self):
        for contrasena in ("Corta-123", "password123"):
            with self.subTest(contrasena=contrasena), self.assertRaises(ValidationError):
                self.crear(contrasena=contrasena)
        self.assertNoCreada()

    def test_rechaza_un_correo_repetido_aunque_cambien_las_mayusculas(self):
        crear_usuario("luis@example.com")
        with self.assertRaisesMessage(ValidationError, "Ya existe una cuenta con este correo."):
            self.crear(correo="LUIS@example.com")

    def test_rechaza_un_correo_sin_formato_valido(self):
        with self.assertRaises(ValidationError):
            self.crear(correo="rosa")

    def test_solo_un_administrador_activo_puede_crear_cuentas(self):
        inactivo = crear_admin("inactivo@example.com", estado=Usuario.Estado.INACTIVO)
        for actor in (None, crear_usuario(), inactivo):
            with self.subTest(actor=actor), self.assertRaises(PermissionDenied):
                self.crear(actor=actor)
        self.assertNoCreada()

    def test_si_falla_la_auditoria_no_se_crea_la_cuenta(self):
        with patch.object(AuditoriaCuenta.objects, "create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.crear()
        self.assertNoCreada()
