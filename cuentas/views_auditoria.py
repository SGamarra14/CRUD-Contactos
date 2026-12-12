"""Pantallas de la auditoría: solo lectura y solo para administradores."""
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET

from config.ventanas import mostrar
from cuentas import auditoria
from cuentas.auditoria import Pestana
from cuentas.forms import FiltrosAuditoria
from cuentas.views import solo_administradores

REGISTROS_POR_PAGINA = 20


def _pestana(valor):
    if valor not in Pestana.values:
        raise Http404
    return Pestana(valor)


@solo_administradores
@require_GET
def inicio(request):
    return redirect("auditoria", Pestana.CONTACTOS)


@solo_administradores
@require_GET
def listado(request, pestana):
    pestana = _pestana(pestana)
    filtros = FiltrosAuditoria(request.GET, pestana=pestana)
    # Con un filtro inválido se muestra el error y todos los registros: aplicar solo los demás
    # daría un resultado que no es el que se pidió.
    datos = filtros.cleaned_data if filtros.is_valid() else {}
    registros = auditoria.registros(
        request.user,
        pestana,
        desde=datos.get("desde"),
        hasta=datos.get("hasta"),
        autor=datos.get("usuario"),
        accion=datos.get("accion"),
    )
    pagina = Paginator(registros, REGISTROS_POR_PAGINA).get_page(request.GET.get("pagina"))
    contexto = {
        "pestana": pestana,
        "pestanas": Pestana,
        "filtros": filtros,
        "hay_filtros": any(request.GET.get(campo) for campo in filtros.fields),
        "pagina": pagina,
        "registros": [auditoria.resumir(pestana, registro) for registro in pagina],
    }
    return render(request, "cuentas/auditoria.html", contexto)


@solo_administradores
@require_GET
def detalle(request, pestana, registro_id):
    pestana = _pestana(pestana)
    contexto = auditoria.detalle(request.user, pestana, registro_id)
    if contexto is None:
        raise Http404
    return mostrar(request, "cuentas/auditoria_detalle.html", {**contexto, "pestana": pestana})
