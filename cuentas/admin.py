"""Administración de cuentas. Todo cambio pasa por `cuentas.services`, que valida y audita."""
from urllib.parse import urlencode

from django.contrib import admin, messages
from django.contrib.admin.utils import unquote
from django.contrib.auth import logout
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.html import format_html
from django.views.decorators.debug import sensitive_post_parameters

from config.ip import obtener_ip
from contactos.permisos import describir
from cuentas import services
from cuentas.forms import FormularioAlta, FormularioContrasena, FormularioCuenta
from cuentas.models import AuditoriaCuenta, AuditoriaPermisos, Usuario
from cuentas.sitio_admin import SoloLectura

# Los grupos de Django no se usan: los permisos se asignan a cada cuenta.
admin.site.unregister(Group)


class FiltroRol(admin.SimpleListFilter):
    title = "rol"
    parameter_name = "rol"

    def lookups(self, request, model_admin):
        return [("admin", "Administrador"), ("usuario", "Usuario")]

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset
        return queryset.filter(is_staff=self.value() == "admin")


@admin.register(Usuario)
class CuentaAdmin(UserAdmin):
    list_display = ["email", "nombre", "rol", "estado", "intentos_fallidos", "last_login"]
    list_filter = ["estado", FiltroRol]
    # Sin buscador: el de Django pone el texto buscado en la dirección.
    search_fields = []
    ordering = ["email"]
    filter_horizontal = []
    actions = ["bloquear", "desbloquear", "desactivar", "reactivar"]

    add_form = FormularioAlta
    add_form_template = None
    add_fieldsets = [
        (
            None,
            {"fields": ["email", "first_name", "last_name", "is_staff", "password1", "password2"]},
        )
    ]

    change_password_form = FormularioContrasena
    change_user_password_template = "cuentas/cambiar_contrasena.html"

    form = FormularioCuenta
    fieldsets = [
        (None, {"fields": ["email", "first_name", "last_name", "is_staff"]}),
        ("Estado", {"fields": ["estado", "intentos_fallidos", "bloqueado_at", "last_login"]}),
        ("Permisos", {"fields": ["permisos"]}),
        ("Contraseña", {"fields": ["contrasena", "password_cambiado_at", "password_cambiado_por"]}),
    ]

    # --- Permisos: el sitio solo deja entrar a administradores y todos pueden lo mismo ---

    def has_module_permission(self, request):
        return True

    def has_view_permission(self, request, obj=None):
        return True

    def has_add_permission(self, request):
        return True

    def has_change_permission(self, request, obj=None):
        return True

    def has_delete_permission(self, request, obj=None):
        # Una cuenta se desactiva, no se borra: la auditoría la menciona.
        return False

    # --- Columnas y campos ---

    @admin.display(description="nombre", ordering="first_name")
    def nombre(self, cuenta):
        return cuenta.get_full_name()

    @admin.display(description="rol", ordering="is_staff")
    def rol(self, cuenta):
        return "Administrador" if cuenta.is_staff else "Usuario"

    @admin.display(description="contraseña")
    def contrasena(self, cuenta):
        return format_html('<a href="../password/">Cambiar contraseña</a>')

    @admin.display(description="permisos")
    def permisos(self, cuenta):
        ruta = reverse("usuario_permisos", args=[cuenta.pk])
        return format_html('<a href="{}">Asignar permisos</a>', ruta)

    def get_readonly_fields(self, request, obj=None):
        if obj is None:
            return []
        campos = [campo for _, grupo in self.fieldsets for campo in grupo["fields"]]
        return [campo for campo in campos if campo not in self.form.Meta.fields]

    # --- Guardado ---

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        # Un solo botón de guardar.
        botones = {"show_save_and_continue": False, "show_save_and_add_another": False}
        try:
            return super().changeform_view(request, object_id, form_url, botones)
        except ValidationError as error:
            # Lo rechazó el servicio y la transacción ya se deshizo.
            messages.error(request, " ".join(error.messages))
            return redirect(request.path)

    def save_model(self, request, cuenta, form, change):
        contexto = {"actor": request.user, "ip": obtener_ip(request)}
        datos = form.cleaned_data
        persona = {
            "correo": datos["email"],
            "nombres": datos["first_name"],
            "apellidos": datos["last_name"],
        }
        if change:
            # El admin abre una transacción: si se rechaza el rol, tampoco cambian los datos.
            services.editar_cuenta(cuenta.pk, **persona, **contexto)
            services.cambiar_rol(cuenta.pk, es_admin=datos["is_staff"], **contexto)
        else:
            creada = services.crear_cuenta(
                **persona,
                contrasena=datos["password1"],
                es_admin=datos["is_staff"],
                **contexto,
            )
            # El admin usa este objeto para mostrar la cuenta recién creada.
            cuenta.pk = creada.pk

    def response_add(self, request, cuenta, post_url_continue=None):
        messages.success(request, f"Se creó la cuenta {cuenta}.")
        return redirect("admin:cuentas_usuario_changelist")

    def response_change(self, request, cuenta):
        messages.success(request, f"Se guardó la cuenta {cuenta}.")
        if cuenta == request.user and not cuenta.is_staff and not self._sesion_cerrada(request):
            messages.success(request, "Ya no eres administrador.")
            return redirect("contactos:listado")
        return self._volver_al_listado(request)

    def _sesion_cerrada(self, request):
        """Indica si el cambio cerró la sesión actual, porque la cuenta era la propia."""
        return not request.session.exists(request.session.session_key)

    def _volver_al_listado(self, request):
        if self._sesion_cerrada(request):
            logout(request)
            return redirect("entrar")
        return redirect("admin:cuentas_usuario_changelist")

    @method_decorator(sensitive_post_parameters())
    def user_change_password(self, request, id, form_url=""):
        """Django muestra la pantalla y los errores; si la contraseña es válida, guarda el servicio.

        Django, además, mantendría abierta la sesión de quien cambia su propia contraseña.
        """
        cuenta = self.get_object(request, unquote(id))
        if cuenta and request.method == "POST":
            formulario = self.change_password_form(cuenta, request.POST)
            if formulario.is_valid():
                services.cambiar_contrasena(
                    cuenta.pk,
                    contrasena=formulario.cleaned_data["password1"],
                    actor=request.user,
                    ip=obtener_ip(request),
                )
                messages.success(request, f"Se cambió la contraseña de {cuenta}.")
                return self._volver_al_listado(request)
        return super().user_change_password(request, id, form_url)

    # El historial propio del admin no guarda la IP y se puede borrar: se usa AuditoriaCuenta.

    def history_view(self, request, object_id, extra_context=None):
        auditoria = reverse("admin:cuentas_auditoriacuenta_changelist")
        return redirect(f"{auditoria}?{urlencode({'cuenta__id__exact': object_id})}")

    def log_addition(self, *args):
        pass

    def log_change(self, *args):
        pass

    # --- Acciones del listado ---

    def _aplicar(self, request, cuentas, operacion, participio):
        hechas = 0
        for cuenta in cuentas:
            try:
                operacion(cuenta.pk, actor=request.user, ip=obtener_ip(request))
            except ValidationError as error:
                messages.error(request, f"No se cambió {cuenta}. {' '.join(error.messages)}")
            else:
                hechas += 1
        if hechas:
            messages.success(request, f"Cuentas {participio}: {hechas}.")
        if self._sesion_cerrada(request):
            return self._volver_al_listado(request)
        # Sin respuesta propia, el admin vuelve al listado conservando los filtros.

    @admin.action(description="Bloquear")
    def bloquear(self, request, cuentas):
        return self._aplicar(request, cuentas, services.bloquear, "bloqueadas")

    @admin.action(description="Desbloquear")
    def desbloquear(self, request, cuentas):
        return self._aplicar(request, cuentas, services.desbloquear, "desbloqueadas")

    @admin.action(description="Desactivar")
    def desactivar(self, request, cuentas):
        return self._aplicar(request, cuentas, services.desactivar, "desactivadas")

    @admin.action(description="Reactivar")
    def reactivar(self, request, cuentas):
        return self._aplicar(request, cuentas, services.reactivar, "reactivadas")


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
