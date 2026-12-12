from django.urls import path

from contactos import views

app_name = "contactos"

urlpatterns = [
    path("", views.listado, name="listado"),
    path("buscar/", views.buscar, name="buscar"),
    path("eliminados/", views.eliminados, name="eliminados"),
    path("nuevo/", views.crear, name="crear"),
    path("comprobar-documento/", views.comprobar_documento, name="comprobar_documento"),
    path("<int:contacto_id>/", views.ficha, name="ficha"),
    path("<int:contacto_id>/foto/", views.foto, name="foto"),
    path("<int:contacto_id>/editar/", views.editar, name="editar"),
    path("<int:contacto_id>/eliminar/", views.eliminar, name="eliminar"),
    path("<int:contacto_id>/historial/", views.historial, name="historial"),
    path(
        "<int:contacto_id>/fotos/<uuid:foto_id>/",
        views.foto_del_historial,
        name="foto_del_historial",
    ),
    path(
        "<int:contacto_id>/fotos/<uuid:foto_id>/borrar/", views.borrar_foto, name="borrar_foto"
    ),
    path("<int:contacto_id>/restaurar/", views.restaurar, name="restaurar"),
]
