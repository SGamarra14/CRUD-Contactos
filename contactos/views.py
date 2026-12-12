"""Vistas delgadas: reciben la petición, llaman al servicio y eligen la respuesta."""
from functools import partial

from django.contrib import messages
from django.core.exceptions import BadRequest, PermissionDenied, ValidationError
from django.core.files.storage import default_storage
from django.core.paginator import Paginator
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from config.ip import obtener_ip
from config.ventanas import mostrar, terminar
from contactos import selectores, services
from contactos.forms import BuscarForm, ContactoForm, CorreoFormSet, TelefonoFormSet
from contactos.historial import entradas_de, fotos_de
from contactos.permisos import Accion, es_admin, puede, tipos_visibles
from contactos.prefijos import numero_nacional
from contactos.validadores import Tipo

CONTACTOS_POR_PAGINA = 20


def _exigir(usuario, accion, tipo):
    """404 si no puede ver ese tipo, igual que si no hubiera nada; 403 si solo le falta la acción."""
    if not puede(usuario, Accion.VER, tipo):
        raise Http404
    if not puede(usuario, accion, tipo):
        raise PermissionDenied


def _contacto(request, contacto_id, accion=Accion.VER):
    """El contacto, si la persona puede hacer eso con él. Uno que no puede ver es 404."""
    contacto = get_object_or_404(selectores.vigentes(request.user), pk=contacto_id)
    _exigir(request.user, accion, contacto.tipo)
    return contacto


def _contacto_para_admin(request, contacto_id):
    """El contacto, vigente o eliminado. Quien no es administrador recibe 403 solo si puede verlo."""
    contacto = get_object_or_404(selectores.accesibles(request.user), pk=contacto_id)
    if not es_admin(request.user):
        raise PermissionDenied
    return contacto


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
        "titulo_nuevo": f"Nuevo {tipo.label.lower()}",
        "sin_contactos": f"Todavía no hay {tipo.plural.lower()}.",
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
    contacto = _contacto(request, contacto_id)
    return mostrar(request, "contactos/ficha.html", {"contacto": contacto})


@require_GET
def foto(request, contacto_id):
    """Única forma de ver una foto: la carpeta donde se guardan no tiene dirección pública."""
    contacto = get_object_or_404(selectores.accesibles(request.user), pk=contacto_id)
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


def _ya_no_disponible(request, contacto_id):
    """Explica por qué no se guardó. A quien no puede ver ese tipo le responde 404."""
    contacto = selectores.recien_eliminado(request.user, contacto_id)
    if contacto is None:
        raise Http404
    texto = "Este contacto ya no está disponible. No se guardó ningún cambio."
    return terminar(request, texto, "contactos:tablero", contacto.tipo, nivel=messages.ERROR)


def _atender_formulario(request, *, tipo, guardar, titulo, contacto=None):
    """Muestra o procesa el formulario, el mismo para crear y para editar."""
    enviado = request.method == "POST"
    datos, archivos = (request.POST, request.FILES) if enviado else (None, None)
    contexto = {"tipo": tipo, "titulo": titulo, "contacto": contacto}
    telefonos_actuales = correos_actuales = None
    if contacto:
        # Antes de llenar el formulario, que modifica el objeto en memoria.
        contexto["dni_actual"] = contacto.dni
        if not enviado:
            # Al recibir el formulario, una fila igual a su valor inicial se tomaría por vacía.
            telefonos_actuales = [
                {**t, "numero": numero_nacional(t["numero"])}
                for t in contacto.telefonos.values("pais", "numero", "tipo")
            ]
            correos_actuales = list(contacto.correos.values("email"))

    formulario = ContactoForm(
        datos,
        archivos,
        instance=contacto,
        tipo=tipo,
        puede_cambiar_dni=contacto is None or es_admin(request.user),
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
            return _ya_no_disponible(request, contacto.pk)
        except ValidationError as error:
            formulario.add_error(None, error)
        else:
            return terminar(request, f"{tipo.label} guardado.", "contactos:ficha", guardado.pk)
    return mostrar(request, "contactos/formulario.html", contexto, con_errores=enviado)


@require_http_methods(["GET", "POST"])
def crear(request, tipo):
    """El tipo del contacto es el del tablero desde el que se crea."""
    _exigir(request.user, Accion.AGREGAR, tipo)
    return _atender_formulario(
        request,
        tipo=tipo,
        guardar=partial(services.crear_contacto, tipo=tipo),
        titulo=f"Nuevo {tipo.label.lower()}",
    )


@require_http_methods(["GET", "POST"])
def editar(request, contacto_id):
    try:
        contacto = _contacto(request, contacto_id, Accion.EDITAR)
    except Http404:
        if request.method == "POST":
            return _ya_no_disponible(request, contacto_id)
        raise
    tipo = Tipo(contacto.tipo)
    return _atender_formulario(
        request,
        tipo=tipo,
        guardar=partial(services.editar_contacto, contacto_id),
        titulo=f"Editar {tipo.label.lower()}",
        contacto=contacto,
    )


@require_http_methods(["GET", "POST"])
def eliminar(request, contacto_id):
    if request.method == "GET":
        contacto = _contacto(request, contacto_id, Accion.ELIMINAR)
        return render(request, "contactos/eliminar.html", {"contacto": contacto})
    try:
        contacto = services.eliminar_contacto(
            contacto_id, usuario=request.user, ip=obtener_ip(request)
        )
    except services.ContactoNoDisponible:
        return _ya_no_disponible(request, contacto_id)
    messages.success(request, "Contacto eliminado.")
    return redirect("contactos:tablero", contacto.tipo)


@require_GET
def historial(request, contacto_id):
    contacto = _contacto_para_admin(request, contacto_id)
    contexto = {"contacto": contacto, "entradas": entradas_de(contacto)}
    return render(request, "contactos/historial.html", contexto)


@require_GET
def foto_del_historial(request, contacto_id, foto_id):
    """Una foto que el contacto tiene o tuvo. Solo se busca entre las de su propio historial."""
    contacto = _contacto_para_admin(request, contacto_id)
    foto = fotos_de(contacto).get(str(foto_id))
    if foto is None:
        raise Http404
    return _responder_foto(foto.ruta, foto.mime)


@require_http_methods(["GET", "POST"])
def borrar_foto(request, contacto_id, foto_id):
    contacto = _contacto_para_admin(request, contacto_id)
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


@require_GET
def eliminados(request):
    if not es_admin(request.user):
        raise PermissionDenied
    contactos = (
        selectores.eliminados(request.user)
        .select_related("updated_by")
        .order_by("-deleted_at", "-id")
    )
    pagina = Paginator(contactos, CONTACTOS_POR_PAGINA).get_page(request.GET.get("pagina"))
    return render(request, "contactos/eliminados.html", {"pagina": pagina})


@require_http_methods(["GET", "POST"])
def restaurar(request, contacto_id):
    contacto = _contacto_para_admin(request, contacto_id)
    if request.method == "GET":
        if not contacto.deleted_at:
            raise Http404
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
