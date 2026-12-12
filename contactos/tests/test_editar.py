from unittest.mock import patch

from django.core.files.storage import default_storage
from django.test import TestCase
from django.utils import timezone

from contactos import services
from contactos.models import AuditoriaContacto, Contacto
from contactos.tests.utiles import (
    datos_de_contacto,
    filas,
    formulario_enviado,
    foto,
    fotos_en_memoria,
    fotos_guardadas,
    guardar_contacto,
)
from cuentas.tests.utiles import crear_admin, crear_usuario


@fotos_en_memoria
class EditarTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()
        self.admin = crear_admin()
        self.client.force_login(self.usuario)
        self.contacto = services.crear_contacto(
            **datos_de_contacto(), usuario=self.admin, ip="198.51.100.9"
        )
        self.ruta = f"/contactos/{self.contacto.pk}/editar/"
        self.antes = services.estado_completo(self.contacto)

    def enviar(self, **cambios):
        """Como la pantalla de un usuario normal: sin DNI ni foto nueva."""
        base = {"foto": None, "dni": None}
        return self.client.post(self.ruta, formulario_enviado(**{**base, **cambios}))

    def estado(self):
        return services.estado_completo(Contacto.todos.get(pk=self.contacto.pk))

    def assertNadaCambio(self):
        self.assertEqual(self.estado(), self.antes)
        self.assertFalse(AuditoriaContacto.objects.filter(accion="editar").exists())

    def test_guarda_los_cambios_y_registra_el_antes_y_el_despues(self):
        respuesta = self.enviar(
            nombres="Rosa María",
            **filas("telefonos", {"numero": "01 4567890", "tipo": "fijo"}),
            **filas("correos", {"email": "rosa@example.com"}, {"email": "nueva@example.com"}),
        )
        self.assertRedirects(respuesta, f"/contactos/{self.contacto.pk}/")
        estado = self.estado()
        self.assertEqual(estado["nombres"], "Rosa María")
        self.assertEqual(estado["telefonos"], [{"numero": "+5114567890", "pais": "PE", "tipo": "fijo"}])
        self.assertEqual(estado["correos"], ["rosa@example.com", "nueva@example.com"])
        registro = AuditoriaContacto.objects.get(accion="editar")
        self.assertEqual((registro.datos_antes, registro.datos_despues), (self.antes, estado))
        self.assertEqual(registro.usuario, self.usuario)
        self.contacto.refresh_from_db()
        self.assertEqual(self.contacto.updated_by, self.usuario)
        self.assertEqual(self.contacto.created_by, self.admin)

    def test_el_formulario_muestra_los_datos_actuales(self):
        pagina = self.client.get(self.ruta)
        self.assertContains(pagina, 'value="Rosa"')
        self.assertContains(pagina, 'value="+51987654321"')
        self.assertContains(pagina, 'value="rosa@example.com"')

    # --- DNI y tipo ---

    def test_un_usuario_ve_el_dni_pero_no_puede_cambiarlo(self):
        pagina = self.client.get(self.ruta)
        self.assertContains(pagina, "12345678")
        self.assertNotContains(pagina, 'name="dni"')

    def test_un_usuario_que_lo_envia_a_mano_es_rechazado_y_nada_cambia(self):
        respuesta = self.enviar(nombres="Otra", dni="87654321")
        self.assertEqual(respuesta.status_code, 403)
        self.assertNadaCambio()

    def test_un_administrador_puede_corregirlo(self):
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(self.ruta), 'name="dni"')
        self.enviar(dni="01234567")
        registro = AuditoriaContacto.objects.get(accion="editar")
        self.assertEqual(registro.datos_antes["dni"], "12345678")
        self.assertEqual(registro.datos_despues["dni"], "01234567")

    def test_un_administrador_debe_confirmar_si_lo_cambia_por_uno_repetido(self):
        guardar_contacto(
            self.usuario, apellidos="Paredes", tipo="proveedor", dni="87654321"
        )
        self.client.force_login(self.admin)
        self.assertContains(self.enviar(dni="87654321"), "Paredes")
        self.assertNadaCambio()
        self.enviar(dni="87654321", confirmar_repetido="87654321")
        self.assertEqual(self.estado()["dni"], "87654321")

    def test_un_administrador_no_puede_cambiarlo_por_el_de_otro_del_mismo_tipo(self):
        guardar_contacto(self.usuario, apellidos="Paredes", dni="87654321")
        self.client.force_login(self.admin)
        respuesta = self.enviar(dni="87654321", confirmar_repetido="87654321")
        self.assertContains(respuesta, "ya lo tiene otro contacto del mismo tipo")
        self.assertContains(respuesta, "Paredes")
        self.assertNadaCambio()

    def test_no_se_puede_cambiar_el_tipo_si_otro_de_ese_tipo_tiene_el_dni(self):
        guardar_contacto(self.usuario, apellidos="Paredes", tipo="proveedor")
        for tipo in ("proveedor", "ambos"):
            with self.subTest(tipo=tipo):
                self.assertContains(self.enviar(tipo=tipo), "Paredes")
                self.assertNadaCambio()

    def test_editar_sin_cambiar_un_dni_repetido_no_pide_confirmar(self):
        guardar_contacto(self.usuario, tipo="proveedor")
        self.assertEqual(self.enviar(nombres="Ana").status_code, 302)

    # --- Teléfonos y correos ---

    def test_no_se_puede_quitar_el_ultimo_telefono_ni_el_ultimo_correo(self):
        self.assertContains(
            self.enviar(**{"telefonos-INITIAL_FORMS": 1, "telefonos-0-DELETE": "on"}),
            "Agrega al menos un teléfono.",
        )
        self.assertContains(
            self.enviar(**{"correos-INITIAL_FORMS": 1, "correos-0-DELETE": "on"}),
            "Agrega al menos un correo.",
        )
        self.assertNadaCambio()

    def test_se_pueden_intercambiar_dos_numeros(self):
        uno, dos = {"numero": "987654321"}, {"numero": "912345678"}
        self.enviar(**filas("telefonos", {**uno, "tipo": "movil"}, {**dos, "tipo": "fijo"}))
        respuesta = self.enviar(
            **filas("telefonos", {**dos, "tipo": "movil"}, {**uno, "tipo": "fijo"})
        )
        self.assertEqual(respuesta.status_code, 302)
        tipos = {t["numero"]: t["tipo"] for t in self.estado()["telefonos"]}
        self.assertEqual(tipos, {"+51987654321": "fijo", "+51912345678": "movil"})

    def test_un_telefono_invalido_deja_todo_como_estaba(self):
        self.enviar(
            nombres="Otra",
            **filas(
                "telefonos",
                {"numero": "912345678", "tipo": "movil"},
                {"numero": "999", "tipo": "movil"},
            ),
        )
        self.assertNadaCambio()

    def test_si_falla_la_auditoria_no_cambia_nada(self):
        fotos = fotos_guardadas()
        with patch.object(AuditoriaContacto.objects, "create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.enviar(nombres="Otra", foto=foto())
        self.assertNadaCambio()
        self.assertEqual(fotos_guardadas(), fotos)

    # --- Foto ---

    def test_sin_elegir_otra_se_conserva_la_foto(self):
        self.enviar(nombres="Ana")
        self.assertEqual(self.estado()["foto"], self.antes["foto"])

    def test_al_reemplazarla_la_anterior_no_se_borra(self):
        self.enviar(foto=foto())
        self.assertNotEqual(self.estado()["foto"], self.antes["foto"])
        self.assertTrue(default_storage.exists(self.antes["foto"]))

    # --- Contacto eliminado ---

    def test_si_otra_persona_lo_elimino_se_avisa_y_no_se_guarda(self):
        Contacto.objects.update(deleted_at=timezone.now())
        self.antes = self.estado()
        respuesta = self.enviar(nombres="Otra")
        self.assertRedirects(respuesta, "/contactos/", fetch_redirect_response=False)
        self.assertContains(self.client.get("/contactos/"), "ya no está disponible")
        self.assertEqual(self.client.get(self.ruta).status_code, 404)
        self.assertNadaCambio()
