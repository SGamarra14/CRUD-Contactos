from uuid import uuid4

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower

from contactos.validadores import (
    BYTES_MAXIMOS_FOTO,
    LARGO_NOMBRE,
    LARGO_RAZON_SOCIAL,
    Tipo,
    TipoDocumento,
    TipoTelefono,
)


def ruta_de_foto(contacto, nombre_original):
    """El nombre lo genera el servidor; el original se ignora."""
    extension = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
    return f"contactos/{uuid4()}.{extension[contacto.foto_mime]}"


class ContactosVigentes(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)


class Contacto(models.Model):
    """Cliente, proveedor o ambos. Nunca se borra: `deleted_at` indica que fue eliminado.

    Para crear, editar, eliminar o restaurar, usar `contactos.services`, que valida y audita.
    """

    nombres = models.CharField(max_length=LARGO_NOMBRE)
    apellidos = models.CharField(max_length=LARGO_NOMBRE)
    tipo = models.CharField(max_length=10, choices=Tipo)
    tipo_documento = models.CharField("tipo de documento", max_length=9, choices=TipoDocumento)
    numero_documento = models.CharField("número de documento", max_length=12)
    razon_social = models.CharField(
        "razón social", max_length=LARGO_RAZON_SOCIAL, blank=True, default=""
    )
    foto = models.ImageField(upload_to=ruta_de_foto)
    foto_mime = models.CharField(max_length=10)
    foto_bytes = models.PositiveIntegerField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    # El primero es el que Django usa por defecto: olvidar el filtro no muestra eliminados.
    objects = ContactosVigentes()
    todos = models.Manager()

    class Meta:
        ordering = ["apellidos", "nombres", "id"]
        indexes = [
            models.Index(
                fields=["tipo_documento", "numero_documento"], name="contacto_documento"
            ),
            models.Index(fields=["apellidos", "nombres", "id"], name="contacto_orden"),
        ]
        constraints = [
            models.CheckConstraint(
                name="contacto_textos_obligatorios",
                condition=~Q(nombres="") & ~Q(apellidos="") & ~Q(foto=""),
            ),
            models.CheckConstraint(
                name="contacto_tipo_valido",
                condition=Q(tipo__in=["cliente", "proveedor", "ambos"]),
            ),
            models.CheckConstraint(
                name="contacto_documento_valido",
                condition=Q(tipo_documento="dni", numero_documento__regex=r"^[0-9]{8}$")
                | Q(tipo_documento="ce", numero_documento__regex=r"^[0-9]{9}$")
                | Q(tipo_documento="pasaporte", numero_documento__regex=r"^[A-Z0-9]{5,12}$")
                | Q(
                    tipo_documento="ruc",
                    numero_documento__regex=r"^(10|15|16|17|20)[0-9]{9}$",
                ),
            ),
            models.CheckConstraint(
                name="contacto_ruc_solo_proveedor",
                condition=~Q(tipo_documento="ruc") | Q(tipo="proveedor"),
            ),
            # Un contacto vigente de tipo "ambos" cuenta en las dos: no puede compartir su documento.
            models.UniqueConstraint(
                name="contacto_documento_unico_cliente",
                fields=["tipo_documento", "numero_documento"],
                condition=Q(deleted_at__isnull=True, tipo__in=["cliente", "ambos"]),
            ),
            models.UniqueConstraint(
                name="contacto_documento_unico_proveedor",
                fields=["tipo_documento", "numero_documento"],
                condition=Q(deleted_at__isnull=True, tipo__in=["proveedor", "ambos"]),
            ),
            models.CheckConstraint(
                name="contacto_razon_social_solo_con_ruc",
                condition=(Q(tipo_documento="ruc") & ~Q(razon_social=""))
                | (~Q(tipo_documento="ruc") & Q(razon_social="")),
            ),
            models.CheckConstraint(
                name="contacto_foto_valida",
                condition=Q(
                    foto_mime__in=["image/jpeg", "image/png", "image/webp"],
                    foto_bytes__gte=1,
                    foto_bytes__lte=BYTES_MAXIMOS_FOTO,
                ),
            ),
        ]

    def __str__(self):
        return f"{self.nombres} {self.apellidos}"


class Telefono(models.Model):
    contacto = models.ForeignKey(Contacto, on_delete=models.CASCADE, related_name="telefonos")
    numero = models.CharField("número", max_length=16)
    pais = models.CharField("país", max_length=2)
    tipo = models.CharField(max_length=5, choices=TipoTelefono)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                name="telefono_unico_por_contacto", fields=["contacto", "numero"]
            ),
            models.CheckConstraint(
                name="telefono_en_formato_e164",
                condition=Q(numero__regex=r"^\+[1-9][0-9]{6,14}$"),
            ),
            models.CheckConstraint(
                name="telefono_pais_valido", condition=Q(pais__regex=r"^[A-Z]{2}$")
            ),
            models.CheckConstraint(
                name="telefono_tipo_valido", condition=Q(tipo__in=["movil", "fijo"])
            ),
        ]


class Correo(models.Model):
    contacto = models.ForeignKey(Contacto, on_delete=models.CASCADE, related_name="correos")
    email = models.EmailField("correo")

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                "contacto", Lower("email"), name="correo_unico_por_contacto"
            ),
            models.CheckConstraint(
                name="correo_en_minusculas", condition=Q(email=Lower("email"))
            ),
        ]


class AuditoriaContacto(models.Model):
    """Estado completo del contacto antes y después de cada cambio.

    Un trigger de la base de datos impide modificar o borrar los registros.
    """

    class Accion(models.TextChoices):
        CREAR = "crear", "Crear"
        EDITAR = "editar", "Editar"
        ELIMINAR = "eliminar", "Eliminar"
        RESTAURAR = "restaurar", "Restaurar"
        BORRAR_FOTO = "borrar_foto", "Borrar foto anterior"

    contacto = models.ForeignKey(Contacto, on_delete=models.PROTECT, related_name="auditoria")
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    accion = models.CharField("acción", max_length=20, choices=Accion)
    datos_antes = models.JSONField(null=True, blank=True)
    datos_despues = models.JSONField("datos después")
    # Archivo borrado. Solo con la acción "borrar_foto", que no cambia los datos del contacto.
    foto_borrada = models.CharField(max_length=100, blank=True, default="")
    ip = models.GenericIPAddressField("IP")
    created_at = models.DateTimeField("fecha", auto_now_add=True)

    class Meta:
        verbose_name = "cambio de contacto"
        verbose_name_plural = "auditoría de contactos"
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["contacto", "created_at"], name="auditoriacontacto_historial"),
        ]
        constraints = [
            models.CheckConstraint(
                name="auditoriacontacto_accion_valida",
                condition=Q(
                    accion__in=["crear", "editar", "eliminar", "restaurar", "borrar_foto"]
                ),
            ),
            models.CheckConstraint(
                name="auditoriacontacto_foto_solo_al_borrarla",
                condition=(Q(accion="borrar_foto") & ~Q(foto_borrada=""))
                | (~Q(accion="borrar_foto") & Q(foto_borrada="")),
            ),
            models.CheckConstraint(
                name="auditoriacontacto_antes_salvo_al_crear",
                condition=Q(accion="crear", datos_antes__isnull=True)
                | (~Q(accion="crear") & Q(datos_antes__isnull=False)),
            ),
        ]

    def __str__(self):
        return f"{self.get_accion_display()} (contacto {self.contacto_id})"
