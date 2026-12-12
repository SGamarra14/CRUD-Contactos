"""Convierte los registros de auditoría en filas legibles para la pantalla de historial."""
from django.utils.dateparse import parse_datetime
from django.utils.formats import date_format
from django.utils.timezone import localtime

from contactos.validadores import Tipo, TipoDocumento, TipoTelefono


def _telefonos(estado):
    return [
        f"{telefono['numero']} ({TipoTelefono(telefono['tipo']).label}, {telefono['pais']})"
        for telefono in estado["telefonos"]
    ]


def _eliminado(estado):
    if not estado["deleted_at"]:
        return "No"
    return date_format(localtime(parse_datetime(estado["deleted_at"])), "d/m/Y H:i")


# Etiqueta y forma de mostrar cada dato. Las listas ocupan una línea por elemento.
DATOS = [
    ("Nombres", lambda estado: estado["nombres"]),
    ("Apellidos", lambda estado: estado["apellidos"]),
    ("Tipo", lambda estado: Tipo(estado["tipo"]).label),
    (
        "Documento",
        lambda estado: f"{TipoDocumento(estado['tipo_documento']).label} "
        f"{estado['numero_documento']}",
    ),
    ("Razón social", lambda estado: estado["razon_social"]),
    ("Teléfonos", _telefonos),
    ("Correos", lambda estado: estado["correos"]),
    (
        "Foto",
        lambda estado: f"{estado['foto']} ({estado['foto_mime']}, {estado['foto_bytes']} bytes)",
    ),
    ("Eliminado", _eliminado),
]


def filas_de(registro):
    """Estado completo antes y después, indicando qué datos cambiaron."""
    filas = []
    for etiqueta, mostrar in DATOS:
        antes = mostrar(registro.datos_antes) if registro.datos_antes else ""
        despues = mostrar(registro.datos_despues)
        filas.append(
            {
                "etiqueta": etiqueta,
                "antes": antes if isinstance(antes, list) else [antes],
                "despues": despues if isinstance(despues, list) else [despues],
                "cambio": antes != despues,
            }
        )
    return filas
