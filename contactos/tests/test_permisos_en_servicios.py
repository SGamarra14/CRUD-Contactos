from django.core.exceptions import PermissionDenied
from django.test import TestCase

from contactos import services
from contactos.models import AuditoriaContacto, Contacto
from contactos.permisos import CODIGOS
from contactos.tests.utiles import (
    datos_de_contacto,
    datos_editados,
    fotos_en_memoria,
    fotos_guardadas,
)
from cuentas.tests.utiles import crear_admin, crear_usuario

IP = "198.51.100.9"
ACCIONES = ("agregar", "editar", "eliminar")
TIPOS = ("cliente", "proveedor")


@fotos_en_memoria
class PermisosEnServiciosTests(TestCase):
    """Los servicios comprueban el permiso aunque nadie lo haya hecho antes."""

    def setUp(self):
        self.admin = crear_admin()
        self.contactos = {
            tipo: services.crear_contacto(**datos_de_contacto(tipo=tipo), usuario=self.admin, ip=IP)
            for tipo in TIPOS
        }
        self.cuentas = 0

    def con(self, permisos):
        self.cuentas += 1
        return crear_usuario(f"cuenta{self.cuentas}@example.com", permisos=permisos)

    def hacer(self, accion, tipo, usuario):
        contacto = self.contactos[tipo]
        contexto = {"usuario": usuario, "ip": IP}
        if accion == "agregar":
            services.crear_contacto(**datos_de_contacto(tipo=tipo, dni="87654321"), **contexto)
        elif accion == "editar":
            datos = datos_editados(dni=contacto.dni, nombres="Ana")
            services.editar_contacto(contacto.pk, **datos, **contexto)
        else:
            services.eliminar_contacto(contacto.pk, **contexto)

    def todo(self):
        """Todo lo que una operación podría cambiar."""
        return (
            [services.estado_completo(c) for c in Contacto.todos.order_by("pk")],
            AuditoriaContacto.objects.count(),
            sorted(fotos_guardadas()),
        )

    def assertSeRechaza(self, error, accion, tipo, permisos):
        antes = self.todo()
        with self.assertRaises(error):
            self.hacer(accion, tipo, self.con(permisos))
        self.assertEqual(self.todo(), antes)

    def test_con_ver_y_la_accion_se_completa_y_queda_a_su_nombre(self):
        for tipo in TIPOS:
            for accion in ACCIONES:
                with self.subTest(tipo=tipo, accion=accion):
                    usuario = self.con([f"ver_{tipo}", f"{accion}_{tipo}"])
                    self.hacer(accion, tipo, usuario)
                    registro = AuditoriaContacto.objects.first()
                    self.assertEqual(registro.usuario, usuario)
                    self.assertEqual(registro.datos_despues["tipo"], tipo)

    def test_con_todos_los_permisos_salvo_ese_se_rechaza(self):
        for tipo in TIPOS:
            for accion in ACCIONES:
                with self.subTest(tipo=tipo, accion=accion):
                    permisos = set(CODIGOS) - {f"{accion}_{tipo}"}
                    self.assertSeRechaza(PermissionDenied, accion, tipo, permisos)

    def test_sin_ver_el_contacto_no_existe(self):
        for tipo in TIPOS:
            permisos = set(CODIGOS) - {f"ver_{tipo}"}
            with self.subTest(tipo=tipo):
                self.assertSeRechaza(PermissionDenied, "agregar", tipo, permisos)
                for accion in ("editar", "eliminar"):
                    self.assertSeRechaza(services.ContactoNoDisponible, accion, tipo, permisos)

    def test_restaurar_y_borrar_fotos_exigen_ser_administrador(self):
        usuario = self.con(CODIGOS)
        contacto = self.contactos["cliente"]
        with self.assertRaises(PermissionDenied):
            services.borrar_foto_anterior(contacto.pk, "x", usuario=usuario, ip=IP)
        services.eliminar_contacto(contacto.pk, usuario=self.admin, ip=IP)
        antes = self.todo()
        with self.assertRaises(PermissionDenied):
            services.restaurar_contacto(contacto.pk, usuario=usuario, ip=IP)
        self.assertEqual(self.todo(), antes)

    def test_editar_no_incluye_cambiar_el_dni(self):
        datos = datos_editados(dni="87654321")
        contacto, antes = self.contactos["cliente"], self.todo()
        with self.assertRaises(PermissionDenied):
            services.editar_contacto(contacto.pk, **datos, usuario=self.con(CODIGOS), ip=IP)
        self.assertEqual(self.todo(), antes)
