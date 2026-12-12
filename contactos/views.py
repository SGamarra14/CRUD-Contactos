from django.shortcuts import render


def listado(request):
    """Destino provisional después de entrar; se completa con la gestión de contactos."""
    return render(request, "contactos/listado.html")
