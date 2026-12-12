"""Vistas delgadas: reciben la petición, llaman al servicio y eligen la respuesta."""
from functools import partial, wraps

from django.contrib import messages
from django.core.exceptions import BadRequest, PermissionDenied, ValidationError
from django.core.files.storage import default_storage
from django.core.paginator import Paginator
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from config.ip import obtener_ip
from contactos import selectores, services
from contactos.forms import BuscarForm, ContactoForm, CorreoFormSet, TelefonoFormSet
from contactos.historial import entradas_de, fotos_de
from contactos.models import Contacto
from contactos.permisos import Accion, acciones_de, puede, tipos_visibles

CONTACTOS_POR_PAGINA = 20


def solo_administradores(vista):
    @wraps(vista)
    def con_permiso(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return vista(request, *args, **kwargs)

    return con_permiso


def _exigir(usuario, accion, tipo):
    """404 si no puede ver ese tipo, igual que si no hubiera nada; 403 si solo le falta la acción."""
    if not puede(usuario, Accion.VER, tipo):
        raise Http404
    if not puede(usuario, accion, tipo):
        raise PermissionDenied


@require_GET
def inicio(request):
    """Lleva al primer tablero que la persona puede ver."""
    for tipo in tipos_visibles(request.user):
        return redirect("contactos:tablero", tipo)
    return render(request, "contactos/sin_tableros.html")


def _clave_de_busqueda(tipo):
    return f"texto_buscado_{tipo}"


@require_GET
def tablero(request, tipo):
    _exigir(request.user, Accion.VER, tipo)
    texto = request.session.get(_clave_de_busqueda(tipo), "")
    contactos = selectores.buscar(request.user, tipo, texto).prefetch_related(
        "telefonos", "correos"
    )
    contexto = {
        "tipo": tipo,
        "acciones": acciones_de(request.user, tipo),
        "pagina": Paginator(contactos, CONTACTOS_POR_PAGINA).get_page(request.GET.get("pagina")),
        "texto": texto,
        "buscador": BuscarForm(initial={"texto": texto}),
    }
    return render(request, "contactos/tablero.html", contexto)


@require_POST
def buscar(request, tipo):
    """Guarda el texto en la sesión: en la dirección quedaría en el historial y en los registros."""
    _exigir(request.user, Accion.VER, tipo)
    formulario = BuscarForm(request.POST)
    if not formulario.is_valid():
        # El campo de la pantalla no permite enviar un texto inválido.
        raise BadRequest
    request.session[_clave_de_busqueda(tipo)] = formulario.cleaned_data["texto"]
    return redirect("contactos:tablero", tipo)


@require_GET
def ficha(request, contacto_id):
    contacto = get_object_or_404(Contacto, pk=contacto_id)
    return render(request, "contactos/ficha.html", {"contacto": contacto})


@require_GET
def foto(request, contacto_id):
    """Única forma de ver una foto: la carpeta donde se guardan no tiene dirección pública."""
    contacto = get_object_or_404(Contacto.todos, pk=contacto_id)
    if contacto.deleted_at and not request.user.is_staff:
        raise Http404
    return _responder_foto(contacto.foto.name, contacto.foto_mime)


def _responder_foto(ruta, mime):
    try:
        archivo = default_storage.open(ruta)
    except FileNotFoundError:
        raise Http404 from None
    respuesta = FileResponse(archivo, content_type=mime)
    # Sin copias en el equipo: después de cerrar sesión no debe poder verse.
    respuesta["Cache-Control"] = "private, no-store"
    return respuesta


def _ya_no_disponible(request):
    messages.error(request, "Este contacto ya no está disponible. No se guardó ningún cambio.")
    return redirect("contactos:inicio")


def _atender_formulario(request, *, guardar, mensaje, contacto=None):
    """Muestra o procesa el formulario, el mismo para crear y para editar."""
    enviado = request.method == "POST"
    datos, archivos = (request.POST, request.FILES) if enviado else (None, None)
    contexto = {"contacto": contacto}
    telefonos_actuales = correos_actuales = None
    if contacto:
        # Antes de llenar el formulario, que modifica el objeto en memoria.
        contexto["dni_actual"] = contacto.dni
        if not enviado:
            # Al recibir el formulario, una fila igual a su valor inicial se tomaría por vacía.
            telefonos_actuales = list(contacto.telefonos.values("numero", "tipo"))
            correos_actuales = list(contacto.correos.values("email"))

    formulario = ContactoForm(
        datos,
        archivos,
        instance=contacto,
        puede_cambiar_dni=contacto is None or request.user.is_staff,
    )
    telefonos = TelefonoFormSet(datos, prefix="telefonos", initial=telefonos_actuales)
    correos = CorreoFormSet(datos, prefix="correos", initial=correos_actuales)
    contexto.update(formulario=formulario, telefonos=telefonos, correos=correos)

    # La lista evita detenerse en el primero que falla: se muestran todos los errores juntos.
    if enviado and all([f.is_valid() for f in (formulario, telefonos, correos)]):
        try:
            guardado = guardar(
                datos=formulario.cleaned_data,
                telefonos=telefonos.valores(),
                correos=correos.valores(),
                foto=formulario.foto_nueva,
                usuario=request.user,
                ip=obtener_ip(request),
            )
        except services.DniOcupado as error:
            formulario.add_error("dni", str(error))
        except services.ContactoNoDisponible:
            return _ya_no_disponible(request)
        except ValidationError as error:
            formulario.add_error(None, error)
        else:
            messages.success(request, mensaje)
            return redirect("contactos:ficha", guardado.pk)
    return render(request, "contactos/formulario.html", contexto)


@require_http_methods(["GET", "POST"])
def crear(request):
    return _atender_formulario(
        request, guardar=services.crear_contacto, mensaje="Contacto creado."
    )


@require_http_methods(["GET", "POST"])
def editar(request, contacto_id):
    contacto = Contacto.objects.filter(pk=contacto_id).first()
    if contacto is None:
        if request.method == "POST":
            return _ya_no_disponible(request)
        raise Http404
    return _atender_formulario(
        request,
        guardar=partial(services.editar_contacto, contacto_id),
        mensaje="Cambios guardados.",
        contacto=contacto,
    )


@solo_administradores
@require_http_methods(["GET", "POST"])
def eliminar(request, contacto_id):
    if request.method == "GET":
        contacto = get_object_or_404(Contacto, pk=contacto_id)
        return render(request, "contactos/eliminar.html", {"contacto": contacto})
    try:
        services.eliminar_contacto(contacto_id, usuario=request.user, ip=obtener_ip(request))
    except services.ContactoNoDisponible:
        return _ya_no_disponible(request)
    messages.success(request, "Contacto eliminado.")
    return redirect("contactos:inicio")


@solo_administradores
@require_GET
def historial(request, contacto_id):
    contacto = get_object_or_404(Contacto.todos, pk=contacto_id)
    contexto = {"contacto": contacto, "entradas": entradas_de(contacto)}
    return render(request, "contactos/historial.html", contexto)


@solo_administradores
@require_GET
def foto_del_historial(request, contacto_id, foto_id):
    """Una foto que el contacto tiene o tuvo. Solo se busca entre las de su propio historial."""
    contacto = get_object_or_404(Contacto.todos, pk=contacto_id)
    foto = fotos_de(contacto).get(str(foto_id))
    if foto is None:
        raise Http404
    return _responder_foto(foto.ruta, foto.mime)


@solo_administradores
@require_http_methods(["GET", "POST"])
def borrar_foto(request, contacto_id, foto_id):
    contacto = get_object_or_404(Contacto.todos, pk=contacto_id)
    if request.method == "GET":
        foto = fotos_de(contacto).get(str(foto_id))
        if foto is None or not foto.se_puede_borrar:
            raise Http404
        contexto = {"contacto": contacto, "foto": foto}
        return render(request, "contactos/borrar_foto.html", contexto)
    try:
        services.borrar_foto_anterior(
            contacto_id, str(foto_id), usuario=request.user, ip=obtener_ip(request)
        )
    except services.FotoNoDisponible:
        messages.error(request, "Esa foto es la actual o ya se borró. No se hizo ningún cambio.")
    else:
        messages.success(request, "Foto borrada definitivamente.")
    return redirect("contactos:historial", contacto_id)


@solo_administradores
@require_GET
def eliminados(request):
    contactos = (
        Contacto.todos.filter(deleted_at__isnull=False)
        .select_related("updated_by")
        .order_by("-deleted_at", "-id")
    )
    pagina = Paginator(contactos, CONTACTOS_POR_PAGINA).get_page(request.GET.get("pagina"))
    return render(request, "contactos/eliminados.html", {"pagina": pagina})


@solo_administradores
@require_http_methods(["GET", "POST"])
def restaurar(request, contacto_id):
    if request.method == "GET":
        contacto = get_object_or_404(Contacto.todos, pk=contacto_id, deleted_at__isnull=False)
        return render(request, "contactos/restaurar.html", {"contacto": contacto})
    try:
        services.restaurar_contacto(contacto_id, usuario=request.user, ip=obtener_ip(request))
    except services.ContactoNoDisponible:
        messages.error(request, "Este contacto ya no está entre los eliminados.")
    except services.DniOcupado as error:
        messages.error(request, f"No se restauró el contacto. {error}")
    else:
        messages.success(request, "Contacto restaurado.")
        return redirect("contactos:ficha", contacto_id)
    return redirect("contactos:eliminados")
