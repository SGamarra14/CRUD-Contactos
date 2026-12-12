"""Una misma pantalla se abre como página completa o dentro de una ventana, según quién la pide.

HTMX marca sus peticiones con la cabecera HX-Request: es lo único que distingue un caso del otro. Los
permisos se comprueban antes, igual en ambos. Ver specs/003-rediseno-visual/contracts/ventanas.md.
"""
import json

from django.contrib import messages
from django.contrib.messages.storage.base import Message
from django.http import HttpResponse
from django.shortcuts import redirect, render, resolve_url


def es_ventana(request):
    return request.headers.get("HX-Request") == "true"


def mostrar(request, plantilla, contexto, *, con_errores=False):
    """La plantilla, que empieza con {% extends marco %}, como página o como ventana.

    En una ventana, 422 distingue un formulario rechazado. Como página sigue siendo 200.
    """
    ventana = es_ventana(request)
    marco = "components/modal.html" if ventana else "base_ventana.html"
    estado = 422 if ventana and con_errores else 200
    return render(request, plantilla, {**contexto, "marco": marco, "en_ventana": ventana}, status=estado)


def terminar(request, texto, destino, *argumentos, nivel=messages.SUCCESS):
    """Avisa del resultado. Una ventana se cierra y refresca la vista; una página va al destino."""
    if not es_ventana(request):
        messages.add_message(request, nivel, texto)
        return redirect(destino, *argumentos)
    return _con_aviso(texto, nivel, **{"ventana-cerrar": None})


def continuar(request, texto, destino, *argumentos):
    """Avisa del resultado y sigue en otra pantalla: en la misma ventana, o en otra página."""
    if not es_ventana(request):
        messages.success(request, texto)
        return redirect(destino, *argumentos)
    respuesta = _con_aviso(texto, messages.SUCCESS)
    # Una redirección cambiaría toda la página. Esto hace que HTMX pida la dirección y la muestre ahí.
    respuesta["HX-Location"] = json.dumps(
        {
            "path": resolve_url(destino, *argumentos),
            "source": "#ventana",
            "target": "#ventana-contenido",
            "push": "false",
        }
    )
    return respuesta


def _con_aviso(texto, nivel, **eventos):
    """Refresca la vista y muestra un aviso, además de los eventos que se indiquen."""
    eventos["vista-cambiada"] = None
    eventos["aviso"] = {"texto": texto, "nivel": Message(nivel, texto).level_tag}
    # json escribe las tildes escapadas: una cabecera solo admite ASCII con seguridad.
    return HttpResponse(status=204, headers={"HX-Trigger": json.dumps(eventos)})
