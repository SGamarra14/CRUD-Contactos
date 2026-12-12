"""Quién puede hacer qué con cada tipo de contacto. Es el único lugar que lo decide.

Django guarda los permisos en el objeto usuario al consultarlos por primera vez. Cada petición carga
un usuario nuevo, así que un cambio de permisos rige desde la siguiente.
"""
from django.db.models import TextChoices

from contactos.validadores import Tipo


class Accion(TextChoices):
    VER = "ver", "Ver"
    AGREGAR = "agregar", "Agregar"
    EDITAR = "editar", "Editar"
    ELIMINAR = "eliminar", "Eliminar"


def codigo(accion, tipo):
    """Nombre del permiso en Django, como "ver_cliente"."""
    return f"{accion}_{tipo}"


# Siempre en este orden, también en la auditoría.
CODIGOS = [codigo(accion, tipo) for tipo in Tipo for accion in Accion]


def es_admin(usuario):
    return usuario.is_active and usuario.is_staff


def puede(usuario, accion, tipo):
    """Toda acción exige también poder ver: una combinación inválida no concede nada."""
    if es_admin(usuario):
        return True
    return all(
        usuario.has_perm(f"contactos.{codigo(necesaria, tipo)}")
        for necesaria in (Accion.VER, accion)
    )


def tipos_visibles(usuario):
    return [tipo for tipo in Tipo if puede(usuario, Accion.VER, tipo)]


def acciones_de(usuario, tipo):
    """Acciones permitidas en un tipo, para que las pantallas muestren solo esas."""
    return {accion for accion in Accion if puede(usuario, accion, tipo)}


def tipos_sin_ver(codigos):
    """Tipos que tienen alguna acción en esa lista de permisos, pero no el de ver."""
    return [
        tipo
        for tipo in Tipo
        if codigo(Accion.VER, tipo) not in codigos
        and any(codigo(accion, tipo) in codigos for accion in Accion)
    ]


def describir(codigos):
    """Una lista de permisos en palabras: "Cliente: ver, editar. Proveedor: ver."."""
    partes = []
    for tipo in Tipo:
        acciones = [a.label.lower() for a in Accion if codigo(a, tipo) in codigos]
        if acciones:
            partes.append(f"{tipo.label}: {', '.join(acciones)}.")
    return " ".join(partes) or "Ninguno"
