from django.contrib.admin.apps import AdminConfig


class ConfiguracionAdmin(AdminConfig):
    """Reemplaza el sitio de administración de Django por el del proyecto."""

    default_site = "cuentas.sitio_admin.SitioAdmin"
