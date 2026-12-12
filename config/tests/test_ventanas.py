import json

from django.contrib import messages
from django.contrib.messages import get_messages
from django.test import Client, RequestFactory, TestCase

from config.ventanas import mostrar, terminar
from contactos.tests.utiles import guardar_contacto
from cuentas.tests.utiles import crear_admin

HTMX = {"HX-Request": "true"}


class MostrarTests(TestCase):
    """Con la ficha, que es la ventana más sencilla."""

    def setUp(self):
        self.admin = crear_admin()
        self.contacto = guardar_contacto(self.admin)

    def mostrar(self, cabeceras, **opciones):
        peticion = RequestFactory().get("/", headers=cabeceras)
        peticion.user = self.admin
        contexto = {"contacto": self.contacto}
        return mostrar(peticion, "contactos/ficha.html", contexto, **opciones)

    def test_con_htmx_devuelve_solo_la_ventana(self):
        html = self.mostrar(HTMX).content.decode()
        self.assertNotIn("<html", html)
        self.assertIn('id="ventana-titulo" tabindex="-1">Rosa Quispe</h2>', html)
        pagina = self.mostrar({}).content.decode()
        self.assertIn("<html", pagina)
        self.assertIn(">Rosa Quispe</h1>", pagina)

    def test_un_formulario_con_errores_es_422_solo_en_una_ventana(self):
        for cabeceras, estado in ((HTMX, 422), ({}, 200)):
            with self.subTest(estado=estado):
                respuesta = self.mostrar(cabeceras, con_errores=True)
                self.assertEqual(respuesta.status_code, estado)


class TerminarTests(TestCase):
    def peticion(self, cabeceras):
        peticion = RequestFactory().post("/", headers=cabeceras)
        peticion.session = {}
        peticion._messages = messages.storage.default_storage(peticion)
        return peticion

    def test_una_ventana_recibe_los_eventos_y_no_deja_un_aviso_pendiente(self):
        peticion = self.peticion(HTMX)
        respuesta = terminar(peticion, "Se guardó a Íñigo", "usuarios", nivel=messages.ERROR)
        self.assertEqual((respuesta.status_code, respuesta.content), (204, b""))
        cabecera = respuesta["HX-Trigger"]
        self.assertTrue(cabecera.isascii())
        eventos = json.loads(cabecera)
        self.assertEqual(set(eventos), {"ventana-cerrar", "vista-cambiada", "aviso"})
        self.assertEqual(eventos["aviso"], {"texto": "Se guardó a Íñigo", "nivel": "danger"})
        self.assertEqual(list(get_messages(peticion)), [])

    def test_una_pagina_redirige_y_avisa_en_la_siguiente(self):
        peticion = self.peticion({})
        respuesta = terminar(peticion, "Listo", "contactos:tablero", "cliente")
        self.assertRedirects(respuesta, "/contactos/cliente/", fetch_redirect_response=False)
        self.assertEqual([str(m) for m in get_messages(peticion)], ["Listo"])


class PeticionesDeHtmxTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()

    def test_sin_sesion_la_pagina_entera_va_a_entrar_y_vuelve_a_donde_estaba(self):
        casos = {
            "http://testserver/contactos/cliente/?pagina=2": "/contactos/cliente/%3Fpagina%3D2",
            "": "/",
        }
        for actual, siguiente in casos.items():
            for metodo in ("get", "post"):
                with self.subTest(actual=actual, metodo=metodo):
                    cabeceras = {**HTMX, "HX-Current-URL": actual}
                    respuesta = getattr(self.client, metodo)("/contactos/5/", headers=cabeceras)
                    self.assertEqual(respuesta.status_code, 204)
                    self.assertEqual(respuesta["HX-Redirect"], f"/entrar/?next={siguiente}")
                    self.assertNotIn("Location", respuesta)

    def test_toda_respuesta_indica_que_depende_de_quien_la_pide(self):
        for ruta in ("/entrar/", "/contactos/", "/no-existe/"):
            with self.subTest(ruta=ruta):
                self.assertIn("HX-Request", self.client.get(ruta)["Vary"])

    def test_la_proteccion_csrf_acepta_la_cabecera_y_rechaza_sin_ella(self):
        navegador = Client(enforce_csrf_checks=True)
        navegador.force_login(self.admin)
        pagina = navegador.get("/contactos/cliente/")
        token = str(pagina.context["csrf_token"])
        self.assertContains(pagina, f"""hx-headers='{{"X-CSRFToken": "{token}"}}'""")
        ruta, datos = "/contactos/cliente/buscar/", {"texto": "a"}
        self.assertEqual(navegador.post(ruta, datos, headers=HTMX).status_code, 403)
        respuesta = navegador.post(ruta, datos, headers={**HTMX, "X-CSRFToken": token})
        self.assertEqual(respuesta["HX-Redirect"], "/contactos/cliente/")

    def test_las_paginas_de_error_no_llevan_la_ventana(self):
        self.client.force_login(self.admin)
        self.assertContains(self.client.get("/contactos/cliente/"), 'id="ventana"')
        self.assertNotContains(self.client.get("/no-existe/"), 'id="ventana"', status_code=404)
