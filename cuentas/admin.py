"""Auditorías de cuentas y de permisos, en solo lectura. Las cuentas se gestionan en `/usuarios/`."""
from django.contrib import admin
from django.contrib.auth.models import Group

from contactos.permisos import describir
from cuentas.models import AuditoriaCuenta, AuditoriaPermisos
from cuentas.sitio_admin import SoloLectura

# Los grupos de Django no se usan: los permisos se asignan a cada cuenta.
admin.site.unregister(Group)


@admin.register(AuditoriaCuenta)
class AuditoriaCuentaAdmin(SoloLectura):
    list_display = ["created_at", "accion", "cuenta", "cambios", "actor", "origen", "ip"]
    fields = list_display
    list_filter = ["accion", "origen"]
    list_select_related = ["cuenta", "actor"]

    @admin.display(description="cambios")
    def cambios(self, registro):
        """Al editar, cada dato que cambió: "correo: anterior → nuevo"."""
        antes, despues = registro.datos_antes or {}, registro.datos_despues or {}
        return "; ".join(
            f"{campo}: {antes[campo]} → {despues[campo]}"
            for campo in antes
            if antes[campo] != despues[campo]
        )


@admin.register(AuditoriaPermisos)
class AuditoriaPermisosAdmin(SoloLectura):
    list_display = ["created_at", "cuenta", "antes", "despues", "actor", "ip"]
    fields = list_display
    list_select_related = ["cuenta", "actor"]

    @admin.display(description="permisos antes")
    def antes(self, registro):
        return describir(registro.permisos_antes)

    @admin.display(description="permisos después")
    def despues(self, registro):
        return describir(registro.permisos_despues)
