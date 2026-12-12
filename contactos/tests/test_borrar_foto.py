from pathlib import PurePosixPath
from unittest.mock import patch

from django.core.exceptions import PermissionDenied
from django.core.files.storage import default_storage

from contactos import services
from contactos.models import AuditoriaContacto, Contacto
from contactos.tests.test_fotos_historial import IP, ConFotoReemplazada
from contactos.tests.utiles import fotos_en_memoria


@fotos_en_memoria
class BorrarFotoTests(ConFotoReemplazada):
    def borrar(self, archivo):
        return self.client.post(f"{self.ruta(archivo)}borrar/", follow=True)

    def assertNadaSeBorro(self):
        self.assertTrue(default_storage.exists(self.anterior))
        self.assertTrue(default_storage.exists(self.actual))
        self.assertFalse(AuditoriaContacto.objects.filter(accion="borrar_foto").exists())

    def test_pide_confirmacion_antes_de_borrar(self):
        confirmar = f"{self.ruta(self.anterior)}borrar/"
        self.assertContains(self.client.get(self.historial), confirmar)
        self.assertContains(self.client.get(confirmar), "No se puede deshacer")
        self.assertNadaSeBorro()

    def test_borra_el_archivo_lo_registra_y_el_historial_lo_indica(self):
        antes = services.estado_completo(Contacto.objects.get())
        pagina = self.borrar(self.anterior)
        self.assertRedirects(pagina, self.historial)
        self.assertFalse(default_storage.exists(self.anterior))
        self.assertTrue(default_storage.exists(self.actual))

        # Aparece así donde era la foto nueva (al crear) y donde era la anterior (al editar).
        self.assertContains(pagina, "<td>Foto borrada definitivamente</td>", count=2, html=True)
        self.assertNotContains(pagina, self.ruta(self.anterior))
        self.assertContains(pagina, "Borrar foto anterior")
        self.assertEqual(self.client.get(self.ruta(self.anterior)).status_code, 404)

        registro = AuditoriaContacto.objects.get(accion="borrar_foto")
        self.assertEqual((registro.usuario, registro.ip), (self.admin, "127.0.0.1"))
        self.assertEqual(registro.foto_borrada, self.anterior)
        self.assertEqual((registro.datos_antes, registro.datos_despues), (antes, antes))

    def test_la_foto_actual_no_se_puede_borrar(self):
        self.assertNotContains(self.client.get(self.historial), f"{self.ruta(self.actual)}borrar/")
        self.assertEqual(self.client.get(f"{self.ruta(self.actual)}borrar/").status_code, 404)
        self.assertContains(self.borrar(self.actual), "No se hizo ningún cambio")
        self.assertNadaSeBorro()

    def test_de_un_contacto_eliminado_solo_se_borran_las_anteriores(self):
        services.eliminar_contacto(self.contacto.pk, usuario=self.admin, ip=IP)
        self.assertContains(self.borrar(self.actual), "No se hizo ningún cambio")
        self.assertNadaSeBorro()
        self.borrar(self.anterior)
        self.assertFalse(default_storage.exists(self.anterior))
        services.restaurar_contacto(self.contacto.pk, usuario=self.admin, ip=IP)
        self.assertEqual(self.client.get(f"/contactos/{self.contacto.pk}/foto/").status_code, 200)

    def test_borrarla_dos_veces_registra_una_sola(self):
        self.borrar(self.anterior)
        self.assertContains(self.borrar(self.anterior), "ya se borró")
        self.assertEqual(AuditoriaContacto.objects.filter(accion="borrar_foto").count(), 1)

    def test_si_falla_el_registro_no_se_borra(self):
        with patch.object(AuditoriaContacto.objects, "create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.borrar(self.anterior)
        self.assertNadaSeBorro()

    def test_si_falla_el_borrado_no_queda_registro(self):
        with patch.object(default_storage, "delete", side_effect=OSError):
            with self.assertRaises(OSError):
                self.borrar(self.anterior)
        self.assertNadaSeBorro()

    def test_un_usuario_normal_no_puede(self):
        self.client.force_login(self.usuario)
        self.assertEqual(self.client.get(f"{self.ruta(self.anterior)}borrar/").status_code, 403)
        self.assertEqual(self.borrar(self.anterior).status_code, 403)
        with self.assertRaises(PermissionDenied):
            services.borrar_foto_anterior(
                self.contacto.pk, PurePosixPath(self.anterior).stem, usuario=self.usuario, ip=IP
            )
        self.assertNadaSeBorro()
