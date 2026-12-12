"""Comprueba que todas las pantallas comparten la misma base visual."""
import re
from pathlib import Path

from django import forms
from django.conf import settings
from django.core.paginator import Paginator
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.views.defaults import server_error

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
