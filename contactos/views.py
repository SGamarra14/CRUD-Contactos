"""Vistas delgadas: reciben la petición, llaman al servicio y eligen la respuesta."""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods

from config.ip import obtener_ip
from contactos import services
from contactos.forms import ContactoForm, CorreoFormSet, TelefonoFormSet
from contactos.models import Contacto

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


@require_http_methods(["GET", "POST"])
def crear(request):
    enviado = request.method == "POST"
    datos, archivos = (request.POST, request.FILES) if enviado else (None, None)
    formulario = ContactoForm(datos, archivos)
    telefonos = TelefonoFormSet(datos, prefix="telefonos")
    correos = CorreoFormSet(datos, prefix="correos")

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
            )
        except ValidationError as error:
            formulario.add_error(None, error)
        else:
            messages.success(request, "Contacto creado.")
            return redirect("contactos:ficha", contacto.pk)

    contexto = {"formulario": formulario, "telefonos": telefonos, "correos": correos}
    return render(request, "contactos/formulario.html", contexto)
