"""Reglas de negocio de las cuentas. Ninguna función conoce la petición web ni las plantillas."""
from enum import Enum, auto

from django.contrib.auth import SESSION_KEY
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import Permission
from django.contrib.auth.password_validation import validate_password
from django.contrib.sessions.models import Session
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from contactos.permisos import CODIGOS, tipos_sin_ver
from cuentas.models import AuditoriaCuenta, AuditoriaPermisos, Usuario

Accion = AuditoriaCuenta.Accion
Origen = AuditoriaCuenta.Origen
Estado = Usuario.Estado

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


def _registrar(cuenta, accion, *, actor, ip, origen, antes=None, despues=None):
    AuditoriaCuenta.objects.create(
        cuenta=cuenta,
        accion=accion,
        actor=actor,
        ip=ip,
        origen=origen,
        datos_antes=antes,
        datos_despues=despues,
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
    cuenta.estado = Estado.BLOQUEADO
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

    if cuenta.estado == Estado.ACTIVO:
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

    if cuenta.estado == Estado.BLOQUEADO and es_correcta:
        return Acceso.BLOQUEADA, None
    return Acceso.RECHAZADO, None


# --- Operaciones de administración -----------------------------------------------------------
# Las que no se pueden hacer lanzan ValidationError con el motivo y no cambian nada.


def _reservar(cuenta_id):
    """Reserva la cuenta y las de los administradores activos hasta el final de la transacción.

    Devuelve la cuenta e indica si es la del último administrador activo. Reservarlas juntas, y
    siempre en el mismo orden, hace que dos administradores que se desactivan a la vez pasen de uno
    en uno: el segundo ya encuentra que es el último.
    """
    reservadas = (
        Usuario.objects.select_for_update()
        .filter(Q(pk=cuenta_id) | Q(is_staff=True, estado=Estado.ACTIVO))
        .order_by("pk")
    )
    administradores, cuenta = [], None
    for reservada in reservadas:
        if reservada.pk == cuenta_id:
            cuenta = reservada
        if reservada.is_staff and reservada.estado == Estado.ACTIVO:
            administradores.append(reservada)
    return cuenta, administradores == [cuenta]


def _exigir_estado(cuenta, *estados):
    if cuenta.estado not in estados:
        raise ValidationError(f"La cuenta está en estado {cuenta.estado}.")


def _exigir_otro_administrador(es_el_ultimo):
    if es_el_ultimo:
        raise ValidationError(
            "Es el último administrador activo. Antes, da ese rol a otra cuenta activa."
        )


def _activar(cuenta):
    cuenta.estado = Estado.ACTIVO
    cuenta.bloqueado_at = None
    cuenta.intentos_fallidos = 0
    cuenta.save(update_fields=["estado", "bloqueado_at", "intentos_fallidos"])


def _datos_editables(cuenta):
    return {
        "correo": cuenta.email,
        "nombres": cuenta.first_name,
        "apellidos": cuenta.last_name,
    }


@transaction.atomic
def editar_cuenta(cuenta_id, *, correo, nombres, apellidos, actor, ip):
    """Corrige el correo y el nombre, y cierra las sesiones. Sin cambios, no hace nada."""
    _exigir_permiso(actor, Origen.WEB)
    cuenta, _ = _reservar(cuenta_id)
    antes = _datos_editables(cuenta)
    cuenta.email = correo.strip().lower()
    cuenta.first_name = nombres.strip()
    cuenta.last_name = apellidos.strip()
    despues = _datos_editables(cuenta)
    if despues == antes:
        return
    cuenta.full_clean()
    cuenta.save(update_fields=["email", "first_name", "last_name"])
    cerrar_sesiones(cuenta)
    _registrar(
        cuenta,
        Accion.EDITAR,
        actor=actor,
        ip=ip,
        origen=Origen.WEB,
        antes=antes,
        despues=despues,
    )


@transaction.atomic
def bloquear(cuenta_id, *, actor, ip):
    _exigir_permiso(actor, Origen.WEB)
    cuenta, es_el_ultimo = _reservar(cuenta_id)
    _exigir_estado(cuenta, Estado.ACTIVO)
    _exigir_otro_administrador(es_el_ultimo)
    _bloquear(cuenta, actor=actor, ip=ip, origen=Origen.WEB)


@transaction.atomic
def desbloquear(cuenta_id, *, actor=None, ip=None, origen=Origen.WEB):
    _exigir_permiso(actor, origen)
    cuenta, _ = _reservar(cuenta_id)
    _exigir_estado(cuenta, Estado.BLOQUEADO)
    _activar(cuenta)
    _registrar(cuenta, Accion.DESBLOQUEAR, actor=actor, ip=ip, origen=origen)


@transaction.atomic
def desactivar(cuenta_id, *, actor, ip):
    _exigir_permiso(actor, Origen.WEB)
    cuenta, es_el_ultimo = _reservar(cuenta_id)
    _exigir_estado(cuenta, Estado.ACTIVO, Estado.BLOQUEADO)
    _exigir_otro_administrador(es_el_ultimo)
    cuenta.estado = Estado.INACTIVO
    cuenta.bloqueado_at = None
    cuenta.save(update_fields=["estado", "bloqueado_at"])
    cerrar_sesiones(cuenta)
    _registrar(cuenta, Accion.DESACTIVAR, actor=actor, ip=ip, origen=Origen.WEB)


@transaction.atomic
def reactivar(cuenta_id, *, actor, ip):
    _exigir_permiso(actor, Origen.WEB)
    cuenta, _ = _reservar(cuenta_id)
    _exigir_estado(cuenta, Estado.INACTIVO)
    _activar(cuenta)
    _registrar(cuenta, Accion.REACTIVAR, actor=actor, ip=ip, origen=Origen.WEB)


@transaction.atomic
def cambiar_rol(cuenta_id, *, es_admin, actor, ip):
    """No cierra las sesiones: el rol se comprueba en cada petición, así que rige de inmediato.

    Un administrador no necesita permisos asignados. Se retiran al darle el rol para que no los
    recupere, sin que nadie lo decida, si algún día deja de tenerlo.
    """
    _exigir_permiso(actor, Origen.WEB)
    cuenta, es_el_ultimo = _reservar(cuenta_id)
    if cuenta.is_staff == es_admin:
        return
    if not es_admin:
        _exigir_otro_administrador(es_el_ultimo)
    cuenta.is_staff = es_admin
    cuenta.save(update_fields=["is_staff"])
    accion = Accion.DAR_ADMIN if es_admin else Accion.QUITAR_ADMIN
    _registrar(cuenta, accion, actor=actor, ip=ip, origen=Origen.WEB)
    if es_admin:
        _guardar_permisos(cuenta, [], actor=actor, ip=ip)


def _guardar_permisos(cuenta, codigos, *, actor, ip):
    """Deja en la cuenta, ya reservada, exactamente esos permisos. Sin cambios, no hace nada."""
    # Se leen de la tabla: Django recuerda en `cuenta` los que ya consultó, quizá antes de reservarla.
    asignados = set(cuenta.user_permissions.values_list("codename", flat=True))
    antes = [codigo for codigo in CODIGOS if codigo in asignados]
    despues = [codigo for codigo in CODIGOS if codigo in codigos]
    if despues == antes:
        return
    cuenta.user_permissions.set(
        Permission.objects.filter(content_type__app_label="contactos", codename__in=despues)
    )
    AuditoriaPermisos.objects.create(
        cuenta=cuenta, actor=actor, ip=ip, permisos_antes=antes, permisos_despues=despues
    )


@transaction.atomic
def asignar_permisos(cuenta_id, codigos, *, actor, ip):
    """Reemplaza todos los permisos de un usuario por los indicados, como "ver_cliente".

    No cierra las sesiones: los permisos se consultan en cada petición.
    """
    _exigir_permiso(actor, Origen.WEB)
    cuenta, _ = _reservar(cuenta_id)
    if cuenta.is_staff:
        raise ValidationError("Un administrador ya tiene todos los permisos.")
    if not set(codigos) <= set(CODIGOS):
        raise ValidationError("Hay un permiso desconocido.")
    if sin_ver := tipos_sin_ver(codigos):
        raise ValidationError(
            [
                f"Para agregar, editar o eliminar {tipo.plural.lower()} hay que marcar también ver."
                for tipo in sin_ver
            ]
        )
    _guardar_permisos(cuenta, codigos, actor=actor, ip=ip)


@transaction.atomic
def cambiar_contrasena(cuenta_id, *, contrasena, actor, ip):
    """Asigna una contraseña nueva. No cambia el estado: desbloquear es una decisión aparte."""
    _exigir_permiso(actor, Origen.WEB)
    cuenta, _ = _reservar(cuenta_id)
    validate_password(contrasena, cuenta)
    cuenta.set_password(contrasena)
    cuenta.password_cambiado_at = timezone.now()
    cuenta.password_cambiado_por = actor
    cuenta.save(update_fields=["password", "password_cambiado_at", "password_cambiado_por"])
    cerrar_sesiones(cuenta)
    _registrar(cuenta, Accion.CAMBIAR_CONTRASENA, actor=actor, ip=ip, origen=Origen.WEB)
