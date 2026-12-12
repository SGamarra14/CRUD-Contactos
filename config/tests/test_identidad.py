"""Comprueba que todas las pantallas comparten la misma base visual."""
import re
from pathlib import Path

from django import forms
from django.conf import settings
from django.core.paginator import Paginator
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.views.defaults import server_error

from cuentas.tests.utiles import crear_admin

PLANTILLAS = sorted(
    ruta
    for carpeta in ("templates", "contactos/templates", "cuentas/templates")
    for ruta in (Path(settings.BASE_DIR) / carpeta).rglob("*.html")
)
# Google Fonts entrega una hoja distinta a cada navegador: no puede llevar integrity.
SIN_HUELLA = "https://fonts.googleapis.com/"


class RecursosExternosTests(SimpleTestCase):
    def test_llevan_version_fija_y_huella(self):
        revisados = 0
        for ruta in PLANTILLAS:
            etiquetas = re.findall(r"<(?:link|script)\b[^>]*https?://[^>]*>", ruta.read_text("utf-8"))
            for etiqueta in etiquetas:
                with self.subTest(plantilla=ruta.name, etiqueta=etiqueta):
                    revisados += 1
                    if SIN_HUELLA in etiqueta:
                        continue
                    self.assertRegex(etiqueta, r"https://cdn\.jsdelivr\.net/npm/[^\"]+@\d+\.\d+\.\d+/")
                    self.assertRegex(etiqueta, r'integrity="sha384-[A-Za-z0-9+/]{64}"')
                    self.assertIn('crossorigin="anonymous"', etiqueta)
        self.assertGreater(revisados, 2)


class PlantillasTests(SimpleTestCase):
    def test_ninguna_escribe_colores_ni_decide_permisos(self):
        prohibido = {
            "un color": r"#[0-9a-fA-F]{3,8}\b(?![\w-])|\brgba?\(|\bhsla?\(",
            "un estilo propio": r"\sstyle=|<style",
            # De la persona que mira. Que la cuenta mostrada sea de un administrador sí es un dato.
            "un permiso": r"\buser\.(is_|has_|user_permissions)|\bperms\.",
        }
        self.assertGreater(len(PLANTILLAS), 40)
        for ruta in PLANTILLAS:
            for nombre, patron in prohibido.items():
                with self.subTest(plantilla=ruta.name, contiene=nombre):
                    texto = ruta.read_text("utf-8").replace("user.is_authenticated", "")
                    self.assertNotRegex(texto, patron)

    def test_toda_pantalla_con_sesion_usa_la_cabecera_comun(self):
        """Salvo las que son un solo mensaje, cuyo título es el de la página."""
        pantallas = 0
        for ruta in PLANTILLAS:
            texto = ruta.read_text("utf-8")
            if not re.search(r'{% extends ("base\.html"|marco|"components/confirmacion)', texto):
                continue
            with self.subTest(plantilla=ruta.name):
                pantallas += 1
                if "{% block cabecera %}" in texto:
                    self.assertIn("es_pagina=True", texto)
                elif ruta.parent.name not in ("templates", "components"):
                    self.assertRegex(texto, r"{% block encabezado %}.+{% endblock %}")
                    self.assertNotIn("<h1", texto)
        self.assertGreater(pantallas, 15)


