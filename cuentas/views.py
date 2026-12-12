"""Vistas delgadas: reciben la petición, llaman al servicio y eligen la respuesta."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods

from config.ip import obtener_ip
from contactos.permisos import es_admin
from cuentas import services
from cuentas.forms import (
    FormularioAlta,
    FormularioEdicion,
    FormularioEntrar,
    FormularioPermisos,
)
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


def _guardar(formulario, operacion, *argumentos, **datos):
    """Llama al servicio. Si rechaza el cambio, muestra el motivo en el formulario."""
    try:
        return True, operacion(*argumentos, **datos)
    except ValidationError as error:
        formulario.add_error(None, error)
        return False, None


def _volver_a_la_cuenta(request, cuenta_id):
    """Lleva a la página de la cuenta, o a entrar si el cambio cerró la sesión actual."""
    if not request.session.exists(request.session.session_key):
        logout(request)
        return redirect("entrar")
    return redirect("usuario", cuenta_id)


@solo_administradores
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def crear(request):
    formulario = FormularioAlta(request.POST or None)
    if formulario.is_valid():
        datos = formulario.cleaned_data
        guardada, cuenta = _guardar(
            formulario,
            services.crear_cuenta,
            correo=datos["email"],
            nombres=datos["first_name"],
            apellidos=datos["last_name"],
            contrasena=datos["password1"],
            es_admin=datos["is_staff"],
            actor=request.user,
            ip=obtener_ip(request),
        )
        if guardada:
            messages.success(request, f"Se creó la cuenta {cuenta}.")
            # Un usuario nuevo no puede ver nada hasta que se le asignen permisos.
            return redirect("usuario" if cuenta.is_staff else "usuario_permisos", cuenta.pk)
    return render(request, "cuentas/usuario_formulario.html", {"formulario": formulario})


@solo_administradores
@require_http_methods(["GET", "POST"])
def editar(request, cuenta_id):
    cuenta = get_object_or_404(Usuario, pk=cuenta_id)
    formulario = FormularioEdicion(request.POST or None, instance=cuenta)
    if formulario.is_valid():
        datos = formulario.cleaned_data
        guardada, _ = _guardar(
            formulario,
            services.editar_cuenta,
            cuenta.pk,
            correo=datos["email"],
            nombres=datos["first_name"],
            apellidos=datos["last_name"],
            actor=request.user,
            ip=obtener_ip(request),
        )
        if guardada:
            messages.success(request, f"Se guardó la cuenta {datos['email']}.")
            return _volver_a_la_cuenta(request, cuenta.pk)
    contexto = {"formulario": formulario, "cuenta": cuenta}
    return render(request, "cuentas/usuario_formulario.html", contexto)


@solo_administradores
@require_http_methods(["GET", "POST"])
def permisos(request, cuenta_id):
    cuenta = get_object_or_404(Usuario, pk=cuenta_id)
    if request.method == "POST":
        formulario = FormularioPermisos(request.POST)
        if formulario.is_valid():
            guardados, _ = _guardar(
                formulario,
                services.asignar_permisos,
                cuenta.pk,
                formulario.cleaned_data["permisos"],
                actor=request.user,
                ip=obtener_ip(request),
            )
            if guardados:
                messages.success(request, f"Se guardaron los permisos de {cuenta}.")
                return redirect("usuario_permisos", cuenta.pk)
    else:
        asignados = cuenta.user_permissions.values_list("codename", flat=True)
        formulario = FormularioPermisos(initial={"permisos": list(asignados)})
    return render(
        request, "cuentas/permisos.html", {"cuenta": cuenta, "formulario": formulario}
    )
