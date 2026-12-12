"""Auditoría de contactos en solo lectura. Los contactos se gestionan en sus propias pantallas."""
from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from contactos.models import AuditoriaContacto
from cuentas.sitio_admin import SoloLectura


@admin.register(AuditoriaContacto)
class AuditoriaContactoAdmin(SoloLectura):
    list_display = ["created_at", "accion", "contacto", "usuario", "ip", "historial"]
    fields = list_display
    list_filter = ["accion"]
    list_select_related = ["contacto", "usuario"]

    @admin.display(description="antes y después")
    def historial(self, registro):
        ruta = reverse("contactos:historial", args=[registro.contacto_id])
        return format_html('<a href="{}">Ver historial del contacto</a>', ruta)
