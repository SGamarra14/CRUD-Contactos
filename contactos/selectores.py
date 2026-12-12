"""Todas las lecturas de contactos. Cada una recibe a la persona y solo entrega lo que puede ver.

Las vistas no usan el modelo directamente: así no pueden olvidar el filtro.
"""
import re
import unicodedata
from contextlib import suppress

from django.core.exceptions import ValidationError
from django.db.models import CharField, Exists, OuterRef, Q, Value
from django.db.models.functions import Concat

from contactos import validadores
from contactos.models import Contacto, Correo, Telefono
from contactos.permisos import es_admin, tipos_visibles


def vigentes(usuario):
    """Contactos no eliminados de los tipos que puede ver."""
    return Contacto.objects.filter(tipo__in=tipos_visibles(usuario))


def accesibles(usuario):
    """Los que puede abrir por su dirección. Un administrador también abre los eliminados."""
    return Contacto.todos.all() if es_admin(usuario) else vigentes(usuario)


def eliminados(usuario):
    """Solo para administradores."""
    contactos = Contacto.todos.filter(deleted_at__isnull=False)
    return contactos if es_admin(usuario) else contactos.none()


def recien_eliminado(usuario, contacto_id):
    """El contacto, si alguien lo eliminó, o None. Solo de un tipo que la persona puede ver.

    Sirve para explicar por qué no se guardó, sin revelar a otros que ese contacto existió.
    """
    return Contacto.todos.filter(
        pk=contacto_id, deleted_at__isnull=False, tipo__in=tipos_visibles(usuario)
    ).first()


def buscar(usuario, tipo, texto):
    """Contactos vigentes de un tipo con ese fragmento en algún dato. Sin texto, todos."""
    contactos = vigentes(usuario).filter(tipo=tipo)
    texto = unicodedata.normalize("NFC", " ".join(texto.split()))
    if not texto:
        return contactos

    # Repetir los nombres al final permite buscar "rosa quispe" y también "quispe rosa".
    contactos = contactos.alias(
        nombre_completo=Concat(
            "nombres", Value(" "), "apellidos", Value(" "), "nombres", output_field=CharField()
        )
    )
    coincide = (
        Q(nombre_completo__unaccent__icontains=texto)
        | Q(dni__contains=texto)
        # Exists, y no un JOIN, para que un contacto con dos coincidencias salga una sola vez.
        | Exists(Correo.objects.filter(contacto=OuterRef("pk"), email__unaccent__icontains=texto))
    )
    # Sin separadores puede no quedar nada que buscar, y eso coincidiría con todos los teléfonos.
    if telefono := re.sub(r"[\s().-]", "", texto):
        coincide_telefono = Q(numero__contains=telefono)
        with suppress(ValidationError):
            # Un número completo se busca como se guarda: "01 4567890" está como +5114567890.
            coincide_telefono |= Q(numero=validadores.limpiar_telefono(texto)[0])
        coincide |= Exists(Telefono.objects.filter(coincide_telefono, contacto=OuterRef("pk")))
    return contactos.filter(coincide)
