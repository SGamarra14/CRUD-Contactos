"""Sitio de administración de Django, ajustado a las reglas de acceso del proyecto."""
from functools import update_wrapper

from django.contrib import admin
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse


class SitioAdmin(admin.AdminSite):
    site_title = site_header = "Gestor de contactos"
    index_title = "Administración"

    def admin_view(self, view, cacheable=False):
        """Responde 403 a quien tiene sesión sin ser administrador, en vez de pedirle que entre."""
        vista = super().admin_view(view, cacheable)

        def con_permiso(request, *args, **kwargs):
            if request.user.is_authenticated and not self.has_permission(request):
                raise PermissionDenied
            return vista(request, *args, **kwargs)

        return update_wrapper(con_permiso, vista)

    @login_not_required
    def login(self, request, extra_context=None):
        """Redirige a nuestra página: la de Django no cuenta los intentos fallidos."""
        if not request.user.is_authenticated:
            inicio = reverse("admin:index")
            return redirect_to_login(request.GET.get("next") or inicio)
        if not self.has_permission(request):
            raise PermissionDenied
        return redirect("admin:index")

    def password_change(self, request, extra_context=None):
        """Nadie cambia su propia contraseña desde aquí: se hace en el listado de cuentas."""
        raise Http404

    password_change_done = password_change


class SoloLectura(admin.ModelAdmin):
    """Para las auditorías: todo administrador puede verlas y nadie puede cambiarlas."""

    def has_module_permission(self, request):
        return True

    def has_view_permission(self, request, obj=None):
        return True

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
