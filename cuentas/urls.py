from django.contrib.auth.views import LogoutView
from django.urls import path

from cuentas import views, views_auditoria

urlpatterns = [
    path("entrar/", views.Entrar.as_view(), name="entrar"),
    # LogoutView solo acepta POST: un enlace o una imagen no pueden cerrar la sesión.
    path("salir/", LogoutView.as_view(), name="salir"),
    path("usuarios/", views.usuarios, name="usuarios"),
    path("usuarios/buscar/", views.buscar, name="usuarios_buscar"),
    path("usuarios/nuevo/", views.crear, name="usuario_nuevo"),
    path("usuarios/<int:cuenta_id>/", views.usuario, name="usuario"),
    path("usuarios/<int:cuenta_id>/editar/", views.editar, name="usuario_editar"),
    path("usuarios/<int:cuenta_id>/permisos/", views.permisos, name="usuario_permisos"),
    path("usuarios/<int:cuenta_id>/contrasena/", views.contrasena, name="usuario_contrasena"),
    path(
        "usuarios/<int:cuenta_id>/confirmar/<str:nombre>/",
        views.confirmar,
        name="usuario_confirmar",
    ),
    *[
        path(
            f"usuarios/<int:cuenta_id>/{nombre}/",
            views.operar,
            {"nombre": nombre},
            name=f"usuario_{nombre}",
        )
        for nombre in views.OPERACIONES
    ],
    path("auditoria/", views_auditoria.inicio, name="auditoria_inicio"),
    path("auditoria/<str:pestana>/", views_auditoria.listado, name="auditoria"),
    path(
        "auditoria/<str:pestana>/<int:registro_id>/",
        views_auditoria.detalle,
        name="auditoria_detalle",
    ),
]
