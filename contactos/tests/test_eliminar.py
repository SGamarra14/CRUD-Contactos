from unittest.mock import patch

from django.core.exceptions import PermissionDenied
from django.core.files.storage import default_storage
from django.test import TestCase

from contactos import services
from contactos.models import AuditoriaContacto, Contacto
from contactos.tests.utiles import (
    crear_editor,
    datos_de_contacto,
    formulario_enviado,
    fotos_en_memoria,
)
from cuentas.tests.utiles import crear_admin


@fotos_en_memoria
class EliminarTests(TestCase):
    def setUp(self):
        self.usuario = crear_editor()
        self.admin = crear_admin()
        self.contacto = services.crear_contacto(
            **datos_de_contacto(), usuario=self.usuario, ip="198.51.100.9"
        )
        self.ficha = f"/contactos/{self.contacto.pk}/"
        self.ruta = f"{self.ficha}eliminar/"

    def eliminar(self):
        self.client.force_login(self.admin)
        return self.client.post(self.ruta)

    def test_un_usuario_no_puede_ni_ve_el_boton(self):
        self.client.force_login(self.usuario)
        self.assertNotContains(self.client.get(self.ficha), self.ruta)
        self.assertEqual(self.client.get(self.ruta).status_code, 403)
        self.assertEqual(self.client.post(self.ruta).status_code, 403)
        with self.assertRaises(PermissionDenied):
            services.eliminar_contacto(self.contacto.pk, usuario=self.usuario, ip="198.51.100.9")
        self.assertTrue(Contacto.objects.filter(pk=self.contacto.pk).exists())

    def test_se_pide_confirmacion_antes_de_eliminar(self):
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(self.ficha), self.ruta)
        self.assertContains(self.client.get(self.ruta), "¿Eliminar a")
        self.assertTrue(Contacto.objects.filter(pk=self.contacto.pk).exists())

    def test_sale_del_listado_y_de_su_ficha_para_todos(self):
        self.assertRedirects(self.eliminar(), "/contactos/", fetch_redirect_response=False)
        for cuenta in (self.admin, self.usuario):
            with self.subTest(cuenta=cuenta.email):
                self.client.force_login(cuenta)
                self.assertNotContains(self.client.get("/contactos/cliente/"), "Quispe")
                self.assertEqual(self.client.get(self.ficha).status_code, 404)

    def test_conserva_los_datos_y_queda_en_la_auditoria(self):
        antes = services.estado_completo(self.contacto)
        self.eliminar()
        contacto = Contacto.todos.get(pk=self.contacto.pk)
        despues = services.estado_completo(contacto)
        self.assertIsNotNone(despues["deleted_at"])
        self.assertEqual({**despues, "deleted_at": None}, antes)
        self.assertEqual(contacto.updated_by, self.admin)
        self.assertTrue(default_storage.exists(contacto.foto.name))
        registro = AuditoriaContacto.objects.get(accion="eliminar")
        self.assertEqual((registro.datos_antes, registro.datos_despues), (antes, despues))
        self.assertEqual(registro.usuario, self.admin)

    def test_su_dni_se_puede_volver_a_usar(self):
        self.eliminar()
        self.client.post("/contactos/nuevo/", formulario_enviado())
        self.assertEqual(Contacto.objects.count(), 1)

    def test_eliminarlo_dos_veces_avisa_y_registra_una_sola(self):
        self.eliminar()
        self.eliminar()
        self.assertContains(self.client.get("/contactos/cliente/"), "ya no está disponible")
        self.assertEqual(AuditoriaContacto.objects.filter(accion="eliminar").count(), 1)

    def test_si_falla_la_auditoria_no_se_elimina(self):
        with patch.object(AuditoriaContacto.objects, "create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.eliminar()
        self.assertTrue(Contacto.objects.filter(pk=self.contacto.pk).exists())
