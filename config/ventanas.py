"""Una misma pantalla se abre como página completa o dentro de una ventana, según quién la pide.

HTMX marca sus peticiones con la cabecera HX-Request: es lo único que distingue un caso del otro. Los
permisos se comprueban antes, igual en ambos. Ver specs/003-rediseno-visual/contracts/ventanas.md.
"""
import json

from django.contrib import messages
from django.contrib.messages.storage.base import Message
from django.http import HttpResponse
from django.shortcuts import redirect, render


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
    eventos = {
        "ventana-cerrar": None,
        "vista-cambiada": None,
        "aviso": {"texto": texto, "nivel": Message(nivel, texto).level_tag},
    }
    # json escribe las tildes escapadas: una cabecera solo admite ASCII con seguridad.
    return HttpResponse(status=204, headers={"HX-Trigger": json.dumps(eventos)})
