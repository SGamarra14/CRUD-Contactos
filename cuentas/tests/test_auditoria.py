from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from cuentas.models import AuditoriaCuenta
from cuentas.tests.utiles import crear_admin, crear_usuario


class AuditoriaCuentaTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.cuenta = crear_usuario()

    def registrar(self, **cambios):
        datos = {
            "cuenta": self.cuenta,
            "actor": self.admin,
            "origen": "web",
            "accion": "bloquear",
            "ip": "203.0.113.5",
        }
        return AuditoriaCuenta.objects.create(**{**datos, **cambios})

    def assertRechazado(self, restriccion, **cambios):
        with self.assertRaisesMessage(IntegrityError, restriccion), transaction.atomic():
            self.registrar(**cambios)

    def test_la_base_impide_modificar_un_registro(self):
        registro = self.registrar()
        with self.assertRaisesMessage(IntegrityError, "no se puede modificar"):
            with transaction.atomic():
                AuditoriaCuenta.objects.filter(pk=registro.pk).update(accion="crear")
        registro.refresh_from_db()
        self.assertEqual(registro.accion, "bloquear")

    def test_la_base_impide_borrar_un_registro(self):
        registro = self.registrar()
        with self.assertRaisesMessage(IntegrityError, "no se puede modificar ni borrar"):
            with transaction.atomic():
                registro.delete()
        self.assertTrue(AuditoriaCuenta.objects.filter(pk=registro.pk).exists())

    def test_la_base_rechaza_valores_desconocidos(self):
        self.assertRechazado("auditoriacuenta_origen_valido", origen="otro")
        self.assertRechazado("auditoriacuenta_accion_valida", accion="otra")

    def test_un_cambio_hecho_en_la_web_siempre_tiene_actor(self):
        self.assertRechazado("auditoriacuenta_web_tiene_actor", actor=None)

    def test_solo_la_consola_puede_omitir_la_ip(self):
        self.assertRechazado("auditoriacuenta_ip_salvo_consola", ip=None)
        self.assertRechazado(
            "auditoriacuenta_ip_salvo_consola", origen="sistema", actor=None, ip=None
        )
        self.registrar(origen="consola", actor=None, ip=None)

    def test_no_se_puede_borrar_una_cuenta_con_auditoria(self):
        self.registrar()
        with self.assertRaises(ProtectedError):
            self.cuenta.delete()
