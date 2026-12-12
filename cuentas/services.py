"""Reglas de negocio de las cuentas. Ninguna función conoce la petición web ni las plantillas."""
from enum import Enum, auto

from django.contrib.auth import SESSION_KEY
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.contrib.sessions.models import Session
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from cuentas.models import AuditoriaCuenta, Usuario

Accion = AuditoriaCuenta.Accion
Origen = AuditoriaCuenta.Origen

MAXIMO_INTENTOS_FALLIDOS = 5


class Acceso(Enum):
    """Resultado de un intento de inicio de sesión."""

    CORRECTO = auto()
    RECHAZADO = auto()
    BLOQUEADA = auto()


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


def _bloquear(cuenta, *, actor, ip, origen):
    cuenta.estado = Usuario.Estado.BLOQUEADO
    cuenta.bloqueado_at = timezone.now()
    cuenta.save(update_fields=["estado", "bloqueado_at", "intentos_fallidos"])
    cerrar_sesiones(cuenta)
    _registrar(cuenta, Accion.BLOQUEAR, actor=actor, ip=ip, origen=origen)


@transaction.atomic
def autenticar(*, correo, contrasena, ip):
    """Comprueba un intento de inicio de sesión. Devuelve (Acceso, cuenta o None).

    Devuelve el resultado en vez de lanzar una excepción, porque una excepción desharía la
    transacción y, con ella, el contador de intentos.
    """
    # La fila queda reservada: dos intentos simultáneos no pueden contar como uno.
    cuenta = Usuario.objects.select_for_update().filter(email=correo.strip().lower()).first()
    if cuenta is None:
        # Cuesta lo mismo que comprobar una contraseña: el tiempo no revela si el correo existe.
        make_password(contrasena)
        return Acceso.RECHAZADO, None

    es_correcta = cuenta.check_password(contrasena)

    if cuenta.estado == Usuario.Estado.ACTIVO:
        if es_correcta:
            cuenta.intentos_fallidos = 0
            cuenta.save(update_fields=["intentos_fallidos"])
            return Acceso.CORRECTO, cuenta
        cuenta.intentos_fallidos += 1
        if cuenta.intentos_fallidos >= MAXIMO_INTENTOS_FALLIDOS:
            # También se aplica al último administrador, que se recupera desde la consola.
            _bloquear(cuenta, actor=None, ip=ip, origen=Origen.SISTEMA)
        else:
            cuenta.save(update_fields=["intentos_fallidos"])
        return Acceso.RECHAZADO, None

    if cuenta.estado == Usuario.Estado.BLOQUEADO and es_correcta:
        return Acceso.BLOQUEADA, None
    return Acceso.RECHAZADO, None
