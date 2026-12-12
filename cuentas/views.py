"""Vistas delgadas: reciben la petición, llaman al servicio y eligen la respuesta."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods

from config.ip import obtener_ip
from contactos.permisos import es_admin
from cuentas import services
from cuentas.forms import FormularioEntrar, FormularioPermisos
from cuentas.models import Usuario

CUENTAS_POR_PAGINA = 20


class Entrar(LoginView):
    """Única página sin sesión. Django ya comprueba que `next` apunte a este mismo sitio."""

    template_name = "cuentas/entrar.html"
    authentication_form = FormularioEntrar
    redirect_authenticated_user = True


def solo_administradores(vista):
    @wraps(vista)
    def con_permiso(request, *args, **kwargs):
        if not es_admin(request.user):
            raise PermissionDenied
        return vista(request, *args, **kwargs)

    return con_permiso


@solo_administradores
@require_GET
def usuarios(request):
    cuentas = Usuario.objects.prefetch_related("user_permissions")
    pagina = Paginator(cuentas, CUENTAS_POR_PAGINA).get_page(request.GET.get("pagina"))
    return render(request, "cuentas/usuarios.html", {"pagina": pagina})


@solo_administradores
@require_GET
def usuario(request, cuenta_id):
    cuenta = get_object_or_404(Usuario, pk=cuenta_id)
    return render(request, "cuentas/usuario.html", {"cuenta": cuenta})


@solo_administradores
@require_http_methods(["GET", "POST"])
def permisos(request, cuenta_id):
    cuenta = get_object_or_404(Usuario, pk=cuenta_id)
    if request.method == "POST":
        formulario = FormularioPermisos(request.POST)
        if formulario.is_valid():
            try:
                services.asignar_permisos(
                    cuenta.pk,
                    formulario.cleaned_data["permisos"],
                    actor=request.user,
                    ip=obtener_ip(request),
                )
            except ValidationError as error:
                formulario.add_error(None, error)
            else:
                messages.success(request, f"Se guardaron los permisos de {cuenta}.")
                return redirect("usuario_permisos", cuenta.pk)
    else:
        asignados = cuenta.user_permissions.values_list("codename", flat=True)
        formulario = FormularioPermisos(initial={"permisos": list(asignados)})
    return render(
        request, "cuentas/permisos.html", {"cuenta": cuenta, "formulario": formulario}
    )
