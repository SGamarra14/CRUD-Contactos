"""Convierte los registros de auditoría de un contacto en datos legibles para las pantallas."""
from dataclasses import dataclass
from pathlib import PurePosixPath

from django.utils.dateparse import parse_datetime
from django.utils.formats import date_format
from django.utils.timezone import localtime

from contactos.validadores import Tipo, TipoTelefono


def _telefonos(estado):
    return [
        f"{telefono['numero']} ({TipoTelefono(telefono['tipo']).label}, {telefono['pais']})"
        for telefono in estado["telefonos"]
    ]


def _tipo(estado):
    # Hasta el 2026-12-12 un contacto podía ser de los dos tipos, y la auditoría no se puede modificar.
    return dict(Tipo.choices).get(estado["tipo"], "Cliente y proveedor")


def _dni(estado):
    # Los primeros registros lo guardaron con otro nombre, y la auditoría no se puede modificar.
    return estado["dni"] if "dni" in estado else estado["numero_documento"]


def _eliminado(estado):
    if not estado["deleted_at"]:
        return "No"
    return date_format(localtime(parse_datetime(estado["deleted_at"])), "d/m/Y H:i")


# Etiqueta y forma de mostrar cada dato. Las listas ocupan una línea por elemento.
DATOS = [
    ("Nombres", lambda estado: estado["nombres"]),
    ("Apellidos", lambda estado: estado["apellidos"]),
    ("Tipo", _tipo),
    ("DNI", _dni),
    ("Teléfonos", _telefonos),
    ("Correos", lambda estado: estado["correos"]),
    ("Eliminado", _eliminado),
]


@dataclass
class Foto:
    """Una foto que el contacto tiene o tuvo. `id` es el nombre del archivo, un UUID."""

    id: str
    ruta: str
    mime: str
    es_actual: bool
    borrada: bool

    @property
    def se_puede_borrar(self):
        """La actual no: es obligatoria, y la de un contacto eliminado hace falta al restaurarlo."""
        return not self.es_actual and not self.borrada


def _id_de_foto(ruta):
    return PurePosixPath(ruta).stem


def fotos_de(contacto):
    """Todas las fotos que figuran en el historial del contacto, por su id."""
    borradas = set(contacto.auditoria.values_list("foto_borrada", flat=True))
    fotos = {}
    for estados in contacto.auditoria.values_list("datos_antes", "datos_despues"):
        for estado in filter(None, estados):
            ruta = estado["foto"]
            fotos[_id_de_foto(ruta)] = Foto(
                id=_id_de_foto(ruta),
                ruta=ruta,
                mime=estado["foto_mime"],
                es_actual=ruta == contacto.foto.name,
                borrada=ruta in borradas,
            )
    return fotos


def fila(etiqueta, antes, despues):
    """Un dato antes y después. Una lista ocupa una línea por elemento."""
    return {
        "etiqueta": etiqueta,
        "antes": antes if isinstance(antes, list) else [antes],
        "despues": despues if isinstance(despues, list) else [despues],
        "cambio": antes != despues,
    }


def _entrada(registro, fotos):
    """Estado completo antes y después, indicando qué datos cambiaron."""
    antes, despues = registro.datos_antes, registro.datos_despues
    foto_antes = fotos[_id_de_foto(antes["foto"])] if antes else None
    foto_despues = fotos[_id_de_foto(despues["foto"])]
    return {
        "registro": registro,
        "filas": [
            fila(etiqueta, mostrar(antes) if antes else "", mostrar(despues))
            for etiqueta, mostrar in DATOS
        ],
        "foto_antes": foto_antes,
        "foto_despues": foto_despues,
        "cambio_la_foto": foto_antes != foto_despues,
    }


def entradas_de(contacto):
    """Cada cambio del contacto, del más reciente al más antiguo, listo para la plantilla."""
    fotos = fotos_de(contacto)
    return [_entrada(r, fotos) for r in contacto.auditoria.select_related("usuario")]


def entrada_de(registro):
    """Un solo cambio, con la misma forma que los del historial."""
    return _entrada(registro, fotos_de(registro.contacto))
