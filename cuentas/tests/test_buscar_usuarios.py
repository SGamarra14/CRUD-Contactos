from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from cuentas.selectores import buscar_cuentas
from cuentas.tests.utiles import crear_admin, crear_usuario

LISTADO = "/usuarios/"


class BuscarUsuariosTests(TestCase):
    def setUp(self):
        self.client.force_login(crear_admin())
        crear_usuario("jose@example.com", first_name="José", last_name="Núñez")
        crear_usuario(
            "rosa@example.com",
            first_name="Rosa",
            last_name="Núñez",
            estado="bloqueado",
            bloqueado_at=timezone.now(),
        )
        crear_usuario("luz@example.com", first_name="Luz", last_name="Díaz", estado="inactivo")

    def buscar(self, texto, estado=""):
        datos = {"texto": texto, "estado": estado}
        return self.client.post(f"{LISTADO}buscar/", datos, follow=True)

    def correos(self, pagina):
        return {cuenta.email.split("@")[0] for cuenta in pagina.context["pagina"]}

    def test_encuentra_por_nombre_y_por_correo_sin_tildes_ni_mayusculas(self):
        casos = {
            "JOSE": {"jose"},
            "nunez": {"jose", "rosa"},
            "ROSA núñ": {"rosa"},
            "Núñez  Rosa": {"rosa"},
            "luz@EXAMPLE": {"luz"},
            "example.com": {"admin", "jose", "rosa", "luz"},
            "  ": {"admin", "jose", "rosa", "luz"},
            "100%": set(),
        }
        for texto, esperados in casos.items():
            with self.subTest(texto=texto):
                encontradas = {c.email.split("@")[0] for c in buscar_cuentas(texto)}
                self.assertEqual(encontradas, esperados)

    def test_filtra_por_cada_estado_e_ignora_uno_que_no_existe(self):
        casos = {
            "activo": {"admin", "jose"},
            "bloqueado": {"rosa"},
            "inactivo": {"luz"},
            "otro": {"admin", "jose", "rosa", "luz"},
        }
        for estado, esperados in casos.items():
            with self.subTest(estado=estado):
                pagina = self.client.get(LISTADO, {"estado": estado})
                self.assertEqual(self.correos(pagina), esperados)
        self.assertContains(
            self.client.get(LISTADO, {"estado": "inactivo"}),
            'href="/usuarios/?estado=inactivo" aria-current="page">Inactivos</a>',
        )

    def test_el_texto_y_el_estado_se_combinan_y_el_texto_no_esta_en_ninguna_direccion(self):
        pagina = self.buscar("nunez", "bloqueado")
        self.assertEqual(pagina.redirect_chain, [("/usuarios/?estado=bloqueado", 302)])
        self.assertEqual(self.correos(pagina), {"rosa"})
        self.assertContains(pagina, 'value="nunez"')
        self.assertNotRegex(pagina.content.decode(), r'(href|action)="[^"]*nunez')
        # Al cambiar de estado se conserva el texto, y al limpiar, el estado.
        self.assertEqual(self.correos(self.client.get(f"{LISTADO}?estado=activo")), {"jose"})
        pagina = self.buscar(["nunez", ""], "inactivo")
        self.assertEqual(self.correos(pagina), {"luz"})
        self.assertNotContains(pagina, "Limpiar")

    def test_sin_coincidencias_lo_indica_sin_interpretar_el_texto(self):
        self.assertContains(
            self.buscar("<b>nadie"), "Ninguna cuenta coincide con «&lt;b&gt;nadie»."
        )

    def test_sin_cuentas_en_un_estado_lo_indica(self):
        buscar_cuentas("rosa").update(estado="activo", is_active=True, bloqueado_at=None)
        pagina = self.client.get(LISTADO, {"estado": "bloqueado"})
        self.assertContains(pagina, "No hay cuentas en este estado.")

    def test_las_consultas_no_aumentan_con_las_cuentas(self):
        self.buscar("example", "activo")
        ruta = f"{LISTADO}?estado=activo"
        with CaptureQueriesContext(connection) as con_pocas:
            self.client.get(ruta)
        for i in range(10):
            crear_usuario(f"u{i}@example.com", permisos=["ver_cliente"])
        with self.assertNumQueries(len(con_pocas)):
            self.assertContains(self.client.get(ruta), "12 cuentas")

    def test_solo_acepta_post_de_un_administrador_y_valores_validos(self):
        self.assertEqual(self.client.get(f"{LISTADO}buscar/?texto=rosa").status_code, 405)
        for texto, estado in (("x" * 255, ""), ("a\x00b", ""), ("rosa", "otro")):
            with self.subTest(texto=texto[:5], estado=estado):
                self.assertEqual(self.buscar(texto, estado).status_code, 400)
        self.client.force_login(crear_usuario())
        self.assertEqual(self.buscar("rosa").status_code, 403)
