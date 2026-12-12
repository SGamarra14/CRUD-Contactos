"""Datos que el menú necesita en todas las páginas."""
from contactos.permisos import tipos_visibles


def tableros(request):
    """Los tableros que la persona puede ver. Solo se consultan si la plantilla los usa."""
    return {"tableros": lambda: tipos_visibles(request.user)}
