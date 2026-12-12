from urllib.parse import urlsplit

from django.contrib.auth.middleware import LoginRequiredMiddleware
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect
from django.utils.cache import patch_vary_headers

from config.ventanas import es_ventana


class SesionObligatoriaMiddleware(LoginRequiredMiddleware):
    """Exige sesión en toda vista, salvo las marcadas con @login_not_required.

    Django recuerda la dirección pedida para volver a ella después de entrar. Si la petición era un
    envío (POST), volver la abriría con GET, que esas rutas no aceptan; en ese caso se olvida.
    """

    def handle_no_permission(self, request, view_func):
        if es_ventana(request):
            # Se vuelve a la página donde estaba la persona, no a la ventana que intentó abrir.
            pagina = urlsplit(request.headers.get("HX-Current-URL", ""))
            pagina = pagina._replace(scheme="", netloc="", fragment="").geturl()
            return redirect_to_login(pagina or "/", self.get_login_url(view_func))
        if request.method not in ("GET", "HEAD"):
            return redirect(self.get_login_url(view_func))
        return super().handle_no_permission(request, view_func)


class HtmxMiddleware:
    """Lleva la página entera a donde apunte una redirección.

    El navegador la seguiría por su cuenta y HTMX metería el resultado, por ejemplo el inicio de
    sesión, dentro de la ventana.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        respuesta = self.get_response(request)
        # Página y ventana comparten dirección: el navegador no debe guardar una como si fuera la otra.
        patch_vary_headers(respuesta, ["HX-Request"])
        if es_ventana(request) and respuesta.status_code == 302:
            respuesta.status_code = 204
            respuesta["HX-Redirect"] = respuesta["Location"]
            del respuesta["Location"]
        return respuesta
