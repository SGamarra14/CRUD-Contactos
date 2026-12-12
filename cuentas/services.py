"""Reglas de negocio de las cuentas. Ninguna función conoce la petición web ni las plantillas."""
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied
from django.db import transaction

from cuentas.models import AuditoriaCuenta, Usuario

Accion = AuditoriaCuenta.Accion
Origen = AuditoriaCuenta.Origen


def _exigir_permiso(actor, origen):
    """Desde la web solo actúan administradores; quien usa la consola ya controla el servidor."""
    if origen == Origen.CONSOLA:
        return
    if actor is None or not (actor.is_active and actor.is_staff):
        raise PermissionDenied


def _registrar(cuenta, accion, *, actor, ip, origen):
    AuditoriaCuenta.objects.create(
        cuenta=cuenta, accion=accion, actor=actor, ip=ip, origen=origen
    )


@transaction.atomic
def crear_cuenta(
    *, correo, contrasena, nombres, apellidos, es_admin, actor=None, ip=None, origen=Origen.WEB
):
    """Crea una cuenta activa. Lanza ValidationError si el correo o la contraseña no son válidos."""
    _exigir_permiso(actor, origen)
    cuenta = Usuario(
        email=correo.strip().lower(),
        first_name=nombres.strip(),
        last_name=apellidos.strip(),
        is_staff=es_admin,
        password_cambiado_por=actor,
    )
    validate_password(contrasena, cuenta)
    cuenta.set_password(contrasena)
    cuenta.full_clean()
    cuenta.save()
    _registrar(cuenta, Accion.CREAR, actor=actor, ip=ip, origen=origen)
    return cuenta
