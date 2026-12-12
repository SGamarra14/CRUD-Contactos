from django.contrib.sessions.models import Session
from django.test import Client, TestCase

from cuentas import services
from cuentas.models import Usuario
from cuentas.tests.utiles import crear_usuario


class CerrarSesionesTests(TestCase):
    def setUp(self):
        self.rosa = crear_usuario("rosa@example.com")
        self.luis = crear_usuario("luis@example.com")

    def abrir_sesion(self, usuario):
        cliente = Client()
        cliente.force_login(usuario)
        return cliente.session.session_key

    def test_cierra_todas_las_de_la_cuenta_y_ninguna_ajena(self):
        self.abrir_sesion(self.rosa)
        self.abrir_sesion(self.rosa)
        ajena = self.abrir_sesion(self.luis)
        services.cerrar_sesiones(self.rosa)
        self.assertEqual([s.pk for s in Session.objects.all()], [ajena])

    def test_una_sesion_cerrada_no_revive_al_reactivar_la_cuenta(self):
        sesion = self.abrir_sesion(self.rosa)
        self.rosa.estado = Usuario.Estado.INACTIVO
        self.rosa.save()
        services.cerrar_sesiones(self.rosa)
        self.rosa.estado = Usuario.Estado.ACTIVO
        self.rosa.save()
        self.assertFalse(Session.objects.filter(pk=sesion).exists())
