from django.urls import path

from contactos import views

app_name = "contactos"

urlpatterns = [
    path("", views.listado, name="listado"),
    path("nuevo/", views.crear, name="crear"),
    path("<int:contacto_id>/", views.ficha, name="ficha"),
]
