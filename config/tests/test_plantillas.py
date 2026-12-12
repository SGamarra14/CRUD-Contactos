from django.contrib.staticfiles import finders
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

    def test_bootstrap_se_sirve_desde_el_proyecto(self):
        self.assertIsNotNone(finders.find("vendor/bootstrap/bootstrap.min.css"))
        self.assertNotIn("https://", render_to_string("base.html"))
