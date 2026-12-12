from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower
from django.utils import timezone

from contactos.permisos import CODIGOS, describir


class UsuarioManager(BaseUserManager):
    """Consultas de cuentas. Para crear una, usar `services.crear_cuenta`, que valida y audita."""

    def get_by_natural_key(self, email):
        # Django busca así la cuenta al iniciar sesión; los correos se guardan en minúsculas.
        return self.get(email=email.lower())


class Usuario(AbstractUser):
    """Cuenta de acceso. Se identifica con el correo; `is_staff` indica si es administrador."""

    class Estado(models.TextChoices):
        ACTIVO = "activo", "Activo"
        BLOQUEADO = "bloqueado", "Bloqueado"
        INACTIVO = "inactivo", "Inactivo"

    username = None
    email = models.EmailField(
        "correo",
        unique=True,
        error_messages={"unique": "Ya existe una cuenta con este correo."},
    )
    estado = models.CharField(max_length=10, choices=Estado, default=Estado.ACTIVO)
    intentos_fallidos = models.PositiveSmallIntegerField(default=0)
    bloqueado_at = models.DateTimeField("bloqueado el", null=True, blank=True)
    password_cambiado_at = models.DateTimeField(
        "contraseña cambiada el", default=timezone.now
    )
    password_cambiado_por = models.ForeignKey(
        "self",
        verbose_name="contraseña cambiada por",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
    )

    objects = UsuarioManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "cuenta"
        verbose_name_plural = "cuentas"
        ordering = ["email"]
        constraints = [
            models.CheckConstraint(
                name="usuario_email_en_minusculas",
                condition=Q(email=Lower("email")),
            ),
            models.CheckConstraint(
                name="usuario_estado_valido",
                condition=Q(estado__in=["activo", "bloqueado", "inactivo"]),
            ),
            models.CheckConstraint(
                name="usuario_is_active_segun_estado",
                condition=Q(estado="activo", is_active=True)
                | (~Q(estado="activo") & Q(is_active=False)),
            ),
            models.CheckConstraint(
                name="usuario_bloqueado_at_segun_estado",
                condition=Q(estado="bloqueado", bloqueado_at__isnull=False)
                | (~Q(estado="bloqueado") & Q(bloqueado_at__isnull=True)),
            ),
        ]

    @property
    def rol(self):
        return "Administrador" if self.is_staff else "Usuario"

    @property
    def permisos_en_palabras(self):
        if self.is_staff:
            return "Todos"
        # Sin otra consulta si el listado ya los trajo.
        return describir([permiso.codename for permiso in self.user_permissions.all()])

    def save(self, *args, update_fields=None, **kwargs):
        # Django usa is_active para aceptar o rechazar sesiones; siempre se deriva del estado.
        self.is_active = self.estado == self.Estado.ACTIVO
        if update_fields is not None and "estado" in update_fields:
            update_fields = {*update_fields, "is_active"}
        super().save(*args, update_fields=update_fields, **kwargs)


class AuditoriaCuenta(models.Model):
    """Registro de cambios de cuentas. Un trigger de la base de datos impide modificarlo o borrarlo."""

    class Accion(models.TextChoices):
        CREAR = "crear", "Crear"
        EDITAR = "editar", "Editar"
        BLOQUEAR = "bloquear", "Bloquear"
        DESBLOQUEAR = "desbloquear", "Desbloquear"
        DESACTIVAR = "desactivar", "Desactivar"
        REACTIVAR = "reactivar", "Reactivar"
        DAR_ADMIN = "dar_admin", "Dar rol de administrador"
        QUITAR_ADMIN = "quitar_admin", "Quitar rol de administrador"
        CAMBIAR_CONTRASENA = "cambiar_contrasena", "Cambiar contraseña"

    class Origen(models.TextChoices):
        WEB = "web", "Web"
        CONSOLA = "consola", "Consola del servidor"
        SISTEMA = "sistema", "Automático"

    cuenta = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="auditoria")
    actor = models.ForeignKey(
        Usuario,
        verbose_name="hecho por",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
    )
    origen = models.CharField(max_length=10, choices=Origen)
    accion = models.CharField("acción", max_length=20, choices=Accion)
    # Solo al editar: el correo anterior no queda en ningún otro lugar.
    datos_antes = models.JSONField(null=True, blank=True)
    datos_despues = models.JSONField("datos después", null=True, blank=True)
    ip = models.GenericIPAddressField("IP", null=True, blank=True)
    created_at = models.DateTimeField("fecha", auto_now_add=True)

    class Meta:
        verbose_name = "cambio de cuenta"
        verbose_name_plural = "auditoría de cuentas"
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                name="auditoriacuenta_origen_valido",
                condition=Q(origen__in=["web", "consola", "sistema"]),
            ),
            models.CheckConstraint(
                name="auditoriacuenta_accion_valida",
                condition=Q(
                    accion__in=[
                        "crear",
                        "editar",
                        "bloquear",
                        "desbloquear",
                        "desactivar",
                        "reactivar",
                        "dar_admin",
                        "quitar_admin",
                        "cambiar_contrasena",
                    ]
                ),
            ),
            models.CheckConstraint(
                name="auditoriacuenta_datos_solo_al_editar",
                condition=Q(
                    accion="editar", datos_antes__isnull=False, datos_despues__isnull=False
                )
                | (
                    ~Q(accion="editar")
                    & Q(datos_antes__isnull=True, datos_despues__isnull=True)
                ),
            ),
            models.CheckConstraint(
                name="auditoriacuenta_web_tiene_actor",
                condition=~Q(origen="web") | Q(actor__isnull=False),
            ),
            models.CheckConstraint(
                name="auditoriacuenta_ip_salvo_consola",
                condition=Q(origen="consola") | Q(ip__isnull=False),
            ),
        ]

    def __str__(self):
        return f"{self.get_accion_display()} (cuenta {self.cuenta_id})"


class AuditoriaPermisos(models.Model):
    """Todos los permisos de una cuenta antes y después de cada cambio.

    Un trigger de la base de datos impide modificar o borrar los registros.
    """

    cuenta = models.ForeignKey(
        Usuario, on_delete=models.PROTECT, related_name="auditoria_permisos"
    )
    actor = models.ForeignKey(
        Usuario, verbose_name="hecho por", on_delete=models.PROTECT, related_name="+"
    )
    # Los nombres, y no referencias: el registro debe leerse igual aunque cambie la otra tabla.
    permisos_antes = ArrayField(models.CharField(max_length=20), blank=True)
    permisos_despues = ArrayField(
        models.CharField(max_length=20), verbose_name="permisos después", blank=True
    )
    ip = models.GenericIPAddressField("IP")
    created_at = models.DateTimeField("fecha", auto_now_add=True)

    class Meta:
        verbose_name = "cambio de permisos"
        verbose_name_plural = "auditoría de permisos"
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                name="auditoriapermisos_permisos_validos",
                condition=Q(
                    permisos_antes__contained_by=CODIGOS, permisos_despues__contained_by=CODIGOS
                ),
            ),
            models.CheckConstraint(
                name="auditoriapermisos_hay_cambio",
                condition=~Q(permisos_antes=F("permisos_despues")),
            ),
        ]

    def __str__(self):
        return f"Cambio de permisos (cuenta {self.cuenta_id})"
