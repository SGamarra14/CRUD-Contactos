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


class Tipo(models.TextChoices):
    CLIENTE = "cliente", "Cliente"
    PROVEEDOR = "proveedor", "Proveedor"
    AMBOS = "ambos", "Cliente y proveedor"


class TipoDocumento(models.TextChoices):
    DNI = "dni", "DNI"
    CE = "ce", "Carné de extranjería"
    PASAPORTE = "pasaporte", "Pasaporte"
    RUC = "ruc", "RUC"


def tipos_que_coinciden(tipo):
    """Tipos de contacto que comparten papel con este: "ambos" es cliente y también proveedor."""
    return Tipo.values if tipo == Tipo.AMBOS else [tipo, Tipo.AMBOS]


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


# --- Documento de identidad ------------------------------------------------------------------

LARGO_RAZON_SOCIAL = 200

# [0-9] en lugar de \d, que también acepta dígitos de otros alfabetos.
FORMATOS_DOCUMENTO = {
    TipoDocumento.DNI: (r"[0-9]{8}", "El DNI tiene 8 dígitos."),
    TipoDocumento.CE: (r"[0-9]{9}", "El carné de extranjería tiene 9 dígitos."),
    # Cada país usa su formato: solo se exige lo que todos cumplen.
    TipoDocumento.PASAPORTE: (
        r"[A-Z0-9]{5,12}",
        "El pasaporte tiene entre 5 y 12 letras y números, sin espacios ni guiones.",
    ),
    TipoDocumento.RUC: (
        r"(10|15|16|17|20)[0-9]{9}",
        "El RUC tiene 11 dígitos y empieza con 10, 15, 16, 17 o 20.",
    ),
}


def digito_verificador_ruc(diez_digitos):
    pesos = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)
    suma = sum(int(digito) * peso for digito, peso in zip(diez_digitos, pesos))
    return str((11 - suma % 11) % 10)


def limpiar_documento(tipo_documento, numero):
    if tipo_documento not in FORMATOS_DOCUMENTO:
        raise ValidationError("Elige un tipo de documento.")
    # En mayúsculas, para que "ab123456" y "AB123456" sean el mismo pasaporte.
    numero = numero.strip().upper()
    formato, mensaje = FORMATOS_DOCUMENTO[tipo_documento]
    if not re.fullmatch(formato, numero):
        raise ValidationError(mensaje)
    if tipo_documento == TipoDocumento.RUC and numero[10] != digito_verificador_ruc(numero[:10]):
        raise ValidationError("El RUC no es válido: revisa los dígitos.")
    return numero


def validar_documento_para_tipo(tipo, tipo_documento):
    if tipo_documento == TipoDocumento.RUC and tipo != Tipo.PROVEEDOR:
        raise ValidationError(
            "El RUC solo se acepta para proveedores. "
            "Usa DNI, carné de extranjería o pasaporte."
        )


def limpiar_razon_social(tipo_documento, razon_social):
    """Con RUC es obligatoria; con otro documento no existe y se descarta."""
    if tipo_documento != TipoDocumento.RUC:
        return ""
    razon_social = " ".join(razon_social.split())
    if not razon_social:
        raise ValidationError("La razón social es obligatoria con RUC.")
    if len(razon_social) > LARGO_RAZON_SOCIAL:
        raise ValidationError(f"Usa como máximo {LARGO_RAZON_SOCIAL} caracteres.")
    return razon_social


def documentos_equivalentes(tipo_documento, numero):
    """Documentos que pertenecen a la misma persona, incluido el propio.

    El RUC que empieza con 10 se forma con el DNI: "10" + DNI + dígito verificador.
    """
    equivalentes = [(tipo_documento, numero)]
    if tipo_documento == TipoDocumento.DNI:
        base = f"10{numero}"
        equivalentes.append((TipoDocumento.RUC, base + digito_verificador_ruc(base)))
    elif tipo_documento == TipoDocumento.RUC and numero.startswith("10"):
        equivalentes.append((TipoDocumento.DNI, numero[2:10]))
    return equivalentes


def clave_documento(tipo_documento, numero):
    """Identifica un documento en la casilla que confirma un repetido: "dni:12345678"."""
    return f"{tipo_documento}:{numero}"


# --- Teléfonos y correos ---------------------------------------------------------------------


class TipoTelefono(models.TextChoices):
    MOVIL = "movil", "Móvil"
    FIJO = "fijo", "Fijo"


def limpiar_telefono(texto):
    """Devuelve (número en formato E.164, código de país). Sin "+", se asume Perú."""
    invalido = ValidationError("El número no existe en el plan telefónico de su país.")
    try:
        numero = phonenumbers.parse(texto, "PE")
    except phonenumbers.NumberParseException:
        raise invalido from None
    if numero.extension:
        # El formato internacional no admite anexos: guardarlo sin avisar perdería el dato.
        raise ValidationError("Escribe el número sin el anexo.")
    # La librería convierte letras en dígitos ("1-800-FLOWERS"); aquí son un error al escribir.
    if any(letra.isalpha() for letra in texto) or not phonenumbers.is_valid_number(numero):
        raise invalido
    pais = phonenumbers.region_code_for_number(numero)
    if pais is None or len(pais) != 2:
        # Por ejemplo, los +800 internacionales, que no pertenecen a ningún país.
        raise ValidationError("El número no pertenece a ningún país.")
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
