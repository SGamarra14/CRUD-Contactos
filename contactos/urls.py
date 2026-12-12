from django.urls import path

from contactos import views

app_name = "contactos"

urlpatterns = [
    path("", views.listado, name="listado"),
]
