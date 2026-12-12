"""Ayudas compartidas por las pruebas de contactos."""
import io

from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image

from contactos.models import Contacto
from cuentas.tests.utiles import crear_usuario

# Las pruebas no escriben en la carpeta media/ del proyecto.
fotos_en_memoria = override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
)


def crear_editor(email="usuario@example.com"):
    """Cuenta que puede todo con los contactos de ambos tipos, salvo eliminarlos."""
    permisos = [f"{a}_{t}" for a in ("ver", "agregar", "editar") for t in ("cliente", "proveedor")]
    return crear_usuario(email, permisos=permisos)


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
        "dni": "12345678",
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
        "dni": "12345678",
    }
    medios = {
        "tipo": "cliente",
        "telefonos": [{"numero": "987 654 321", "tipo": "movil"}],
        "correos": ["rosa@example.com"],
        "foto": foto(),
    }
    for clave, valor in cambios.items():
        (medios if clave in medios else datos)[clave] = valor
    return {"datos": datos, **medios}


def datos_editados(**cambios):
    """Lo mismo para `services.editar_contacto`: sin tipo, y sin foto nueva salvo que se indique."""
    datos = datos_de_contacto(**{"foto": None, **cambios})
    del datos["tipo"]
    return datos


def fotos_guardadas():
    return default_storage.listdir("contactos")[1] if default_storage.exists("contactos") else []


def filas(prefijo, *valores):
    """Datos que envía el navegador para un conjunto de filas."""
    datos = {f"{prefijo}-TOTAL_FORMS": len(valores), f"{prefijo}-INITIAL_FORMS": 0}
    for i, fila in enumerate(valores):
        datos.update({f"{prefijo}-{i}-{campo}": valor for campo, valor in fila.items()})
    return datos


def formulario_enviado(**cambios):
    """Lo que envía el navegador al guardar un contacto. Un valor None omite el campo."""
    datos = {
        "nombres": "Rosa",
        "apellidos": "Quispe",
        "dni": "12345678",
        "foto": foto(),
        **filas("telefonos", {"numero": "987 654 321", "tipo": "movil"}),
        **filas("correos", {"email": "rosa@example.com"}),
        **cambios,
    }
    return {clave: valor for clave, valor in datos.items() if valor is not None}
