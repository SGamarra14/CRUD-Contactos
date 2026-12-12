from pathlib import PurePosixPath
from uuid import uuid4

from django.core.files.storage import default_storage
from django.test import TestCase

from contactos import services
from contactos.models import Contacto
from contactos.tests.utiles import (
    bytes_de_imagen,
    crear_editor,
    datos_de_contacto,
    foto,
    fotos_en_memoria,
)
from cuentas.tests.utiles import crear_admin

IP = "198.51.100.9"


class ConFotoReemplazada(TestCase):
    """Un contacto cuya primera foto, JPG, se reemplazó por otra, PNG."""

    def setUp(self):
        self.usuario = crear_editor()
        self.admin = crear_admin()
        self.contacto = services.crear_contacto(**datos_de_contacto(), usuario=self.usuario, ip=IP)
        self.anterior = self.contacto.foto.name
        self.editar(foto=foto(bytes_de_imagen("PNG")))
        self.actual = Contacto.objects.get().foto.name
        self.historial = f"/contactos/{self.contacto.pk}/historial/"
        self.client.force_login(self.admin)

    def editar(self, **cambios):
        datos = datos_de_contacto(**{"foto": None, **cambios})
        services.editar_contacto(self.contacto.pk, **datos, usuario=self.usuario, ip=IP)

    def ruta(self, archivo, contacto=None):
        pk = (contacto or self.contacto).pk
        return f"/contactos/{pk}/fotos/{PurePosixPath(archivo).stem}/"


@fotos_en_memoria
class VerFotosTests(ConFotoReemplazada):
    def test_el_cambio_de_foto_muestra_la_anterior_y_la_nueva(self):
        self.editar(nombres="Ana")
        pagina = self.client.get(self.historial)
        sin_cambio, reemplazo, creacion = pagina.context["entradas"]
        self.assertFalse(sin_cambio["cambio_la_foto"])
        self.assertEqual(reemplazo["foto_antes"].ruta, self.anterior)
        self.assertEqual(reemplazo["foto_despues"].ruta, self.actual)
        self.assertIsNone(creacion["foto_antes"])
        self.assertContains(pagina, f'src="{self.ruta(self.anterior)}"', count=2)
        self.assertContains(pagina, f'src="{self.ruta(self.actual)}"', count=1)
        self.assertContains(pagina, "Sin cambios", count=1)

    def test_entrega_cada_foto_con_su_tipo_y_sin_copias_en_el_equipo(self):
        for archivo, mime in ((self.anterior, "image/jpeg"), (self.actual, "image/png")):
            with self.subTest(mime=mime):
                respuesta = self.client.get(self.ruta(archivo))
                self.assertEqual(respuesta["Content-Type"], mime)
                self.assertEqual(respuesta["Cache-Control"], "private, no-store")
                self.assertTrue(respuesta.getvalue())

    def test_siguen_visibles_si_el_contacto_se_elimina(self):
        services.eliminar_contacto(self.contacto.pk, usuario=self.admin, ip=IP)
        self.assertEqual(self.client.get(self.ruta(self.anterior)).status_code, 200)

    def test_solo_entrega_fotos_del_historial_de_ese_contacto(self):
        otro = services.crear_contacto(
            **datos_de_contacto(dni="87654321"), usuario=self.usuario, ip=IP
        )
        for ruta in (self.ruta(self.anterior, otro), self.ruta(str(uuid4()))):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(ruta).status_code, 404)

    def test_un_usuario_normal_no_puede_verlas(self):
        self.client.force_login(self.usuario)
        self.assertEqual(self.client.get(self.ruta(self.anterior)).status_code, 403)

    def test_si_falta_el_archivo_responde_404_y_no_un_error(self):
        default_storage.delete(self.anterior)
        default_storage.delete(self.actual)
        self.assertEqual(self.client.get(self.ruta(self.anterior)).status_code, 404)
        self.assertEqual(self.client.get(f"/contactos/{self.contacto.pk}/foto/").status_code, 404)
        self.assertEqual(self.client.get(self.historial).status_code, 200)
