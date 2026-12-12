from django.contrib.auth.middleware import LoginRequiredMiddleware
from django.shortcuts import redirect


class SesionObligatoriaMiddleware(LoginRequiredMiddleware):
    """Exige sesión en toda vista, salvo las marcadas con @login_not_required.

    Django recuerda la dirección pedida para volver a ella después de entrar. Si la petición era un
    envío (POST), volver la abriría con GET, que esas rutas no aceptan; en ese caso se olvida.
    """

    def handle_no_permission(self, request, view_func):
        if request.method not in ("GET", "HEAD"):
            return redirect(self.get_login_url(view_func))
        return super().handle_no_permission(request, view_func)
