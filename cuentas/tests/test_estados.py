from threading import Barrier, Thread

from django.contrib.sessions.models import Session
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connection
from django.test import Client, TestCase, TransactionTestCase
from django.utils import timezone

from cuentas import services
from cuentas.models import AuditoriaCuenta, AuditoriaPermisos, Usuario
from cuentas.tests.utiles import CONTRASENA, crear_admin, crear_usuario

IP = "198.51.100.9"


def en_estado(estado, email="rosa@example.com", **campos):
    if estado == "bloqueado":
        campos["bloqueado_at"] = timezone.now()
    return crear_usuario(email, estado=estado, **campos)


class TransicionesTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()

    def test_transiciones_permitidas(self):
        casos = [
            ("activo", services.bloquear, "bloqueado"),
            ("bloqueado", services.desbloquear, "activo"),
            ("activo", services.desactivar, "inactivo"),
            ("bloqueado", services.desactivar, "inactivo"),
            ("inactivo", services.reactivar, "activo"),
        ]
        for i, (desde, operacion, hacia) in enumerate(casos):
            with self.subTest(desde=desde, operacion=operacion.__name__):
                cuenta = en_estado(desde, f"cuenta{i}@example.com", intentos_fallidos=3)
                operacion(cuenta.pk, actor=self.admin, ip=IP)
                cuenta.refresh_from_db()
                self.assertEqual(cuenta.estado, hacia)
                self.assertEqual(cuenta.is_active, hacia == "activo")
                if hacia == "activo":
                    self.assertEqual(cuenta.intentos_fallidos, 0)
                registro = AuditoriaCuenta.objects.get(cuenta=cuenta)
                self.assertEqual(registro.accion, operacion.__name__)
                self.assertEqual(
                    (registro.actor, registro.ip, registro.origen), (self.admin, IP, "web")
                )

    def test_las_demas_transiciones_se_rechazan_con_un_motivo(self):
        casos = [
            ("bloqueado", services.bloquear),
            ("inactivo", services.bloquear),
            ("activo", services.desbloquear),
            # Desbloquear nunca reactiva por error una cuenta dada de baja.
            ("inactivo", services.desbloquear),
            ("inactivo", services.desactivar),
            ("activo", services.reactivar),
            ("bloqueado", services.reactivar),
        ]
        for i, (desde, operacion) in enumerate(casos):
            with self.subTest(desde=desde, operacion=operacion.__name__):
                cuenta = en_estado(desde, f"cuenta{i}@example.com")
                with self.assertRaisesMessage(ValidationError, desde):
                    operacion(cuenta.pk, actor=self.admin, ip=IP)
                cuenta.refresh_from_db()
                self.assertEqual(cuenta.estado, desde)
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_bloquear_y_desactivar_cierran_las_sesiones(self):
        for operacion in (services.bloquear, services.desactivar):
            with self.subTest(operacion=operacion.__name__):
                cuenta = crear_usuario(f"{operacion.__name__}@example.com")
                Client().force_login(cuenta)
                operacion(cuenta.pk, actor=self.admin, ip=IP)
                self.assertFalse(Session.objects.exists())

    def test_cambiar_rol(self):
        cuenta = crear_usuario()
        for es_admin, accion in ((True, "dar_admin"), (False, "quitar_admin")):
            with self.subTest(accion=accion):
                services.cambiar_rol(cuenta.pk, es_admin=es_admin, actor=self.admin, ip=IP)
                cuenta.refresh_from_db()
                self.assertEqual(cuenta.is_staff, es_admin)
                self.assertEqual(AuditoriaCuenta.objects.first().accion, accion)

    def test_dar_el_rol_retira_los_permisos_y_quitarlo_no_los_devuelve(self):
        cuenta = crear_usuario(permisos=["ver_cliente", "editar_cliente"])
        services.cambiar_rol(cuenta.pk, es_admin=True, actor=self.admin, ip=IP)
        self.assertFalse(cuenta.user_permissions.exists())
        registro = AuditoriaPermisos.objects.get()
        self.assertEqual((registro.cuenta, registro.actor, registro.ip), (cuenta, self.admin, IP))
        self.assertEqual(registro.permisos_antes, ["ver_cliente", "editar_cliente"])
        self.assertEqual(registro.permisos_despues, [])

        services.cambiar_rol(cuenta.pk, es_admin=False, actor=self.admin, ip=IP)
        self.assertFalse(cuenta.user_permissions.exists())
        self.assertEqual(AuditoriaPermisos.objects.count(), 1)

    def test_los_demas_cambios_conservan_los_permisos(self):
        cuenta = crear_usuario(permisos=["ver_cliente"])
        contexto = {"actor": self.admin, "ip": IP}
        services.bloquear(cuenta.pk, **contexto)
        services.desbloquear(cuenta.pk, **contexto)
        services.desactivar(cuenta.pk, **contexto)
        services.reactivar(cuenta.pk, **contexto)
        services.cambiar_contrasena(cuenta.pk, contrasena=f"otra-{CONTRASENA}", **contexto)
        services.editar_cuenta(
            cuenta.pk, correo="nuevo@example.com", nombres="Rosa", apellidos="Quispe", **contexto
        )
        self.assertEqual(cuenta.user_permissions.get().codename, "ver_cliente")
        self.assertFalse(AuditoriaPermisos.objects.exists())

    def test_dejar_el_mismo_rol_no_registra_nada(self):
        services.cambiar_rol(self.admin.pk, es_admin=True, actor=self.admin, ip=IP)
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_solo_un_administrador_activo_puede_hacerlas(self):
        cuenta = crear_usuario()
        actores = [
            None,
            crear_usuario("otro@example.com"),
            crear_admin("baja@example.com", estado="inactivo"),
        ]
        operaciones = [
            services.bloquear,
            services.desbloquear,
            services.desactivar,
            services.reactivar,
        ]
        for actor in actores:
            for operacion in operaciones:
                with self.subTest(actor=actor, operacion=operacion.__name__):
                    with self.assertRaises(PermissionDenied):
                        operacion(cuenta.pk, actor=actor, ip=IP)
            with self.subTest(actor=actor), self.assertRaises(PermissionDenied):
                services.cambiar_rol(cuenta.pk, es_admin=True, actor=actor, ip=IP)
        cuenta.refresh_from_db()
        self.assertEqual((cuenta.estado, cuenta.is_staff), ("activo", False))


class UltimoAdministradorTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        crear_usuario()
        # Los administradores que no pueden entrar no cuentan.
        crear_admin("baja@example.com", estado="inactivo")
        crear_admin(
            "bloqueada@example.com", estado="bloqueado", bloqueado_at=timezone.now()
        )

    def quitar_rol(self, cuenta_id, **contexto):
        services.cambiar_rol(cuenta_id, es_admin=False, **contexto)

    def test_no_se_puede_bloquear_desactivar_ni_quitar_el_rol(self):
        for operacion in (services.bloquear, services.desactivar, self.quitar_rol):
            with self.subTest(operacion=operacion.__name__):
                with self.assertRaisesMessage(ValidationError, "último administrador"):
                    operacion(self.admin.pk, actor=self.admin, ip=IP)
                self.admin.refresh_from_db()
                self.assertTrue(self.admin.is_active and self.admin.is_staff)

    def test_con_otro_administrador_activo_si_se_puede(self):
        crear_admin("otra@example.com")
        services.desactivar(self.admin.pk, actor=self.admin, ip=IP)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.estado, "inactivo")

    def test_se_puede_desactivar_a_un_administrador_bloqueado(self):
        bloqueada = Usuario.objects.get(email="bloqueada@example.com")
        services.desactivar(bloqueada.pk, actor=self.admin, ip=IP)
        bloqueada.refresh_from_db()
        self.assertEqual(bloqueada.estado, "inactivo")


class DesactivacionesCruzadasTests(TransactionTestCase):
    def test_dos_administradores_que_se_desactivan_a_la_vez_no_dejan_el_sistema_sin_ninguno(self):
        ana, luis = crear_admin("ana@example.com"), crear_admin("luis@example.com")
        salida = Barrier(2)
        resultados = []

        def desactivar(cuenta, actor):
            try:
                salida.wait(timeout=10)
                services.desactivar(cuenta.pk, actor=actor, ip=IP)
                resultados.append("hecho")
            except ValidationError:
                resultados.append("rechazado")
            finally:
                connection.close()

        hilos = [Thread(target=desactivar, args=par) for par in ((ana, luis), (luis, ana))]
        for hilo in hilos:
            hilo.start()
        for hilo in hilos:
            hilo.join(timeout=20)
        self.assertEqual(sorted(resultados), ["hecho", "rechazado"])
        self.assertEqual(Usuario.objects.filter(is_staff=True, is_active=True).count(), 1)
