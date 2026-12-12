"""Ayudas compartidas por las pruebas."""
from cuentas.models import Usuario

CONTRASENA = "Clave-De-Prueba-91"


def crear_usuario(email="usuario@example.com", *, admin=False, **campos):
    """Guarda una cuenta directamente, sin pasar por los servicios."""
    usuario = Usuario(email=email, is_staff=admin, **campos)
    usuario.set_password(CONTRASENA)
    usuario.save()
    return usuario


def crear_admin(email="admin@example.com", **campos):
    return crear_usuario(email, admin=True, **campos)
