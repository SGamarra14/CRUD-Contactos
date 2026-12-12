from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from cuentas.models import AuditoriaCuenta, AuditoriaPermisos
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


class AuditoriaPermisosTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.cuenta = crear_usuario()

    def registrar(self, **cambios):
        datos = {
            "cuenta": self.cuenta,
            "actor": self.admin,
            "permisos_antes": [],
            "permisos_despues": ["ver_cliente"],
            "ip": "203.0.113.5",
        }
        return AuditoriaPermisos.objects.create(**{**datos, **cambios})

    def assertRechazado(self, motivo, **cambios):
        with self.subTest(**cambios):
            with self.assertRaisesMessage(IntegrityError, motivo), transaction.atomic():
                self.registrar(**cambios)

    def test_la_base_impide_modificar_o_borrar_un_registro(self):
        registro = self.registrar()
        for cambiar in (
            lambda: AuditoriaPermisos.objects.update(permisos_despues=[]),
            registro.delete,
        ):
            with self.assertRaisesMessage(IntegrityError, "no se puede modificar ni borrar"):
                with transaction.atomic():
                    cambiar()
        self.assertEqual(AuditoriaPermisos.objects.get().permisos_despues, ["ver_cliente"])

    def test_la_base_rechaza_permisos_desconocidos(self):
        restriccion = "auditoriapermisos_permisos_validos"
        self.assertRechazado(restriccion, permisos_antes=["borrar_todo"])
        self.assertRechazado(restriccion, permisos_despues=["ver_cliente", "borrar_todo"])

    def test_la_base_exige_un_cambio(self):
        restriccion = "auditoriapermisos_hay_cambio"
        self.assertRechazado(restriccion, permisos_despues=[])
        self.assertRechazado(restriccion, permisos_antes=["ver_cliente"])

    def test_ningun_dato_puede_faltar(self):
        for campo in ("cuenta", "actor", "permisos_antes", "permisos_despues", "ip"):
            columna = f"{campo}_id" if campo in ("cuenta", "actor") else campo
            self.assertRechazado(f'"{columna}"', **{campo: None})

    def test_no_se_puede_borrar_una_cuenta_con_registros(self):
        self.registrar()
        for cuenta in (self.cuenta, self.admin):
            with self.subTest(cuenta=cuenta), self.assertRaises(ProtectedError):
                cuenta.delete()
