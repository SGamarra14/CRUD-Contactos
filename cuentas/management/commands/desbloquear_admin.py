from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from cuentas import services
from cuentas.models import AuditoriaCuenta, Usuario


class Command(BaseCommand):
    help = "Desbloquea a un administrador cuando nadie más puede hacerlo desde el sistema."

    def add_arguments(self, parser):
        parser.add_argument("correo")

    def handle(self, *args, correo, **options):
        cuenta = Usuario.objects.filter(email=correo.strip().lower(), is_staff=True).first()
        if cuenta is None:
            raise CommandError("No existe un administrador con ese correo.")
        try:
            services.desbloquear(cuenta.pk, origen=AuditoriaCuenta.Origen.CONSOLA)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error
        self.stdout.write(self.style.SUCCESS("Administrador desbloqueado."))
