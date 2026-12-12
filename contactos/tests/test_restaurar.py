from unittest.mock import patch

from django.core.exceptions import PermissionDenied
from django.test import TestCase

from contactos import services
from contactos.models import AuditoriaContacto, Contacto
from contactos.tests.utiles import datos_de_contacto, fotos_en_memoria, guardar_contacto
from cuentas.tests.utiles import crear_admin, crear_usuario

IP = "198.51.100.9"


@fotos_en_memoria
class RestaurarTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()
        self.admin = crear_admin()
        self.contacto = services.crear_contacto(**datos_de_contacto(), usuario=self.usuario, ip=IP)
        self.original = services.estado_completo(self.contacto)
        services.eliminar_contacto(self.contacto.pk, usuario=self.admin, ip=IP)
        self.ruta = f"/contactos/{self.contacto.pk}/restaurar/"
        self.client.force_login(self.admin)

    def esta_vigente(self):
        return Contacto.objects.filter(pk=self.contacto.pk).exists()

    # --- Listado de eliminados ---

    def test_el_listado_solo_muestra_eliminados_y_quien_lo_hizo(self):
        guardar_contacto(self.usuario, nombres="Luis", apellidos="Paredes")
        pagina = self.client.get("/contactos/eliminados/")
        self.assertContains(pagina, "Quispe, Rosa")
        self.assertContains(pagina, "admin@example.com")
        self.assertContains(pagina, self.ruta)
        self.assertNotContains(pagina, "Paredes")

    def test_el_enlace_a_eliminados_solo_lo_ve_un_administrador(self):
        self.assertContains(self.client.get("/contactos/"), "/contactos/eliminados/")
        self.client.force_login(self.usuario)
        self.assertNotContains(self.client.get("/contactos/"), "/contactos/eliminados/")

    # --- Restauración ---

    def test_vuelve_con_todos_sus_datos_y_queda_en_el_historial(self):
        eliminado = services.estado_completo(Contacto.todos.get(pk=self.contacto.pk))
        pagina = self.client.get(self.ruta)
        self.assertContains(pagina, "Rosa Quispe")
        self.assertNotContains(pagina, "confirmar_repetido")
        self.assertFalse(self.esta_vigente())

        respuesta = self.client.post(self.ruta, follow=True)
        self.assertRedirects(respuesta, f"/contactos/{self.contacto.pk}/")
        contacto = Contacto.objects.get(pk=self.contacto.pk)
        self.assertEqual(services.estado_completo(contacto), self.original)
        self.assertEqual(contacto.updated_by, self.admin)
        self.assertContains(self.client.get("/contactos/"), "Quispe")
        registro = AuditoriaContacto.objects.get(accion="restaurar")
        self.assertEqual(
            (registro.datos_antes, registro.datos_despues), (eliminado, self.original)
        )
        self.assertEqual((registro.usuario, registro.ip), (self.admin, "127.0.0.1"))

    def test_no_se_restaura_si_otro_del_mismo_tipo_tiene_el_documento(self):
        otro = guardar_contacto(self.usuario, nombres="Luis", apellidos="Paredes")
        for respuesta in (
            self.client.get(self.ruta),
            self.client.post(self.ruta, {"confirmar_repetido": "dni:12345678"}),
        ):
            self.assertContains(respuesta, "Luis Paredes")
            self.assertContains(respuesta, "Para restaurarlo, antes elimina el otro contacto")
            self.assertNotContains(respuesta, "Restaurar</button>")
            self.assertFalse(self.esta_vigente())

        services.eliminar_contacto(otro.pk, usuario=self.admin, ip=IP)
        self.client.post(self.ruta)
        self.assertTrue(self.esta_vigente())

    def test_con_el_documento_en_otro_tipo_solo_se_restaura_si_se_confirma(self):
        guardar_contacto(self.usuario, nombres="Luis", apellidos="Paredes", tipo="proveedor")
        for respuesta in (
            self.client.get(self.ruta),
            self.client.post(self.ruta),
            self.client.post(self.ruta, {"confirmar_repetido": "dni:87654321"}),
        ):
            self.assertContains(respuesta, "Luis Paredes")
            self.assertContains(respuesta, 'value="dni:12345678"')
            self.assertContains(respuesta, "Confirmo que quiero restaurarlo")
            self.assertFalse(self.esta_vigente())

        self.client.post(self.ruta, {"confirmar_repetido": "dni:12345678"})
        self.assertTrue(self.esta_vigente())

    def test_entre_proveedores_advierte_si_un_ruc_contiene_su_dni(self):
        Contacto.todos.update(tipo="proveedor")
        guardar_contacto(
            self.usuario,
            tipo="proveedor",
            tipo_documento="ruc",
            numero_documento="10123456781",
            razon_social="Servicios S.A.C.",
        )
        self.assertContains(self.client.post(self.ruta), "Servicios S.A.C.")
        self.assertFalse(self.esta_vigente())

    def test_otro_eliminado_con_el_mismo_documento_no_advierte(self):
        otro = guardar_contacto(self.usuario)
        services.eliminar_contacto(otro.pk, usuario=self.admin, ip=IP)
        self.client.post(self.ruta)
        self.assertTrue(self.esta_vigente())

    def test_si_otra_persona_ya_lo_restauro_lo_indica(self):
        self.client.post(self.ruta)
        self.assertEqual(self.client.get(self.ruta).status_code, 404)
        respuesta = self.client.post(self.ruta, follow=True)
        self.assertContains(respuesta, "ya no está entre los eliminados")
        self.assertEqual(AuditoriaContacto.objects.filter(accion="restaurar").count(), 1)

    def test_si_falla_la_auditoria_no_se_restaura(self):
        with patch.object(AuditoriaContacto.objects, "create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.client.post(self.ruta)
        self.assertFalse(self.esta_vigente())

    def test_un_usuario_normal_no_puede(self):
        self.client.force_login(self.usuario)
        self.assertEqual(self.client.get("/contactos/eliminados/").status_code, 403)
        self.assertEqual(self.client.get(self.ruta).status_code, 403)
        self.assertEqual(self.client.post(self.ruta).status_code, 403)
        with self.assertRaises(PermissionDenied):
            services.restaurar_contacto(self.contacto.pk, usuario=self.usuario, ip=IP)
        self.assertFalse(self.esta_vigente())
