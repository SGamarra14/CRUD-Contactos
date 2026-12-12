"""Reglas de negocio de las cuentas. Ninguna función conoce la petición web ni las plantillas."""
from django.contrib.auth import SESSION_KEY
from django.contrib.auth.password_validation import validate_password
from django.contrib.sessions.models import Session
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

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


def cerrar_sesiones(cuenta):
    """Borra las sesiones abiertas de una cuenta en todos sus dispositivos.

    Django ya rechaza la sesión de una cuenta que no está activa, pero si no se borrara, volvería a
    servir al reactivar la cuenta. La tabla no indica de quién es cada sesión: hay que leerlas.
    """
    vigentes = Session.objects.filter(expire_date__gt=timezone.now())
    propias = [
        sesion.pk
        for sesion in vigentes.iterator()
        if sesion.get_decoded().get(SESSION_KEY) == str(cuenta.pk)
    ]
    Session.objects.filter(pk__in=propias).delete()
