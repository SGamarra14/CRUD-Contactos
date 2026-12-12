from django.test import TestCase
from django.utils import timezone

from contactos import selectores
from contactos.tests.utiles import guardar_contacto
from cuentas.tests.utiles import crear_admin, crear_usuario


class SelectoresTests(TestCase):
    """Dos contactos de cada tipo, uno eliminado, vistos por cuentas con distinto acceso."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = crear_admin()
        cls.nadie = crear_usuario("nadie@example.com")
        cls.de_clientes = crear_usuario("clientes@example.com", permisos=["ver_cliente"])
        cls.de_proveedores = crear_usuario("proveedores@example.com", permisos=["ver_proveedor"])
        cls.de_ambos = crear_usuario(
            "ambos@example.com", permisos=["ver_cliente", "ver_proveedor"]
        )
        cls.cliente = guardar_contacto(cls.admin)
        cls.proveedor = guardar_contacto(cls.admin, tipo="proveedor")
        baja = {"deleted_at": timezone.now(), "dni": "87654321"}
        cls.ex_cliente = guardar_contacto(cls.admin, **baja)
        cls.ex_proveedor = guardar_contacto(cls.admin, tipo="proveedor", **baja)

    def assertEntrega(self, consultar, esperados):
        for cuenta, contactos in esperados.items():
            with self.subTest(cuenta=cuenta.email):
                self.assertCountEqual(consultar(cuenta), contactos)

    def test_vigentes(self):
        self.assertEntrega(
            selectores.vigentes,
            {
                self.nadie: [],
                self.de_clientes: [self.cliente],
                self.de_proveedores: [self.proveedor],
                self.de_ambos: [self.cliente, self.proveedor],
                self.admin: [self.cliente, self.proveedor],
            },
        )

    def test_accesibles_solo_incluye_eliminados_para_un_administrador(self):
        self.assertEntrega(
            selectores.accesibles,
            {
                self.nadie: [],
                self.de_clientes: [self.cliente],
                self.de_proveedores: [self.proveedor],
                self.de_ambos: [self.cliente, self.proveedor],
                self.admin: [
                    self.cliente,
                    self.proveedor,
                    self.ex_cliente,
                    self.ex_proveedor,
                ],
            },
        )

    def test_eliminados_solo_para_un_administrador(self):
        self.assertEntrega(
            selectores.eliminados,
            {
                self.nadie: [],
                self.de_clientes: [],
                self.de_ambos: [],
                self.admin: [self.ex_cliente, self.ex_proveedor],
            },
        )

    def test_buscar_en_un_tipo_que_no_se_ve_no_entrega_nada(self):
        for texto in ("", "quispe", "12345678"):
            for tipo, visto in (("cliente", self.cliente), ("proveedor", self.proveedor)):
                with self.subTest(texto=texto, tipo=tipo):
                    self.assertEntrega(
                        lambda cuenta, tipo=tipo, texto=texto: selectores.buscar(
                            cuenta, tipo, texto
                        ),
                        {
                            self.nadie: [],
                            self.de_clientes: [visto] if tipo == "cliente" else [],
                            self.de_proveedores: [visto] if tipo == "proveedor" else [],
                            self.de_ambos: [visto],
                            self.admin: [visto],
                        },
                    )

    def test_recien_eliminado_solo_de_un_tipo_visible(self):
        casos = [
            (self.de_clientes, self.ex_cliente, self.ex_cliente),
            (self.de_clientes, self.ex_proveedor, None),
            (self.de_clientes, self.cliente, None),
            (self.nadie, self.ex_cliente, None),
            (self.admin, self.ex_proveedor, self.ex_proveedor),
        ]
        for cuenta, contacto, esperado in casos:
            with self.subTest(cuenta=cuenta.email, contacto=contacto.pk):
                self.assertEqual(selectores.recien_eliminado(cuenta, contacto.pk), esperado)
