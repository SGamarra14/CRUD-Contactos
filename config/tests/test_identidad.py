"""Comprueba que todas las pantallas comparten la misma base visual."""
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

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
