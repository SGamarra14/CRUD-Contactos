from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from contactos.models import AuditoriaContacto
from contactos.tests.utiles import guardar_contacto
from cuentas.tests.utiles import crear_usuario


class AuditoriaContactoTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()
        self.contacto = guardar_contacto(self.usuario)

    def registrar(self, **cambios):
        datos = {
            "contacto": self.contacto,
            "usuario": self.usuario,
            "accion": "editar",
            "datos_antes": {"nombres": "Rosa"},
            "datos_despues": {"nombres": "Rosa María"},
            "ip": "203.0.113.5",
        }
        return AuditoriaContacto.objects.create(**{**datos, **cambios})

    def assertRechazado(self, restriccion, **cambios):
        with self.assertRaisesMessage(IntegrityError, restriccion), transaction.atomic():
            self.registrar(**cambios)

    def test_la_base_impide_modificar_y_borrar(self):
        registro = self.registrar()
        consulta = AuditoriaContacto.objects.filter(pk=registro.pk)
        with self.assertRaisesMessage(IntegrityError, "no se puede modificar"):
            with transaction.atomic():
                consulta.update(ip="198.51.100.9")
        with self.assertRaisesMessage(IntegrityError, "no se puede modificar ni borrar"):
            with transaction.atomic():
                consulta.delete()
        self.assertEqual(consulta.get().ip, "203.0.113.5")

    def test_rechaza_una_accion_desconocida(self):
        self.assertRechazado("auditoriacontacto_accion_valida", accion="otra")

    def test_el_estado_anterior_falta_solo_al_crear(self):
        self.assertRechazado("auditoriacontacto_antes_salvo_al_crear", datos_antes=None)
        self.assertRechazado("auditoriacontacto_antes_salvo_al_crear", accion="crear")
        self.registrar(accion="crear", datos_antes=None)

    def test_la_foto_borrada_se_indica_solo_al_borrarla(self):
        self.assertRechazado("auditoriacontacto_foto_solo_al_borrarla", foto_borrada="a.jpg")
        self.assertRechazado("auditoriacontacto_foto_solo_al_borrarla", accion="borrar_foto")
        self.registrar(accion="borrar_foto", foto_borrada="a.jpg")

    def test_un_contacto_con_historial_no_se_puede_borrar_fisicamente(self):
        self.registrar()
        with self.assertRaises(ProtectedError):
            self.contacto.delete()
