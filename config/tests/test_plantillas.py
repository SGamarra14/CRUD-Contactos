import re

from django.template.loader import render_to_string
from django.test import SimpleTestCase


class PlantillasBaseTests(SimpleTestCase):
    def test_las_paginas_de_error_estan_en_espanol(self):
        textos = {
            "400.html": "No se pudo completar",
            "403.html": "No tienes permiso",
            "403_csrf.html": "El formulario caducó",
            "404.html": "No encontramos esta página",
            "500.html": "Ocurrió un error",
        }
        for plantilla, texto in textos.items():
            with self.subTest(plantilla=plantilla):
                self.assertIn(texto, render_to_string(plantilla))

    def test_lo_que_no_se_sirve_desde_el_proyecto_lleva_huella(self):
        """Solo se confía en un archivo externo si el navegador puede comprobar que no cambió."""
        externos = re.findall(r"<(?:link|script)\b[^>]*https://[^>]*>", render_to_string("base.html"))
        sin_huella = [etiqueta for etiqueta in externos if "integrity=" not in etiqueta]
        self.assertGreater(len(externos), len(sin_huella))
        self.assertEqual(len(sin_huella), 1)
        self.assertIn("https://fonts.googleapis.com/", sin_huella[0])
