"""Lecturas de cuentas para las pantallas de administración. El permiso lo comprueba la vista."""
import unicodedata

from django.db.models import CharField, Q, Value
from django.db.models.functions import Concat

from cuentas.models import Usuario


def buscar_cuentas(texto="", estado=""):
    """Cuentas con ese fragmento en el nombre o el correo, y en ese estado. Sin ellos, todas."""
    # Con sus permisos, que el listado muestra: si no, habría una consulta por cuenta.
    cuentas = Usuario.objects.prefetch_related("user_permissions")
    if estado:
        cuentas = cuentas.filter(estado=estado)
    texto = unicodedata.normalize("NFC", " ".join(texto.split()))
    if not texto:
        return cuentas
    # Repetir el nombre al final permite buscar "rosa quispe" y también "quispe rosa".
    cuentas = cuentas.alias(
        nombre_completo=Concat(
            "first_name", Value(" "), "last_name", Value(" "), "first_name", output_field=CharField()
        )
    )
    return cuentas.filter(
        Q(nombre_completo__unaccent__icontains=texto) | Q(email__unaccent__icontains=texto)
    )
