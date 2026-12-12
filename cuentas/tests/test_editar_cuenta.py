from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from cuentas import services
from cuentas.models import AuditoriaCuenta
from cuentas.tests.utiles import crear_admin, crear_usuario


class EditarCuentaTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.cuenta = crear_usuario(first_name="Rosa", last_name="Quispe")

    def editar(self, actor=None, **cambios):
        datos = {"correo": "usuario@example.com", "nombres": "Rosa", "apellidos": "Quispe"}
        services.editar_cuenta(
            self.cuenta.pk, **{**datos, **cambios}, actor=actor or self.admin, ip="198.51.100.9"
        )

    def test_guarda_y_registra_el_antes_y_el_despues(self):
        self.editar(correo=" Rosa@Example.com ", nombres=" Rosa María ")
        self.cuenta.refresh_from_db()
        self.assertEqual(self.cuenta.email, "rosa@example.com")
        self.assertEqual(self.cuenta.first_name, "Rosa María")
        registro = AuditoriaCuenta.objects.get()
        self.assertEqual((registro.accion, registro.actor), ("editar", self.admin))
        self.assertEqual(
            registro.datos_antes,
            {"correo": "usuario@example.com", "nombres": "Rosa", "apellidos": "Quispe"},
        )
        self.assertEqual(
            registro.datos_despues,
            {"correo": "rosa@example.com", "nombres": "Rosa María", "apellidos": "Quispe"},
        )

    def test_sin_cambios_no_registra_nada(self):
        self.editar()
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_rechaza_un_correo_de_otra_cuenta_o_invalido(self):
        for correo in ("Admin@example.com", "sin-arroba", ""):
            with self.subTest(correo=correo), self.assertRaises(ValidationError):
                self.editar(correo=correo)
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_solo_un_administrador_puede_ni_siquiera_la_propia(self):
        with self.assertRaises(PermissionDenied):
            self.editar(actor=self.cuenta, nombres="Otra")
