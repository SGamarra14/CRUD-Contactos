from django.contrib.auth.views import LogoutView
from django.urls import path

from cuentas import views

urlpatterns = [
    path("entrar/", views.Entrar.as_view(), name="entrar"),
    # LogoutView solo acepta POST: un enlace o una imagen no pueden cerrar la sesión.
    path("salir/", LogoutView.as_view(), name="salir"),
    path("usuarios/<int:cuenta_id>/permisos/", views.permisos, name="usuario_permisos"),
]
