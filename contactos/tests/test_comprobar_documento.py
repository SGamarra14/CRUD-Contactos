from django.test import Client, TestCase
from django.utils import timezone

from contactos.tests.utiles import guardar_contacto
from cuentas.tests.utiles import crear_usuario

RUTA = "/contactos/comprobar-documento/"


class ComprobarDocumentoTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()
        self.client.force_login(self.usuario)
        self.contacto = guardar_contacto(self.usuario, nombres="Luis", apellidos="Paredes")

    def comprobar(self, numero="12345678", documento="dni", **extra):
        datos = {"tipo": "proveedor", "tipo_documento": documento, "numero_documento": numero}
        respuesta = self.client.post(RUTA, {**datos, **extra})
        self.assertEqual(respuesta.status_code, 200)
        return respuesta.content.decode().strip()

    def test_avisa_quien_tiene_el_documento_y_permite_confirmar(self):
        html = self.comprobar()
        self.assertIn("Luis Paredes", html)
        self.assertIn(f'href="/contactos/{self.contacto.pk}/"', html)
        self.assertIn('value="dni:12345678"', html)
        self.assertNotIn("<html", html)

    def test_en_el_mismo_tipo_explica_el_impedimento_sin_permitir_confirmar(self):
        for tipo in ("cliente", "ambos"):
            with self.subTest(tipo=tipo):
                html = self.comprobar(tipo=tipo)
                self.assertIn("No se puede repetir este documento", html)
                self.assertIn("Luis Paredes", html)
                self.assertIn(f'href="/contactos/{self.contacto.pk}/"', html)
                self.assertNotIn("confirmar_repetido", html)

    def test_avisa_si_un_ruc_contiene_el_dni_solo_entre_proveedores(self):
        self.assertEqual(self.comprobar("10123456781", "ruc"), "")
        self.contacto.tipo = "proveedor"
        self.contacto.save()
        html = self.comprobar("10123456781", "ruc")
        self.assertIn("Luis Paredes", html)
        self.assertIn('value="ruc:10123456781"', html)

    def test_vacio_si_no_hay_nada_que_advertir(self):
        self.assertEqual(self.comprobar("87654321"), "")

    def test_vacio_si_el_documento_esta_incompleto_o_no_es_valido(self):
        casos = (("dni", "123"), ("dni", ""), ("", "12345678"), ("ruc", "20123456780"))
        for documento, numero in casos:
            with self.subTest(documento=documento, numero=numero):
                self.assertEqual(self.comprobar(numero, documento), "")

    def test_vacio_si_falta_el_tipo_de_contacto_o_no_admite_el_documento(self):
        self.assertEqual(self.comprobar(tipo=""), "")
        guardar_contacto(
            self.usuario,
            tipo="proveedor",
            tipo_documento="ruc",
            numero_documento="20123456786",
            razon_social="Servicios S.A.C.",
        )
        self.assertNotEqual(self.comprobar("20123456786", "ruc"), "")
        self.assertEqual(self.comprobar("20123456786", "ruc", tipo="cliente"), "")

    def test_al_editar_no_avisa_si_se_conservan_el_documento_y_el_tipo(self):
        guardar_contacto(self.usuario, tipo="proveedor")
        self.assertEqual(self.comprobar(tipo="cliente", contacto=self.contacto.pk), "")

    def test_al_editar_avisa_si_el_nuevo_tipo_ya_tiene_ese_documento(self):
        guardar_contacto(self.usuario, tipo="proveedor")
        html = self.comprobar(tipo="ambos", contacto=self.contacto.pk)
        self.assertIn("No se puede repetir", html)
        self.assertIn("Rosa Quispe", html)
        self.assertNotIn("Luis Paredes", html)

    def test_al_editar_avisa_si_se_cambia_por_uno_repetido(self):
        otro = guardar_contacto(self.usuario, numero_documento="87654321")
        self.assertIn("Luis Paredes", self.comprobar(contacto=otro.pk))

    def test_un_contacto_mal_indicado_no_provoca_un_error(self):
        self.assertEqual(self.comprobar(contacto="abc"), "")

    def test_no_avisa_de_contactos_eliminados(self):
        self.contacto.deleted_at = timezone.now()
        self.contacto.save()
        self.assertEqual(self.comprobar(), "")

    def test_solo_acepta_post_para_no_dejar_el_documento_en_la_url(self):
        self.assertEqual(self.client.get(RUTA).status_code, 405)

    def test_exige_sesion_y_csrf(self):
        datos = {"tipo": "cliente", "tipo_documento": "dni", "numero_documento": "12345678"}
        respuesta = Client().post(RUTA, datos)
        self.assertRedirects(respuesta, "/entrar/")
        estricto = Client(enforce_csrf_checks=True)
        estricto.force_login(self.usuario)
        self.assertEqual(estricto.post(RUTA, datos).status_code, 403)
