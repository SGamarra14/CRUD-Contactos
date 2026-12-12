"""El menú lateral, que aparece en todas las páginas con sesión."""
from django.urls import reverse

from contactos.permisos import es_admin, tipos_visibles
from contactos.validadores import Tipo

ICONOS = {Tipo.CLIENTE: "users", Tipo.PROVEEDOR: "truck-delivery"}


def _seccion(request, clave, texto, icono, ruta, es_tablero=False):
    return {
        "clave": clave,
        "texto": texto,
        "icono": icono,
        "ruta": ruta,
        # Los tableros son también las pestañas de Contactos.
        "es_tablero": es_tablero,
        "activa": request.path.startswith(ruta),
    }


def secciones_de(request):
    """Las secciones que la persona puede usar. Lo no permitido no llega a la plantilla."""
    secciones = [
        _seccion(
            request,
            tipo,
            tipo.plural,
            ICONOS[tipo],
            reverse("contactos:tablero", args=[tipo]),
            es_tablero=True,
        )
        for tipo in tipos_visibles(request.user)
    ]
    if es_admin(request.user):
        secciones += [
            _seccion(request, "usuarios", "Usuarios", "user-cog", reverse("usuarios")),
            _seccion(request, "auditoria", "Auditoría", "history", reverse("auditoria_inicio")),
        ]
    return secciones


def menu(request):
    """Solo se calcula si la plantilla lo usa: las páginas sin menú no consultan permisos."""
    return {
        "secciones": lambda: secciones_de(request),
        "panel_tecnico": lambda: reverse("admin:index") if es_admin(request.user) else None,
    }
