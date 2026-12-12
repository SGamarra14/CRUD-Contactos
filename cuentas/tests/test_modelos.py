from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from django.utils import timezone

from cuentas.models import Usuario
from cuentas.tests.utiles import crear_usuario


class UsuarioTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario("rosa@example.com")

    def assertRechazadoPorLaBase(self, restriccion, **cambios):
        """`update` no pasa por `save` ni por validaciones: solo queda la base de datos."""
        with self.assertRaisesMessage(IntegrityError, restriccion), transaction.atomic():
            Usuario.objects.filter(pk=self.usuario.pk).update(**cambios)

    def test_una_cuenta_nueva_esta_activa_y_no_es_administradora(self):
        self.assertEqual(self.usuario.estado, Usuario.Estado.ACTIVO)
        self.assertTrue(self.usuario.is_active)
        self.assertFalse(self.usuario.is_staff)
        self.assertEqual(self.usuario.intentos_fallidos, 0)

    def test_is_active_se_deriva_del_estado(self):
        self.usuario.estado = Usuario.Estado.INACTIVO
        self.usuario.save(update_fields=["estado"])
        self.usuario.refresh_from_db()
        self.assertFalse(self.usuario.is_active)

    def test_la_base_rechaza_un_correo_repetido(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            crear_usuario("rosa@example.com")

    def test_la_base_rechaza_un_correo_con_mayusculas(self):
        self.assertRechazadoPorLaBase("usuario_email_en_minusculas", email="Rosa@example.com")

    def test_la_base_rechaza_un_estado_desconocido(self):
        self.assertRechazadoPorLaBase(
            "usuario_estado_valido", estado="otro", is_active=False
        )

    def test_la_base_rechaza_is_active_distinto_del_estado(self):
        self.assertRechazadoPorLaBase("usuario_is_active_segun_estado", is_active=False)
        self.assertRechazadoPorLaBase("usuario_is_active_segun_estado", estado="inactivo")

    def test_la_base_exige_fecha_de_bloqueo_solo_si_esta_bloqueada(self):
        restriccion = "usuario_bloqueado_at_segun_estado"
        self.assertRechazadoPorLaBase(restriccion, estado="bloqueado", is_active=False)
        self.assertRechazadoPorLaBase(restriccion, bloqueado_at=timezone.now())

    def test_se_encuentra_la_cuenta_sin_distinguir_mayusculas(self):
        encontrada = Usuario.objects.get_by_natural_key("ROSA@Example.com")
        self.assertEqual(encontrada, self.usuario)

    def test_no_se_puede_borrar_a_quien_cambio_una_contrasena(self):
        crear_usuario("luis@example.com", password_cambiado_por=self.usuario)
        with self.assertRaises(ProtectedError):
            self.usuario.delete()
