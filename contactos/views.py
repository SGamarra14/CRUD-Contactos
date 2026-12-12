"""Vistas delgadas: reciben la petición, llaman al servicio y eligen la respuesta."""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from config.ip import obtener_ip
from contactos import services
from contactos.forms import (
    ComprobarDocumentoForm,
    ContactoForm,
    CorreoFormSet,
    TelefonoFormSet,
)
from contactos.models import Contacto
from contactos.validadores import clave_documento

CONTACTOS_POR_PAGINA = 20


@require_GET
def listado(request):
    contactos = Contacto.objects.prefetch_related("telefonos", "correos")
    pagina = Paginator(contactos, CONTACTOS_POR_PAGINA).get_page(request.GET.get("pagina"))
    return render(request, "contactos/listado.html", {"pagina": pagina})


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
    respuesta = FileResponse(contacto.foto.open("rb"), content_type=contacto.foto_mime)
    # Sin copias en el equipo: después de cerrar sesión no debe poder verse.
    respuesta["Cache-Control"] = "private, no-store"
    return respuesta


def _advertencia(repetidos, datos):
    """Contexto de la plantilla que avisa de un documento repetido y pide confirmarlo."""
    documento = clave_documento(datos["tipo_documento"], datos["numero_documento"])
    return {"repetidos": repetidos, "documento": documento}


@require_http_methods(["GET", "POST"])
def crear(request):
    enviado = request.method == "POST"
    datos, archivos = (request.POST, request.FILES) if enviado else (None, None)
    formulario = ContactoForm(datos, archivos)
    telefonos = TelefonoFormSet(datos, prefix="telefonos")
    correos = CorreoFormSet(datos, prefix="correos")
    contexto = {"formulario": formulario, "telefonos": telefonos, "correos": correos}

    # La lista evita detenerse en el primero que falla: se muestran todos los errores juntos.
    if enviado and all([f.is_valid() for f in (formulario, telefonos, correos)]):
        try:
            contacto = services.crear_contacto(
                datos=formulario.cleaned_data,
                telefonos=telefonos.valores(),
                correos=correos.valores(),
                foto=formulario.cleaned_data["foto"],
                usuario=request.user,
                ip=obtener_ip(request),
                confirmar_repetido=formulario.repetido_confirmado,
            )
        except services.DocumentoRepetido as error:
            contexto.update(_advertencia(error.contactos, formulario.cleaned_data))
        except ValidationError as error:
            formulario.add_error(None, error)
        else:
            messages.success(request, "Contacto creado.")
            return redirect("contactos:ficha", contacto.pk)

    return render(request, "contactos/formulario.html", contexto)


@require_POST
def comprobar_documento(request):
    """Fragmento HTML con la advertencia, o vacío si no hay nada que advertir."""
    formulario = ComprobarDocumentoForm(request.POST)
    if not formulario.is_valid():
        # Un documento incompleto no es un error todavía: se está escribiendo.
        return HttpResponse()
    datos = formulario.cleaned_data
    repetidos = services.buscar_repetidos(
        datos["tipo_documento"], datos["numero_documento"], contacto=datos["contacto"]
    )
    return render(request, "contactos/_repetidos.html", _advertencia(repetidos, datos))
