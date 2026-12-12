"""Componentes que necesitan algo de lógica. Su HTML está en templates/components/."""
import phonenumbers
from django import template

from contactos import permisos

register = template.Library()

# El color de cada valor, siempre el mismo en todo el sistema. Los valores que no están van en gris.
COLOR_DE_TIPO = {"cliente": "azul", "proveedor": "violeta"}
COLOR_DE_ESTADO = {"activo": "verde", "bloqueado": "rojo", "inactivo": "gris"}
COLOR_DE_ACCION = {
    "crear": "verde",
    "editar": "azul",
    "eliminar": "rojo",
    "restaurar": "turquesa",
    "permisos": "violeta",
}


@register.inclusion_tag("components/badge.html")
def badge_tipo(contacto):
    return {"texto": contacto.get_tipo_display(), "color": COLOR_DE_TIPO[contacto.tipo]}


@register.inclusion_tag("components/badge.html")
def badge_estado(cuenta):
    return {"texto": cuenta.get_estado_display(), "color": COLOR_DE_ESTADO[cuenta.estado]}


@register.inclusion_tag("components/badge.html")
def badge_rol(cuenta):
    """Solo los administradores llevan etiqueta; un usuario normal, el texto."""
    return {"texto": cuenta.rol, "color": "marino" if cuenta.is_staff else ""}


@register.inclusion_tag("components/badge.html")
def badge_accion(accion, texto):
    return {"texto": texto, "color": COLOR_DE_ACCION.get(accion, "gris")}


@register.inclusion_tag("components/avatar.html")
def avatar(nombres, apellidos="", correo="", clase=""):
    """Iniciales de una persona. Sin nombre registrado, la primera letra de su correo."""
    iniciales = "".join(parte.strip()[:1] for parte in (nombres, apellidos)) or correo[:1]
    return {"iniciales": iniciales.upper(), "clase": clase}


@register.inclusion_tag("components/boton_accion.html", takes_context=True)
def accion(
    context,
    nombre,
    tipo,
    ruta,
    texto,
    icono,
    clase="btn-outline-secondary",
    solo_icono=False,
    destino="",
):
    """Un botón que solo se escribe si la persona puede hacer esa acción con ese tipo de contacto.

    `nombre` es una acción de contactos.permisos, o "administrar" para lo exclusivo del administrador.
    `destino` es "ventana" o "pagina". Sin él, abre donde ya está: en la ventana o en la página.
    """
    usuario = context["user"]
    if nombre == "administrar":
        permitida = permisos.es_admin(usuario)
    else:
        permitida = permisos.puede(usuario, permisos.Accion(nombre), tipo)
    return {
        "permitida": permitida,
        "ruta": ruta,
        "texto": texto,
        "icono": icono,
        "clase": clase,
        "solo_icono": solo_icono,
        "destino": destino,
    }


@register.filter
def telefono(numero):
    """Un número guardado (+51987654321) en formato internacional legible (+51 987 654 321)."""
    return phonenumbers.format_number(
        phonenumbers.parse(numero), phonenumbers.PhoneNumberFormat.INTERNATIONAL
    )
