"""Ayudas compartidas por las pruebas."""
from django.contrib.auth.models import Permission

from cuentas.models import Usuario

CONTRASENA = "Clave-De-Prueba-91"


def crear_usuario(email="usuario@example.com", *, admin=False, permisos=(), **campos):
    """Guarda una cuenta directamente, sin pasar por los servicios."""
    usuario = Usuario(email=email, is_staff=admin, **campos)
    usuario.set_password(CONTRASENA)
    usuario.save()
    dar_permisos(usuario, permisos)
    return usuario


def crear_admin(email="admin@example.com", **campos):
    return crear_usuario(email, admin=True, **campos)


def dar_permisos(usuario, permisos):
    """Deja en la cuenta exactamente esos permisos, también si la combinación no es válida.

    Django recuerda los que ya consultó en `usuario`: si se usó antes, hay que volver a cargarlo.
    """
    usuario.user_permissions.set(Permission.objects.filter(codename__in=permisos))
