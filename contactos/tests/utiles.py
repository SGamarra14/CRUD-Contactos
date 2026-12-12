"""Ayudas compartidas por las pruebas de contactos."""
import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image

# Las pruebas no escriben en la carpeta media/ del proyecto.
fotos_en_memoria = override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
)


def bytes_de_imagen(formato="JPEG", **opciones):
    salida = io.BytesIO()
    Image.new("RGB", (20, 20), "navy").save(salida, formato, **opciones)
    return salida.getvalue()


def foto(contenido=None, nombre="foto.jpg"):
    return SimpleUploadedFile(nombre, bytes_de_imagen() if contenido is None else contenido)
