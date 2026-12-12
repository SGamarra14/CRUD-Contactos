"""Vistas delgadas: reciben la petición, llaman al servicio y eligen la respuesta."""
from functools import partial, wraps

from django.contrib import messages
from django.core.exceptions import BadRequest, PermissionDenied, ValidationError
from django.core.files.storage import default_storage
from django.core.paginator import Paginator
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from config.ip import obtener_ip
from contactos import services
from contactos.forms import (
    BuscarForm,
    ComprobarDocumentoForm,
    ContactoForm,
    CorreoFormSet,
    TelefonoFormSet,
)
from contactos.historial import entradas_de, fotos_de
from contactos.models import Contacto
from contactos.validadores import TipoDocumento, clave_documento

CONTACTOS_POR_PAGINA = 20
TEXTO_BUSCADO = "texto_buscado"


def solo_administradores(vista):
    @wraps(vista)
    def con_permiso(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return vista(request, *args, **kwargs)

    return con_permiso


@require_GET
def listado(request):
    texto = request.session.get(TEXTO_BUSCADO, "")
    contactos = services.buscar_contactos(texto).prefetch_related("telefonos", "correos")
    contexto = {
        "pagina": Paginator(contactos, CONTACTOS_POR_PAGINA).get_page(request.GET.get("pagina")),
        "texto": texto,
        "buscador": BuscarForm(initial={"texto": texto}),
    }
    return render(request, "contactos/listado.html", contexto)


@require_POST
def buscar(request):
    """Guarda el texto en la sesión: en la dirección quedaría en el historial y en los registros."""
    formulario = BuscarForm(request.POST)
    if not formulario.is_valid():
        # El campo de la pantalla no permite enviar un texto inválido.
        raise BadRequest
    request.session[TEXTO_BUSCADO] = formulario.cleaned_data["texto"]
    return redirect("contactos:listado")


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


def _advertencia(repetidos, datos):
    """Contexto de la plantilla que avisa de un documento repetido y pide confirmarlo."""
    documento = clave_documento(datos["tipo_documento"], datos["numero_documento"])
    return {"repetidos": repetidos, "documento": documento}


def _aviso_de_documento(datos, contacto=None):
    """Contexto con el impedimento o la advertencia que corresponde a un documento, si los hay."""
    documento = datos["tipo"], datos["tipo_documento"], datos["numero_documento"]
    if ocupados := services.buscar_ocupados(*documento, contacto=contacto):
        return {"ocupados": ocupados}
    return _advertencia(services.buscar_repetidos(*documento, contacto=contacto), datos)


def _ya_no_disponible(request):
    messages.error(request, "Este contacto ya no está disponible. No se guardó ningún cambio.")
    return redirect("contactos:listado")


def _atender_formulario(request, *, guardar, mensaje, contacto=None):
    """Muestra o procesa el formulario, el mismo para crear y para editar."""
    enviado = request.method == "POST"
    datos, archivos = (request.POST, request.FILES) if enviado else (None, None)
    contexto = {"contacto": contacto}
    telefonos_actuales = correos_actuales = None
    if contacto:
        # Antes de llenar el formulario, que modifica el objeto en memoria.
        contexto["documento_actual"] = (
            f"{contacto.get_tipo_documento_display()} {contacto.numero_documento}"
        )
        contexto["tiene_ruc"] = contacto.tipo_documento == TipoDocumento.RUC
        if not enviado:
            # Al recibir el formulario, una fila igual a su valor inicial se tomaría por vacía.
            telefonos_actuales = list(contacto.telefonos.values("numero", "tipo"))
            correos_actuales = list(contacto.correos.values("email"))

    formulario = ContactoForm(
        datos,
        archivos,
        instance=contacto,
        puede_cambiar_documento=contacto is None or request.user.is_staff,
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
                confirmar_repetido=formulario.repetido_confirmado,
            )
        except services.DocumentoOcupado as error:
            contexto["ocupados"] = error.contactos
        except services.DocumentoRepetido as error:
            contexto.update(_advertencia(error.contactos, formulario.cleaned_data))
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
    return redirect("contactos:listado")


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
    contacto = Contacto.todos.filter(pk=contacto_id, deleted_at__isnull=False).first()
    if contacto is None and request.method == "GET":
        raise Http404
    if request.method == "POST":
        confirmado = contacto and request.POST.get("confirmar_repetido") == clave_documento(
            contacto.tipo_documento, contacto.numero_documento
        )
        try:
            services.restaurar_contacto(
                contacto_id,
                usuario=request.user,
                ip=obtener_ip(request),
                confirmar_repetido=confirmado,
            )
        except services.ContactoNoDisponible:
            messages.error(request, "Este contacto ya no está entre los eliminados.")
            return redirect("contactos:eliminados")
        except (services.DocumentoOcupado, services.DocumentoRepetido):
            # Se vuelve a mostrar la página, que incluye el impedimento o la advertencia.
            pass
        else:
            messages.success(request, "Contacto restaurado.")
            return redirect("contactos:ficha", contacto_id)

    documento = {
        "tipo": contacto.tipo,
        "tipo_documento": contacto.tipo_documento,
        "numero_documento": contacto.numero_documento,
    }
    contexto = {
        "contacto": contacto,
        "accion": "restaurarlo",
        **_aviso_de_documento(documento),
    }
    return render(request, "contactos/restaurar.html", contexto)


@require_POST
def comprobar_documento(request):
    """Fragmento HTML con el impedimento o la advertencia, o vacío si el documento está libre."""
    formulario = ComprobarDocumentoForm(request.POST)
    if not formulario.is_valid():
        # Un documento incompleto no es un error todavía: se está escribiendo.
        return HttpResponse()
    datos = formulario.cleaned_data
    return render(
        request, "contactos/_repetidos.html", _aviso_de_documento(datos, datos["contacto"])
    )
