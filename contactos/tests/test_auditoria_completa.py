from pathlib import PurePosixPath

from django.test import TestCase

from contactos import services
from contactos.models import AuditoriaContacto, Contacto
from contactos.tests.utiles import formulario_enviado, foto, fotos_en_memoria
from cuentas.tests.utiles import crear_admin


@fotos_en_memoria
class AuditoriaCompletaTests(TestCase):
    """Recorre la vida de un contacto desde las pantallas (SC-004)."""

    def setUp(self):
        self.admin = crear_admin()
        self.client.force_login(self.admin)

    def estado(self):
        contacto = Contacto.todos.first()
        return contacto and services.estado_completo(contacto)

    def test_cada_operacion_deja_un_registro_con_el_estado_anterior_y_el_posterior(self):
        def ruta(accion):
            return f"/contactos/{Contacto.todos.get().pk}/{accion}/"

        def foto_anterior():
            creacion = AuditoriaContacto.objects.get(accion="crear")
            return f"fotos/{PurePosixPath(creacion.datos_despues['foto']).stem}/borrar"

        operaciones = [
            ("crear", lambda: self.client.post("/contactos/cliente/nuevo/", formulario_enviado())),
            (
                "editar",
                lambda: self.client.post(
                    ruta("editar"), formulario_enviado(nombres="Ana", foto=foto())
                ),
            ),
            ("borrar_foto", lambda: self.client.post(ruta(foto_anterior()))),
            ("eliminar", lambda: self.client.post(ruta("eliminar"))),
            ("restaurar", lambda: self.client.post(ruta("restaurar"))),
        ]
        # Si se agrega una operación, debe incluirse aquí.
        self.assertEqual({a for a, _ in operaciones}, set(AuditoriaContacto.Accion.values))

        for cantidad, (accion, operar) in enumerate(operaciones, start=1):
            with self.subTest(accion=accion):
                antes = self.estado()
                self.assertEqual(operar().status_code, 302)
                self.assertEqual(AuditoriaContacto.objects.count(), cantidad)
                registro = AuditoriaContacto.objects.first()
                self.assertEqual(registro.accion, accion)
                self.assertEqual(registro.datos_antes, antes)
                self.assertEqual(registro.datos_despues, self.estado())
                self.assertEqual((registro.usuario, registro.ip), (self.admin, "127.0.0.1"))

    def test_lo_que_no_cambia_nada_no_deja_registro(self):
        self.client.post("/contactos/cliente/nuevo/", formulario_enviado())
        ruta = f"/contactos/{Contacto.objects.get().pk}/"
        for accion in ("", "editar/", "eliminar/", "historial/"):
            self.assertEqual(self.client.get(ruta + accion).status_code, 200)
        self.client.post(f"{ruta}editar/", formulario_enviado(nombres=""))
        self.client.post("/contactos/cliente/nuevo/", formulario_enviado())
        self.assertEqual(AuditoriaContacto.objects.count(), 1)
