"""Componentes que necesitan algo de lógica. Su HTML está en templates/components/."""
from django import template

register = template.Library()


@register.inclusion_tag("components/avatar.html")
def avatar(nombres, apellidos="", correo="", clase=""):
    """Iniciales de una persona. Sin nombre registrado, la primera letra de su correo."""
    iniciales = "".join(parte.strip()[:1] for parte in (nombres, apellidos)) or correo[:1]
    return {"iniciales": iniciales.upper(), "clase": clase}
