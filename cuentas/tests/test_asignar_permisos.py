from threading import Barrier, Thread
from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connection
from django.test import TestCase, TransactionTestCase

from contactos.permisos import CODIGOS
from cuentas import services
from cuentas.models import AuditoriaPermisos, Usuario
from cuentas.tests.utiles import crear_admin, crear_usuario

IP = "198.51.100.9"


def asignados(cuenta):
    return set(cuenta.user_permissions.values_list("codename", flat=True))


class AsignarPermisosTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.cuenta = crear_usuario()

    def asignar(self, *codigos, cuenta=None, actor=None):
        services.asignar_permisos(
            (cuenta or self.cuenta).pk, codigos, actor=actor or self.admin, ip=IP
        )

    def assertNadaCambio(self):
        self.assertEqual(asignados(self.cuenta), set())
        self.assertFalse(AuditoriaPermisos.objects.exists())

    def test_guarda_y_registra_el_antes_y_el_despues(self):
        self.asignar("editar_cliente", "ver_cliente")
        self.assertEqual(asignados(self.cuenta), {"ver_cliente", "editar_cliente"})
        self.asignar("ver_proveedor")
        self.assertEqual(asignados(self.cuenta), {"ver_proveedor"})

        segundo, primero = AuditoriaPermisos.objects.all()
        self.assertEqual(
            (primero.cuenta, primero.actor, primero.ip), (self.cuenta, self.admin, IP)
        )
        self.assertEqual(primero.permisos_antes, [])
        # Siempre en el mismo orden, sin importar en cuál llegaron.
        self.assertEqual(primero.permisos_despues, ["ver_cliente", "editar_cliente"])
        self.assertEqual(segundo.permisos_antes, primero.permisos_despues)
        self.assertEqual(segundo.permisos_despues, ["ver_proveedor"])

    def test_se_pueden_asignar_los_ocho_y_quitarlos_todos(self):
        self.asignar(*CODIGOS)
        self.assertEqual(asignados(self.cuenta), set(CODIGOS))
        self.asignar()
        self.assertEqual(asignados(self.cuenta), set())

    def test_rechaza_cada_accion_sin_ver_e_indica_el_tipo(self):
        for codigo in CODIGOS:
            accion, tipo = codigo.split("_")
            if accion == "ver":
                continue
            plural = {"cliente": "clientes", "proveedor": "proveedores"}[tipo]
            otro = "ver_proveedor" if tipo == "cliente" else "ver_cliente"
            with self.subTest(codigo=codigo):
                with self.assertRaisesMessage(ValidationError, f"eliminar {plural} hay que"):
                    self.asignar(codigo, otro)
        self.assertNadaCambio()

    def test_quitar_ver_y_dejar_otra_accion_tambien_se_rechaza(self):
        self.asignar("ver_cliente", "editar_cliente")
        with self.assertRaises(ValidationError):
            self.asignar("editar_cliente")
        self.assertEqual(asignados(self.cuenta), {"ver_cliente", "editar_cliente"})

    def test_rechaza_un_permiso_desconocido(self):
        for codigo in ("borrar_todo", "add_usuario", "contactos.ver_cliente"):
            with self.subTest(codigo=codigo), self.assertRaises(ValidationError):
                self.asignar("ver_cliente", codigo)
        self.assertNadaCambio()

    def test_guardar_sin_cambios_no_registra_nada(self):
        self.asignar()
        self.asignar("ver_cliente")
        self.asignar("ver_cliente")
        self.assertEqual(AuditoriaPermisos.objects.count(), 1)

    def test_a_un_administrador_no_se_le_asignan(self):
        with self.assertRaisesMessage(ValidationError, "ya tiene todos los permisos"):
            self.asignar("ver_cliente", cuenta=crear_admin("otra@example.com"))
        self.assertNadaCambio()

    def test_solo_puede_hacerlo_un_administrador_activo(self):
        inactiva = crear_admin("baja@example.com", estado="inactivo")
        # Ni siquiera con todos los permisos puede alguien darse otros a sí mismo.
        con_todo = crear_usuario("todo@example.com", permisos=CODIGOS)
        for actor in (self.cuenta, con_todo, inactiva):
            with self.subTest(actor=actor), self.assertRaises(PermissionDenied):
                self.asignar("ver_cliente", actor=actor)
        self.assertNadaCambio()

    def test_si_falla_el_registro_no_cambia_nada(self):
        with patch.object(AuditoriaPermisos.objects, "create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.asignar("ver_cliente")
        self.assertNadaCambio()


class AsignacionesSimultaneasTests(TransactionTestCase):
    def test_cada_registro_parte_de_lo_que_dejo_el_anterior(self):
        admin, cuenta = crear_admin(), crear_usuario()
        salida = Barrier(2)

        def asignar(codigo):
            try:
                # Se cargan antes de esperar, como haría cada petición.
                actor = Usuario.objects.get(pk=admin.pk)
                salida.wait(timeout=10)
                services.asignar_permisos(cuenta.pk, [codigo], actor=actor, ip=IP)
            finally:
                connection.close()

        hilos = [Thread(target=asignar, args=[c]) for c in ("ver_cliente", "ver_proveedor")]
        for hilo in hilos:
            hilo.start()
        for hilo in hilos:
            hilo.join(timeout=20)

        segundo, primero = AuditoriaPermisos.objects.order_by("-id")
        self.assertEqual(primero.permisos_antes, [])
        self.assertEqual(segundo.permisos_antes, primero.permisos_despues)
        self.assertEqual(asignados(cuenta), set(segundo.permisos_despues))