class ComponentesComunesTests(TestCase):
    """Con la petición, que los enlaces de la paginación necesitan para conservar los filtros."""

    def mostrar(self, plantilla, direccion="/", **contexto):
        return render_to_string(plantilla, contexto, RequestFactory().get(direccion))

    def test_la_paginacion_conserva_los_filtros(self):
        pagina = Paginator(range(50), 20).page(2)
        direccion = "/x/?estado=activo&pagina=2"
        html = self.mostrar("components/paginacion.html", direccion, pagina=pagina)
        self.assertIn("Página 2 de 3", html)
        self.assertIn('href="?estado=activo&amp;pagina=1"', html)
        self.assertIn('href="?estado=activo&amp;pagina=3"', html)

    def test_con_una_sola_pagina_no_hay_paginacion(self):
        pagina = Paginator(range(5), 20).page(1)
        self.assertEqual(self.mostrar("components/paginacion.html", pagina=pagina).strip(), "")

    def test_el_campo_enlaza_su_ayuda_y_sus_errores(self):
        class Formulario(forms.Form):
            dato = forms.CharField(help_text="Ayuda", widget=forms.TextInput)

        html = self.mostrar("components/campo.html", campo=Formulario({})["dato"])
        self.assertIn('aria-describedby="id_dato_helptext id_dato_error"', html)
        self.assertIn('aria-invalid="true"', html)
        for texto in ('for="id_dato"', 'id="id_dato_helptext"', 'id="id_dato_error"'):
            with self.subTest(texto=texto):
                self.assertIn(texto, html)

    def test_un_aviso_de_error_no_se_cierra_solo(self):
        for nivel, papel, se_cierra in (("success", "status", "true"), ("danger", "alert", "false")):
            with self.subTest(nivel=nivel):
                html = self.mostrar("components/toast.html", texto="<b>Hola</b>", nivel=nivel)
                self.assertIn(f'role="{papel}"', html)
                self.assertIn(f'data-bs-autohide="{se_cierra}"', html)
                self.assertIn("&lt;b&gt;Hola", html)

    def test_el_estado_vacio_lleva_icono_y_mensaje(self):
        html = self.mostrar("components/empty_state.html", icono="users", titulo="Nada", texto="Aún")
        for texto in ("ti-users", "Nada", "Aún"):
            with self.subTest(texto=texto):
                self.assertIn(texto, html)


class PaginasDeErrorTests(SimpleTestCase):
    """Se muestran sin contexto y, al ser SimpleTestCase, cualquier consulta a la base fallaría."""

    def test_todas_tienen_titulo_y_boton_para_volver(self):
        for plantilla in ("400.html", "403.html", "403_csrf.html", "404.html", "500.html"):
            with self.subTest(plantilla=plantilla):
                html = render_to_string(plantilla)
                self.assertEqual(html.count("<h1"), 1)
                self.assertRegex(html, r'<a class="btn btn-primary" href="/">.*Volver al inicio</a>')
                self.assertIn("css/app.css", html)

    def test_un_error_del_servidor_se_muestra_sin_sesion_ni_base_de_datos(self):
        respuesta = server_error(RequestFactory().get("/"))
        self.assertEqual(respuesta.status_code, 500)
        self.assertIn("Ocurrió un error", respuesta.content.decode())


class PanelTecnicoTests(TestCase):
    """El panel de Django se reconoce como parte del sistema, sin repetir sus colores."""

    def test_todas_sus_pantallas_llevan_el_nombre_el_logo_y_los_estilos(self):
        self.client.force_login(crear_admin())
        for ruta in ("/admin/", "/admin/cuentas/", "/admin/cuentas/auditoriacuenta/"):
            pagina = self.client.get(ruta)
            for texto in ("Gestor de contactos", "img/logo.svg", "css/app.css", "css/admin.css"):
                with self.subTest(ruta=ruta, texto=texto):
                    self.assertContains(pagina, texto)
            # Django activaría el modo oscuro según el equipo.
            for texto in ("dark_mode", "theme-toggle"):
                with self.subTest(ruta=ruta, texto=texto):
                    self.assertNotContains(pagina, texto)

    def test_su_hoja_solo_usa_colores_de_app_css(self):
        carpeta = Path(settings.BASE_DIR) / "static/css"
        admin, comun = ((carpeta / f).read_text("utf-8") for f in ("admin.css", "app.css"))
        self.assertNotRegex(admin, r"#[0-9a-fA-F]{3,8}\b(?=\s*;)|rgb|hsl")
        usadas = set(re.findall(r"var\((--[\w-]+)\)", admin))
        self.assertGreater(len(usadas), 10)
        self.assertLessEqual(usadas, set(re.findall(r"^\s*(--gc-[\w-]+):", comun, re.MULTILINE)))
