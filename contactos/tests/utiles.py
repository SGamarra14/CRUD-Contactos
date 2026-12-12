"""Ayudas compartidas por las pruebas de contactos."""
import io

from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image

from contactos.models import Contacto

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


def guardar_contacto(usuario, **cambios):
    """Guarda un contacto directamente, sin servicios ni auditoría."""
    datos = {
        "nombres": "Rosa",
        "apellidos": "Quispe",
        "tipo": "cliente",
        "tipo_documento": "dni",
        "numero_documento": "12345678",
        "foto": "contactos/prueba.jpg",
        "foto_mime": "image/jpeg",
        "foto_bytes": 100,
        "created_by": usuario,
        "updated_by": usuario,
    }
    return Contacto.objects.create(**{**datos, **cambios})


def datos_de_contacto(**cambios):
    """Argumentos válidos para `services.crear_contacto`, salvo usuario e IP."""
    datos = {
        "nombres": "Rosa",
        "apellidos": "Quispe",
        "tipo": "cliente",
        "tipo_documento": "dni",
        "numero_documento": "12345678",
        "razon_social": "",
    }
    medios = {
        "telefonos": [{"numero": "987 654 321", "tipo": "movil"}],
        "correos": ["rosa@example.com"],
        "foto": foto(),
    }
    for clave, valor in cambios.items():
        (medios if clave in medios else datos)[clave] = valor
    return {"datos": datos, **medios}


def fotos_guardadas():
    return default_storage.listdir("contactos")[1] if default_storage.exists("contactos") else []
