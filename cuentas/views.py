"""Vistas delgadas: reciben la petición, llaman al servicio y eligen la respuesta."""
from functools import partial, wraps

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.views import LoginView
from django.core.exceptions import BadRequest, PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from config.ip import obtener_ip
from config.ventanas import mostrar, terminar
from contactos.permisos import es_admin
from cuentas import selectores, services
from cuentas.forms import (
    BuscarCuentaForm,
    FormularioAlta,
    FormularioContrasena,
    FormularioEdicion,
    FormularioEntrar,
    FormularioPermisos,
)
from cuentas.models import Usuario

CUENTAS_POR_PAGINA = 20
TEXTO_BUSCADO = "texto_buscado_usuarios"


class Entrar(LoginView):
    """Única página sin sesión. Django ya comprueba que `next` apunte a este mismo sitio."""

    template_name = "cuentas/entrar.html"
    authentication_form = FormularioEntrar
    redirect_authenticated_user = True


# Lo que se puede hacer con una cuenta de un clic: operación, botón y mensaje. Cada una tiene su ruta.
OPERACIONES = {
    "bloquear": (services.bloquear, "Bloquear", "Se bloqueó la cuenta y se cerraron sus sesiones."),
    "desbloquear": (services.desbloquear, "Desbloquear", "Se desbloqueó la cuenta."),
    "desactivar": (
        services.desactivar,
        "Desactivar",
        "Se desactivó la cuenta y se cerraron sus sesiones.",
    ),
    "reactivar": (services.reactivar, "Reactivar", "Se reactivó la cuenta."),
    "dar-admin": (
        partial(services.cambiar_rol, es_admin=True),
        "Dar rol de administrador",
        "Ahora es administrador.",
    ),
    "quitar-admin": (
        partial(services.cambiar_rol, es_admin=False),
        "Quitar rol de administrador",
        "Ya no es administrador.",
    ),
}


def _operaciones_de(cuenta):
    """Las que corresponden a su estado y a su rol. El servicio lo vuelve a comprobar."""
    por_estado = {
        Usuario.Estado.ACTIVO: ["bloquear", "desactivar"],
        Usuario.Estado.BLOQUEADO: ["desbloquear", "desactivar"],
        Usuario.Estado.INACTIVO: ["reactivar"],
    }
    nombres = [*por_estado[cuenta.estado], "quitar-admin" if cuenta.is_staff else "dar-admin"]
    return [
        {"ruta": reverse(f"usuario_{nombre}", args=[cuenta.pk]), "boton": OPERACIONES[nombre][1]}
        for nombre in nombres
    ]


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
    estado = request.GET.get("estado")
    if estado not in Usuario.Estado.values:
        estado = ""
    texto = request.session.get(TEXTO_BUSCADO, "")
    cuentas = selectores.buscar_cuentas(texto, estado)
    contexto = {
        "pagina": Paginator(cuentas, CUENTAS_POR_PAGINA).get_page(request.GET.get("pagina")),
        "texto": texto,
        "estado": estado,
        "estados": [("", "Todos"), *((e.value, f"{e.label}s") for e in Usuario.Estado)],
        "buscador": BuscarCuentaForm(initial={"texto": texto, "estado": estado}),
    }
    return render(request, "cuentas/usuarios.html", contexto)


@solo_administradores
@require_POST
def buscar(request):
    """Guarda el texto en la sesión: puede ser un correo, que no debe quedar en la dirección."""
    formulario = BuscarCuentaForm(request.POST)
    if not formulario.is_valid():
        # La pantalla no permite enviar un texto ni un estado inválidos.
        raise BadRequest
    request.session[TEXTO_BUSCADO] = formulario.cleaned_data["texto"]
    estado = formulario.cleaned_data["estado"]
    return redirect(reverse("usuarios", query={"estado": estado} if estado else None))


@solo_administradores
@require_GET
def usuario(request, cuenta_id):
    cuenta = get_object_or_404(Usuario, pk=cuenta_id)
    contexto = {"cuenta": cuenta, "operaciones": _operaciones_de(cuenta)}
    return render(request, "cuentas/usuario.html", contexto)


def _guardar(formulario, operacion, *argumentos, **datos):
    """Llama al servicio. Si rechaza el cambio, muestra el motivo en el formulario."""
    try:
        return True, operacion(*argumentos, **datos)
    except ValidationError as error:
        formulario.add_error(None, error)
        return False, None


def _terminar(request, texto, cuenta_id):
    """Avisa del resultado. Si el cambio cerró la sesión actual, toda la página va a entrar."""
    if not request.session.exists(request.session.session_key):
        messages.success(request, texto)
        logout(request)
        return redirect("entrar")
    return terminar(request, texto, "usuario", cuenta_id)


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
            texto = f"Se creó la cuenta {cuenta}."
            if cuenta.is_staff:
                return terminar(request, texto, "usuario", cuenta.pk)
            # Un usuario nuevo no puede ver nada hasta que se le asignen permisos.
            messages.success(request, texto)
            return redirect("usuario_permisos", cuenta.pk)
    contexto = {"formulario": formulario}
    con_errores = request.method == "POST"
    return mostrar(request, "cuentas/usuario_formulario.html", contexto, con_errores=con_errores)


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
            return _terminar(request, f"Se guardó la cuenta {datos['email']}.", cuenta.pk)
    contexto = {"formulario": formulario, "cuenta": cuenta}
    con_errores = request.method == "POST"
    return mostrar(request, "cuentas/usuario_formulario.html", contexto, con_errores=con_errores)


@solo_administradores
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def contrasena(request, cuenta_id):
    cuenta = get_object_or_404(Usuario, pk=cuenta_id)
    formulario = FormularioContrasena(cuenta, request.POST or None)
    if formulario.is_valid():
        guardada, _ = _guardar(
            formulario,
            services.cambiar_contrasena,
            cuenta.pk,
            contrasena=formulario.cleaned_data["password1"],
            actor=request.user,
            ip=obtener_ip(request),
        )
        if guardada:
            return _terminar(request, f"Se cambió la contraseña de {cuenta}.", cuenta.pk)
    contexto = {"cuenta": cuenta, "formulario": formulario}
    con_errores = request.method == "POST"
    return mostrar(request, "cuentas/contrasena.html", contexto, con_errores=con_errores)


@solo_administradores
@require_POST
def operar(request, cuenta_id, nombre):
    """Cambia el estado o el rol de una cuenta."""
    cuenta = get_object_or_404(Usuario, pk=cuenta_id)
    operacion, _, mensaje = OPERACIONES[nombre]
    try:
        operacion(cuenta.pk, actor=request.user, ip=obtener_ip(request))
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
        return redirect("usuario", cuenta.pk)
    if nombre == "quitar-admin" and cuenta == request.user:
        messages.success(request, "Ya no eres administrador.")
        return redirect("contactos:inicio")
    return _terminar(request, mensaje, cuenta.pk)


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
