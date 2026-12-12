"""Lectura de las tres auditorías con una forma común, para que una sola pantalla sirva para todas.

Cada función recibe a la persona y no entrega nada a quien no es administrador, aunque la vista
olvidara comprobarlo.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import NamedTuple

from django.db.models import Model, TextChoices

from contactos.historial import entrada_de, fila
from contactos.models import AuditoriaContacto
from contactos.permisos import Accion, codigo, es_admin
from contactos.validadores import Tipo
from cuentas.models import AuditoriaCuenta, AuditoriaPermisos, Usuario


class Pestana(TextChoices):
    CONTACTOS = "contactos", "Contactos"
    PERMISOS = "permisos", "Permisos"
    CUENTAS = "cuentas", "Cuentas"


class Fuente(NamedTuple):
    """De qué tabla sale una pestaña, y cómo se llaman ahí quien hizo el cambio y lo afectado."""

    modelo: type[Model]
    autor: str
    afectado: str


FUENTES = {
    Pestana.CONTACTOS: Fuente(AuditoriaContacto, "usuario", "contacto"),
    Pestana.PERMISOS: Fuente(AuditoriaPermisos, "actor", "cuenta"),
    Pestana.CUENTAS: Fuente(AuditoriaCuenta, "actor", "cuenta"),
}

# Los cambios de cuentas que no guardan un antes y un después.
CONSECUENCIAS = {
    AuditoriaCuenta.Accion.CREAR: "Se creó la cuenta, en estado activo.",
    AuditoriaCuenta.Accion.BLOQUEAR: "La cuenta pasó a estar bloqueada y se cerraron sus sesiones.",
    AuditoriaCuenta.Accion.DESBLOQUEAR: "La cuenta volvió a estar activa.",
    AuditoriaCuenta.Accion.DESACTIVAR: "La cuenta pasó a estar inactiva y se cerraron sus sesiones.",
    AuditoriaCuenta.Accion.REACTIVAR: "La cuenta volvió a estar activa.",
    AuditoriaCuenta.Accion.DAR_ADMIN: "Pasó de usuario a administrador.",
    AuditoriaCuenta.Accion.QUITAR_ADMIN: "Pasó de administrador a usuario.",
    AuditoriaCuenta.Accion.CAMBIAR_CONTRASENA: (
        "Se cambió la contraseña y se cerraron sus sesiones. La contraseña no se guarda en la auditoría."
    ),
}


@dataclass
class Registro:
    """Un cambio de cualquiera de las tres auditorías."""

    id: int
    fecha: datetime
    autor: str
    autor_detalle: str
    accion: str
    accion_texto: str
    afectado: str
    afectado_detalle: str
    ip: str


def registros(usuario, pestana, *, desde=None, hasta=None, autor=None, accion=""):
    """Los cambios de una pestaña, del más reciente al más antiguo. `resumir` les da forma."""
    fuente = FUENTES[pestana]
    cambios = fuente.modelo.objects.select_related(fuente.autor, fuente.afectado)
    if not es_admin(usuario):
        return cambios.none()
    # Django compara las fechas en la zona horaria del proyecto: días completos en Lima.
    if desde:
        cambios = cambios.filter(created_at__date__gte=desde)
    if hasta:
        cambios = cambios.filter(created_at__date__lte=hasta)
    if autor:
        cambios = cambios.filter(**{fuente.autor: autor})
    if accion:
        cambios = cambios.filter(accion=accion)
    return cambios


def autores(pestana):
    """Quienes hicieron algún cambio de esa pestaña: las demás personas no darían resultados."""
    fuente = FUENTES[pestana]
    return Usuario.objects.filter(pk__in=fuente.modelo.objects.values(fuente.autor))


def acciones(pestana):
    """Las de esa pestaña. En Permisos no hay: todos los cambios son del mismo tipo."""
    modelo = FUENTES[pestana].modelo
    return modelo.Accion.choices if hasattr(modelo, "Accion") else []


def _nombre_y_correo(cuenta):
    return cuenta.get_full_name() or cuenta.email, cuenta.email


def resumir(pestana, cambio):
    fuente = FUENTES[pestana]
    autor, afectado = getattr(cambio, fuente.autor), getattr(cambio, fuente.afectado)
    if pestana == Pestana.PERMISOS:
        accion = ("permisos", "Permisos")
    else:
        accion = (cambio.accion, cambio.get_accion_display())
    return Registro(
        cambio.pk,
        cambio.created_at,
        # Sin autor, lo hizo alguien desde la consola o el sistema por su cuenta.
        *(_nombre_y_correo(autor) if autor else (cambio.get_origen_display(), "")),
        *accion,
        *(
            (str(afectado), afectado.get_tipo_display())
            if pestana == Pestana.CONTACTOS
            else _nombre_y_correo(afectado)
        ),
        cambio.ip or "—",
    )


def _filas_de_permisos(cambio):
    def acciones_de(tipo, codigos):
        return [a.label for a in Accion if codigo(a, tipo) in codigos] or ["Ninguno"]

    return [
        fila(
            tipo.plural,
            acciones_de(tipo, cambio.permisos_antes),
            acciones_de(tipo, cambio.permisos_despues),
        )
        for tipo in Tipo
    ]


def detalle(usuario, pestana, cambio_id):
    """Un cambio con su antes y después, o None si no existe o la persona no puede verlo."""
    cambio = registros(usuario, pestana).filter(pk=cambio_id).first()
    if cambio is None:
        return None
    contexto = {"registro": resumir(pestana, cambio)}
    if pestana == Pestana.CONTACTOS:
        return {**contexto, "entrada": entrada_de(cambio), "contacto": cambio.contacto}
    if pestana == Pestana.PERMISOS:
        return {**contexto, "entrada": {"filas": _filas_de_permisos(cambio)}}
    if cambio.accion != AuditoriaCuenta.Accion.EDITAR:
        return {**contexto, "consecuencia": CONSECUENCIAS[cambio.accion]}
    antes, despues = cambio.datos_antes, cambio.datos_despues
    filas = [fila(dato.capitalize(), antes[dato], despues[dato]) for dato in antes]
    return {**contexto, "entrada": {"filas": filas}}
