"""Validación y limpieza de los datos de un contacto.

Son funciones puras que usan tanto los formularios (para mostrar el error junto al campo) como los
servicios (para que la regla se cumpla aunque no haya formulario). Todas devuelven el valor limpio
o lanzan ValidationError con un mensaje para la persona.
"""
import re
import unicodedata

import phonenumbers
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import models
from PIL import Image
from phonenumbers import PhoneNumberType

from contactos import prefijos


class Tipo(models.TextChoices):
    CLIENTE = "cliente", "Cliente"
    PROVEEDOR = "proveedor", "Proveedor"

    @property
    def plural(self):
        return {"cliente": "Clientes", "proveedor": "Proveedores"}[self]


# --- Nombres ---------------------------------------------------------------------------------

LARGO_NOMBRE = 100


def limpiar_nombre(texto):
    # NFC une la letra y su tilde cuando llegan separadas, como ocurre al copiar desde macOS.
    texto = unicodedata.normalize("NFC", texto).replace("’", "'")
    texto = " ".join(texto.split())
    if not texto:
        raise ValidationError("Este campo es obligatorio.")
    if len(texto) > LARGO_NOMBRE:
        raise ValidationError(f"Usa como máximo {LARGO_NOMBRE} caracteres.")
    if not all(letra.isalpha() or letra in " '-" for letra in texto):
        raise ValidationError("Usa solo letras, espacios, apóstrofo y guion.")
    if not any(letra.isalpha() for letra in texto):
        raise ValidationError("Escribe al menos una letra.")
    return texto


# --- DNI -------------------------------------------------------------------------------------


def limpiar_dni(texto):
    dni = texto.strip()
    # [0-9] en lugar de \d, que también acepta dígitos de otros alfabetos.
    if not re.fullmatch(r"[0-9]{8}", dni):
        raise ValidationError("El DNI tiene 8 dígitos.")
    return dni


# --- Teléfonos y correos ---------------------------------------------------------------------


class TipoTelefono(models.TextChoices):
    MOVIL = "movil", "Móvil"
    FIJO = "fijo", "Fijo"


# Las clases que el plan telefónico distingue con claridad. En algunos países, como Estados Unidos, un
# número puede ser de ambas; y los 0800 no son de ninguna. Ahí vale lo que indique la persona.
CLASE_SEGUN_EL_PLAN = {
    PhoneNumberType.MOBILE: TipoTelefono.MOVIL,
    PhoneNumberType.FIXED_LINE: TipoTelefono.FIJO,
}


def limpiar_telefono(texto, *, pais=None, tipo=None):
    """Devuelve (número en formato E.164, código de país). Sin "+" ni `pais`, se asume Perú.

    Con `pais`, el elegido en la lista, el número debe llevar su prefijo. Con `tipo`, no puede ser de
    la otra clase.
    """
    invalido = ValidationError("El número no existe en el plan telefónico de su país.")
    try:
        numero = phonenumbers.parse(texto, pais or prefijos.PERU)
    except phonenumbers.NumberParseException:
        raise invalido from None
    if numero.extension:
        # El formato internacional no admite anexos: guardarlo sin avisar perdería el dato.
        raise ValidationError("Escribe el número sin el anexo.")
    if pais and numero.country_code != prefijos.prefijo(pais):
        raise ValidationError(
            f"El número empieza con +{numero.country_code}. Elige ese prefijo en la lista."
        )
    # La librería convierte letras en dígitos ("1-800-FLOWERS"); aquí son un error al escribir.
    if any(letra.isalpha() for letra in texto) or not phonenumbers.is_valid_number(numero):
        raise invalido
    # Puede no ser el elegido: Canadá y Estados Unidos, por ejemplo, comparten +1.
    pais = phonenumbers.region_code_for_number(numero)
    if pais is None or len(pais) != 2:
        # Por ejemplo, los +800 internacionales, que no pertenecen a ningún país.
        raise ValidationError("El número no pertenece a ningún país.")
    clase = CLASE_SEGUN_EL_PLAN.get(phonenumbers.number_type(numero))
    if tipo and clase and tipo != clase:
        raise ValidationError(f"Este número es {clase.label.lower()}.")
    return phonenumbers.format_number(numero, phonenumbers.PhoneNumberFormat.E164), pais


def limpiar_correo(texto):
    correo = texto.strip().lower()
    validate_email(correo)
    return correo


# --- Foto ------------------------------------------------------------------------------------

BYTES_MAXIMOS_FOTO = 2 * 1024 * 1024

# Pillow llama MPO al JPEG con varias imágenes que producen algunos teléfonos.
MIME_POR_FORMATO = {
    "JPEG": "image/jpeg",
    "MPO": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}


def validar_foto(archivo):
    """Comprueba la foto por su contenido y devuelve su tipo MIME. Ignora nombre y extensión."""
    if archivo.size > BYTES_MAXIMOS_FOTO:
        raise ValidationError("La foto pesa más de 2 MB.")
    try:
        archivo.seek(0)
        Image.open(archivo, formats=["JPEG", "PNG", "WEBP"]).verify()
        # verify() no detecta archivos cortados y obliga a abrir la imagen otra vez.
        archivo.seek(0)
        imagen = Image.open(archivo, formats=["JPEG", "PNG", "WEBP"])
        if imagen.width * imagen.height > Image.MAX_IMAGE_PIXELS:
            # Pesa poco, pero al abrirla podría agotar la memoria.
            raise ValueError("Imagen desproporcionada")
        imagen.load()
    except Exception as error:
        # Un archivo dañado puede provocar casi cualquier error dentro de Pillow.
        raise ValidationError("El archivo no es una foto JPG, PNG o WebP válida.") from error
    archivo.seek(0)
    return MIME_POR_FORMATO[imagen.format]
