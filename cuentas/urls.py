from django.contrib.auth.views import LogoutView
from django.urls import path

from cuentas.views import Entrar

urlpatterns = [
    path("entrar/", Entrar.as_view(), name="entrar"),
    # LogoutView solo acepta POST: un enlace o una imagen no pueden cerrar la sesión.
    path("salir/", LogoutView.as_view(), name="salir"),
]
