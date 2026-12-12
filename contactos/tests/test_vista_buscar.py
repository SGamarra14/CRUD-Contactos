from django.test import TestCase

from contactos.tests.utiles import guardar_contacto
from cuentas.tests.utiles import crear_usuario


class BuscarTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()
        self.client.force_login(self.usuario)
        self.rosa = guardar_contacto(self.usuario)
        guardar_contacto(
            self.usuario, nombres="Luis", apellidos="Paredes", numero_documento="87654321"
        )

    def buscar(self, texto):
        return self.client.post("/contactos/buscar/", {"texto": texto}, follow=True)

    def test_muestra_solo_las_coincidencias_y_el_texto_buscado(self):
        pagina = self.buscar("quis")
        self.assertContains(pagina, "Quispe")
        self.assertNotContains(pagina, "Paredes")
        self.assertContains(pagina, 'value="quis"')

    def test_el_texto_no_aparece_en_ninguna_direccion(self):
        for i in range(25):
            guardar_contacto(self.usuario, numero_documento=f"123456{i:02}")
        respuesta = self.buscar("123456")
        self.assertEqual(respuesta.redirect_chain, [("/contactos/", 302)])
        self.assertNotRegex(respuesta.content.decode(), r'(href|action)="[^"]*123456')

    def test_la_busqueda_se_conserva_al_cambiar_de_pagina(self):
        esperados = {self.rosa.pk}
        for i in range(24):
            esperados.add(guardar_contacto(self.usuario, numero_documento=f"400000{i:02}").pk)
        self.buscar("quispe")
        vistos = []
        for numero in (1, 2):
            pagina = self.client.get(f"/contactos/?pagina={numero}").context["pagina"]
            vistos += [contacto.pk for contacto in pagina]
        self.assertEqual(len(vistos), 25)
        self.assertEqual(set(vistos), esperados)

    def test_limpiar_vuelve_a_mostrar_todos(self):
        self.assertNotContains(self.client.get("/contactos/"), "Limpiar")
        self.assertContains(self.buscar("quis"), "Limpiar")
        # El navegador envía el campo de texto y después el botón.
        pagina = self.buscar(["quis", ""])
        self.assertContains(pagina, "Paredes")
        self.assertNotContains(pagina, "Limpiar")

    def test_sin_coincidencias_lo_indica_sin_interpretar_el_texto(self):
        self.assertContains(
            self.buscar("<b>nadie"), "Ningún contacto coincide con «&lt;b&gt;nadie»."
        )

    def test_la_busqueda_no_pasa_a_otra_persona_que_entra_en_el_mismo_navegador(self):
        self.buscar("quis")
        self.client.post("/salir/")
        self.client.force_login(crear_usuario("otra@example.com"))
        self.assertContains(self.client.get("/contactos/"), "Paredes")

    def test_solo_acepta_post_y_textos_validos(self):
        self.assertEqual(self.client.get("/contactos/buscar/?texto=quis").status_code, 405)
        for texto in ("x" * 255, "a\x00b"):
            with self.subTest(texto=texto[:5]):
                self.assertEqual(self.buscar(texto).status_code, 400)

    def test_exige_sesion(self):
        self.client.logout()
        self.assertRedirects(
            self.client.post("/contactos/buscar/", {"texto": "quis"}), "/entrar/"
        )
