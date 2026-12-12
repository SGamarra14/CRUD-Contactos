from django.contrib.auth.models import AnonymousUser
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from contactos.models import Contacto
from contactos.permisos import (
    CODIGOS,
    Accion,
    acciones_de,
    codigo,
    describir,
    es_admin,
    puede,
    tipos_sin_ver,
    tipos_visibles,
)
from contactos.validadores import Tipo
from cuentas.models import Usuario
from cuentas.tests.utiles import crear_admin, crear_usuario, dar_permisos


def permitido(usuario):
    """Todo lo que `puede` concede a la cuenta."""
    return {codigo(a, t) for t in Tipo for a in Accion if puede(usuario, a, t)}


class PuedeTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()

    def con(self, *permisos):
        dar_permisos(self.usuario, permisos)
        return Usuario.objects.get(pk=self.usuario.pk)

    def test_los_codigos_son_los_que_declara_el_modelo(self):
        self.assertEqual(CODIGOS, [codigo for codigo, _ in Contacto._meta.permissions])

    def test_una_cuenta_nueva_no_puede_nada(self):
        self.assertEqual(permitido(self.usuario), set())
        self.assertEqual(tipos_visibles(self.usuario), [])

    def test_cada_permiso_concede_solo_lo_suyo(self):
        for tipo in Tipo:
            ver = codigo("ver", tipo)
            for accion in Accion:
                with self.subTest(tipo=tipo, accion=accion):
                    concedidos = {ver, codigo(accion, tipo)}
                    self.assertEqual(permitido(self.con(*concedidos)), concedidos)

    def test_cada_permiso_que_falta_se_deniega(self):
        for falta in CODIGOS:
            if falta.startswith("ver"):
                continue
            with self.subTest(falta=falta):
                resto = set(CODIGOS) - {falta}
                self.assertEqual(permitido(self.con(*resto)), resto)

    def test_sin_ver_no_se_puede_nada_de_ese_tipo(self):
        for tipo in Tipo:
            with self.subTest(tipo=tipo):
                usuario = self.con(*(set(CODIGOS) - {codigo("ver", tipo)}))
                self.assertEqual(acciones_de(usuario, tipo), set())
                self.assertNotIn(tipo, tipos_visibles(usuario))

    def test_un_administrador_puede_todo_sin_permisos_asignados(self):
        admin = crear_admin()
        self.assertTrue(es_admin(admin))
        self.assertEqual(permitido(admin), set(CODIGOS))
        self.assertEqual(tipos_visibles(admin), list(Tipo))

    def test_una_cuenta_que_no_esta_activa_no_puede_nada(self):
        casos = {"bloqueado": timezone.now(), "inactivo": None}
        for estado, bloqueado_at in casos.items():
            for admin in (True, False):
                with self.subTest(estado=estado, admin=admin):
                    usuario = crear_usuario(
                        f"{estado}-{int(admin)}@example.com",
                        admin=admin,
                        permisos=CODIGOS,
                        estado=estado,
                        bloqueado_at=bloqueado_at,
                    )
                    self.assertEqual(permitido(usuario), set())
                    self.assertFalse(es_admin(usuario))

    def test_sin_sesion_no_se_puede_nada(self):
        self.assertEqual(permitido(AnonymousUser()), set())


class DescribirTests(SimpleTestCase):
    def test_agrupa_por_tipo(self):
        casos = [
            ([], "Ninguno"),
            (["ver_proveedor"], "Proveedor: ver."),
            (
                ["ver_proveedor", "editar_cliente", "ver_cliente"],
                "Cliente: ver, editar. Proveedor: ver.",
            ),
        ]
        for codigos, texto in casos:
            with self.subTest(codigos=codigos):
                self.assertEqual(describir(codigos), texto)


class TiposSinVerTests(SimpleTestCase):
    def test_indica_los_tipos_con_alguna_accion_y_sin_ver(self):
        casos = [
            ([], []),
            (CODIGOS, []),
            (["ver_cliente"], []),
            (["ver_cliente", "editar_cliente"], []),
            (["editar_cliente"], [Tipo.CLIENTE]),
            (["ver_cliente", "eliminar_proveedor"], [Tipo.PROVEEDOR]),
            (["agregar_cliente", "agregar_proveedor"], [Tipo.CLIENTE, Tipo.PROVEEDOR]),
        ]
        for codigos, esperados in casos:
            with self.subTest(codigos=codigos):
                self.assertEqual(tipos_sin_ver(codigos), esperados)
