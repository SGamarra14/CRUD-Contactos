from django.test import TestCase

from contactos import services
from contactos.models import AuditoriaContacto
from contactos.tests.utiles import datos_de_contacto, fotos_en_memoria
from cuentas.tests.utiles import crear_admin, crear_usuario

LISTADO = "/admin/contactos/auditoriacontacto/"


@fotos_en_memoria
class AdminAuditoriaContactoTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()
        self.admin = crear_admin()
        self.contacto = services.crear_contacto(
            **datos_de_contacto(), usuario=self.usuario, ip="198.51.100.9"
        )
        self.registro = AuditoriaContacto.objects.get()
        self.ficha = f"{LISTADO}{self.registro.pk}/change/"
        self.client.force_login(self.admin)

    def test_muestra_los_cambios_de_todos_los_contactos_incluso_eliminados(self):
        services.eliminar_contacto(self.contacto.pk, usuario=self.admin, ip="203.0.113.5")
        pagina = self.client.get(LISTADO)
        historial = f"/contactos/{self.contacto.pk}/historial/"
        for texto in ("Crear", "Eliminar", "Rosa Quispe", "usuario@example.com", historial):
            with self.subTest(texto=texto):
                self.assertContains(pagina, texto)
        self.assertEqual(pagina.context["cl"].result_count, 2)
        self.assertContains(self.client.get(self.ficha), "198.51.100.9")

    def test_no_se_puede_agregar_editar_ni_borrar(self):
        antes = AuditoriaContacto.objects.values().get()
        for ruta in (f"{LISTADO}add/", self.ficha, f"{LISTADO}{self.registro.pk}/delete/"):
            with self.subTest(ruta=ruta):
                datos = {"accion": "editar", "post": "yes"}
                self.assertEqual(self.client.post(ruta, datos).status_code, 403)
        datos = {"action": "delete_selected", "_selected_action": self.registro.pk, "post": "yes"}
        self.client.post(LISTADO, datos)
        self.assertEqual(AuditoriaContacto.objects.values().get(), antes)

    def test_los_contactos_no_se_gestionan_desde_el_admin(self):
        self.assertEqual(self.client.get("/admin/contactos/contacto/").status_code, 404)

    def test_un_usuario_normal_no_puede_verla(self):
        self.client.force_login(self.usuario)
        for ruta in (LISTADO, self.ficha):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(ruta).status_code, 403)
