from django.urls import path, register_converter

from contactos import views
from contactos.validadores import Tipo


class ConversorDeTipo:
    """El tablero en la dirección. Cualquier otro valor no coincide con la ruta: responde 404."""

    regex = "|".join(Tipo.values)

    def to_python(self, valor):
        return Tipo(valor)

    def to_url(self, tipo):
        return str(tipo)


register_converter(ConversorDeTipo, "tipo")

app_name = "contactos"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("<tipo:tipo>/", views.tablero, name="tablero"),
    path("<tipo:tipo>/buscar/", views.buscar, name="buscar"),
    path("<tipo:tipo>/nuevo/", views.crear, name="crear"),
    path("eliminados/", views.eliminados, name="eliminados"),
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
