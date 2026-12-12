import os
import subprocess
import sys
from datetime import datetime, timezone

from django.conf import settings
from django.template import Context, Template
from django.test import SimpleTestCase


def cargar_settings(**variables):
    """Importa la configuración en otro proceso, con las variables de entorno indicadas."""
    return subprocess.run(
        [sys.executable, "-c", "import config.settings"],
        cwd=settings.BASE_DIR,
        env={**os.environ, **variables},
        capture_output=True,
        text=True,
    )


class ClaveSecretaTests(SimpleTestCase):
    def test_no_arranca_en_produccion_con_la_clave_de_ejemplo(self):
        resultado = cargar_settings(DEBUG="False", SECRET_KEY=settings.SECRET_KEY_DE_EJEMPLO)
        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("ImproperlyConfigured", resultado.stderr)

    def test_arranca_en_produccion_con_una_clave_propia(self):
        resultado = cargar_settings(DEBUG="False", SECRET_KEY="una-clave-propia")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_arranca_en_desarrollo_con_la_clave_de_ejemplo(self):
        resultado = cargar_settings(DEBUG="True", SECRET_KEY=settings.SECRET_KEY_DE_EJEMPLO)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_la_clave_de_ejemplo_es_la_de_env_example(self):
        ejemplo = (settings.BASE_DIR / ".env.example").read_text(encoding="utf-8")
        self.assertIn(f"SECRET_KEY={settings.SECRET_KEY_DE_EJEMPLO}\n", ejemplo)


class IdiomaYHoraTests(SimpleTestCase):
    def test_las_fechas_se_muestran_en_espanol_y_en_hora_de_lima(self):
        fecha = datetime(2026, 1, 2, 3, 0, tzinfo=timezone.utc)
        texto = Template("{{ fecha|date:'j \\d\\e F H:i' }}").render(Context({"fecha": fecha}))
        self.assertEqual(texto, "1 de enero 22:00")
