from django.contrib.auth.views import LoginView

from cuentas.forms import FormularioEntrar


class Entrar(LoginView):
    """Única página sin sesión. Django ya comprueba que `next` apunte a este mismo sitio."""

    template_name = "cuentas/entrar.html"
    authentication_form = FormularioEntrar
    redirect_authenticated_user = True
