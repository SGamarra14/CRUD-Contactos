from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from cuentas import services
from cuentas.models import AuditoriaCuenta, Usuario


class Command(BaseCommand):
    help = "Crea el primer administrador con SEED_ADMIN_EMAIL y SEED_ADMIN_PASSWORD."

    def handle(self, *args, **options):
        correo = settings.SEED_ADMIN_EMAIL.strip().lower()
        contrasena = settings.SEED_ADMIN_PASSWORD
        if not correo or not contrasena:
            raise CommandError("Define SEED_ADMIN_EMAIL y SEED_ADMIN_PASSWORD en el entorno.")

        if Usuario.objects.filter(email=correo).exists():
            self.stdout.write("La cuenta de SEED_ADMIN_EMAIL ya existe. No se cambió nada.")
            return

        try:
            services.crear_cuenta(
                correo=correo,
                contrasena=contrasena,
                nombres="Administrador",
                apellidos="De Prueba",
                es_admin=True,
                origen=AuditoriaCuenta.Origen.CONSOLA,
            )
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error
        self.stdout.write(self.style.SUCCESS("Administrador de prueba creado."))
