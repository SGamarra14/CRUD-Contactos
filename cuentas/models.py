from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils import timezone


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

    def save(self, *args, update_fields=None, **kwargs):
        # Django usa is_active para aceptar o rechazar sesiones; siempre se deriva del estado.
        self.is_active = self.estado == self.Estado.ACTIVO
        if update_fields is not None and "estado" in update_fields:
            update_fields = {*update_fields, "is_active"}
        super().save(*args, update_fields=update_fields, **kwargs)
