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
        """Como la pantalla de un usuario normal: sin documento ni foto nueva."""
        base = {"foto": None, "tipo_documento": None, "numero_documento": None}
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

    # --- Documento ---

    def test_un_usuario_ve_el_documento_pero_no_puede_cambiarlo(self):
        pagina = self.client.get(self.ruta)
        self.assertContains(pagina, "DNI 12345678")
        self.assertNotContains(pagina, 'name="numero_documento"')

    def test_un_usuario_que_lo_envia_a_mano_es_rechazado_y_nada_cambia(self):
        for cambios in (
            {"numero_documento": "87654321"},
            {"tipo_documento": "ce", "numero_documento": "001234567"},
        ):
            with self.subTest(cambios):
                respuesta = self.enviar(nombres="Otra", **cambios)
                self.assertEqual(respuesta.status_code, 403)
                self.assertNadaCambio()

    def test_un_administrador_puede_corregirlo(self):
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(self.ruta), 'name="numero_documento"')
        self.enviar(tipo_documento="ce", numero_documento="001234567")
        registro = AuditoriaContacto.objects.get(accion="editar")
        self.assertEqual(registro.datos_antes["numero_documento"], "12345678")
        self.assertEqual(registro.datos_despues["numero_documento"], "001234567")

    def test_un_administrador_debe_confirmar_si_lo_cambia_por_uno_repetido(self):
        guardar_contacto(
            self.usuario, apellidos="Paredes", tipo="proveedor", numero_documento="87654321"
        )
        self.client.force_login(self.admin)
        cambio = {"tipo_documento": "dni", "numero_documento": "87654321"}
        self.assertContains(self.enviar(**cambio), "Paredes")
        self.assertNadaCambio()
        self.enviar(**cambio, confirmar_repetido="dni:87654321")
        self.assertEqual(self.estado()["numero_documento"], "87654321")

    def test_un_administrador_no_puede_cambiarlo_por_el_de_otro_del_mismo_tipo(self):
        guardar_contacto(self.usuario, apellidos="Paredes", numero_documento="87654321")
        self.client.force_login(self.admin)
        respuesta = self.enviar(
            tipo_documento="dni",
            numero_documento="87654321",
            confirmar_repetido="dni:87654321",
        )
        self.assertContains(respuesta, "ya lo tiene otro contacto del mismo tipo")
        self.assertContains(respuesta, "Paredes")
        self.assertNadaCambio()

    def test_no_se_puede_cambiar_el_tipo_si_otro_de_ese_tipo_tiene_el_documento(self):
        guardar_contacto(self.usuario, apellidos="Paredes", tipo="proveedor")
        for tipo in ("proveedor", "ambos"):
            with self.subTest(tipo=tipo):
                self.assertContains(self.enviar(tipo=tipo), "Paredes")
                self.assertNadaCambio()

    def test_editar_sin_cambiar_un_documento_repetido_no_pide_confirmar(self):
        guardar_contacto(self.usuario, tipo="proveedor")
        self.assertEqual(self.enviar(nombres="Ana").status_code, 302)

    # --- RUC y tipo de contacto ---

    def test_al_pasar_a_proveedor_advierte_si_el_ruc_de_otro_contiene_su_dni(self):
        guardar_contacto(
            self.usuario,
            tipo="proveedor",
            tipo_documento="ruc",
            numero_documento="10123456781",
            razon_social="Servicios S.A.C.",
        )
        self.assertContains(self.enviar(tipo="proveedor"), 'value="dni:12345678"')
        self.assertNadaCambio()
        self.enviar(tipo="proveedor", confirmar_repetido="dni:12345678")
        self.assertEqual(self.estado()["tipo"], "proveedor")

    def volver_proveedor_con_ruc(self):
        Contacto.objects.filter(pk=self.contacto.pk).update(
            tipo="proveedor",
            tipo_documento="ruc",
            numero_documento="20123456786",
            razon_social="Servicios S.A.C.",
        )
        self.antes = self.estado()

    def test_un_proveedor_con_ruc_no_puede_pasar_a_cliente_o_ambos(self):
        self.volver_proveedor_con_ruc()
        for tipo in ("cliente", "ambos"):
            with self.subTest(tipo=tipo):
                respuesta = self.enviar(tipo=tipo, razon_social="Servicios S.A.C.")
                self.assertContains(respuesta, "El RUC solo se acepta para proveedores")
                self.assertNadaCambio()

    def test_un_usuario_puede_corregir_la_razon_social(self):
        self.volver_proveedor_con_ruc()
        self.assertContains(self.client.get(self.ruta), 'value="Servicios S.A.C."')
        self.enviar(tipo="proveedor", razon_social="Servicios 3 Hermanos S.A.C.")
        self.assertEqual(self.estado()["razon_social"], "Servicios 3 Hermanos S.A.C.")

    def test_al_cambiar_el_ruc_por_otro_documento_se_quita_la_razon_social(self):
        self.volver_proveedor_con_ruc()
        self.client.force_login(self.admin)
        self.enviar(
            tipo="ambos",
            tipo_documento="dni",
            numero_documento="12345678",
            razon_social="Servicios S.A.C.",
        )
        registro = AuditoriaContacto.objects.get(accion="editar")
        self.assertEqual(registro.datos_antes["razon_social"], "Servicios S.A.C.")
        self.assertEqual(registro.datos_despues["razon_social"], "")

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
