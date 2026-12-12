from django.test import Client, TestCase
from django.utils import timezone

from contactos.tests.utiles import guardar_contacto
from cuentas.tests.utiles import crear_usuario

RUTA = "/contactos/comprobar-dni/"


class ComprobarDniTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()
        self.client.force_login(self.usuario)
        self.contacto = guardar_contacto(self.usuario, nombres="Luis", apellidos="Paredes")

    def comprobar(self, dni="12345678", **extra):
        respuesta = self.client.post(RUTA, {"tipo": "proveedor", "dni": dni, **extra})
        self.assertEqual(respuesta.status_code, 200)
        return respuesta.content.decode().strip()

    def test_avisa_quien_tiene_el_dni_y_permite_confirmar(self):
        html = self.comprobar()
        self.assertIn("Luis Paredes", html)
        self.assertIn(f'href="/contactos/{self.contacto.pk}/"', html)
        self.assertIn('value="12345678"', html)
        self.assertNotIn("<html", html)

    def test_en_el_mismo_tipo_explica_el_impedimento_sin_permitir_confirmar(self):
        for tipo in ("cliente", "ambos"):
            with self.subTest(tipo=tipo):
                html = self.comprobar(tipo=tipo)
                self.assertIn("No se puede repetir este DNI", html)
                self.assertIn("Luis Paredes", html)
                self.assertIn(f'href="/contactos/{self.contacto.pk}/"', html)
                self.assertNotIn("confirmar_repetido", html)

    def test_vacio_si_no_hay_nada_que_advertir(self):
        self.assertEqual(self.comprobar("87654321"), "")

    def test_vacio_si_el_dni_esta_incompleto_o_falta_el_tipo(self):
        for cambios in ({"dni": "123"}, {"dni": ""}, {"tipo": ""}):
            with self.subTest(cambios):
                self.assertEqual(self.comprobar(**cambios), "")

    def test_al_editar_no_avisa_si_se_conservan_el_dni_y_el_tipo(self):
        guardar_contacto(self.usuario, tipo="proveedor")
        self.assertEqual(self.comprobar(tipo="cliente", contacto=self.contacto.pk), "")

    def test_al_editar_avisa_si_el_nuevo_tipo_ya_tiene_ese_dni(self):
        guardar_contacto(self.usuario, tipo="proveedor")
        html = self.comprobar(tipo="ambos", contacto=self.contacto.pk)
        self.assertIn("No se puede repetir", html)
        self.assertIn("Rosa Quispe", html)
        self.assertNotIn("Luis Paredes", html)

    def test_al_editar_avisa_si_se_cambia_por_uno_repetido(self):
        otro = guardar_contacto(self.usuario, dni="87654321")
        self.assertIn("Luis Paredes", self.comprobar(contacto=otro.pk))

    def test_un_contacto_mal_indicado_no_provoca_un_error(self):
        self.assertEqual(self.comprobar(contacto="abc"), "")

    def test_no_avisa_de_contactos_eliminados(self):
        self.contacto.deleted_at = timezone.now()
        self.contacto.save()
        self.assertEqual(self.comprobar(), "")

    def test_solo_acepta_post_para_no_dejar_el_dni_en_la_url(self):
        self.assertEqual(self.client.get(RUTA).status_code, 405)

    def test_exige_sesion_y_csrf(self):
        datos = {"tipo": "cliente", "dni": "12345678"}
        respuesta = Client().post(RUTA, datos)
        self.assertRedirects(respuesta, "/entrar/")
        estricto = Client(enforce_csrf_checks=True)
        estricto.force_login(self.usuario)
        self.assertEqual(estricto.post(RUTA, datos).status_code, 403)
