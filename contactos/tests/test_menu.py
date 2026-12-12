import re

from django.test import TestCase

from contactos.tests.utiles import guardar_contacto
from cuentas.tests.utiles import crear_admin, crear_usuario


class MenuTests(TestCase):
    def entrar(self, *permisos, **datos):
        self.cuenta = crear_usuario(permisos=permisos, **datos)
        self.client.force_login(self.cuenta)

    def secciones(self, pagina):
        """Los nombres que se ven en el menú y cuáles están resaltados."""
        html = pagina.content.decode()
        textos = re.findall(r'nav-link-title">([^<]+)<', html)
        activas = re.findall(r'nav-item active">.*?nav-link-title">([^<]+)<', html, re.DOTALL)
        return textos, activas

    def test_solo_muestra_lo_permitido(self):
        casos = [
            ((), "/contactos/", []),
            (("ver_cliente",), "/contactos/cliente/", ["Clientes"]),
            (("ver_proveedor",), "/contactos/proveedor/", ["Proveedores"]),
            (("ver_cliente", "ver_proveedor"), "/contactos/cliente/", ["Clientes", "Proveedores"]),
        ]
        for i, (permisos, ruta, esperadas) in enumerate(casos):
            with self.subTest(permisos=permisos):
                self.entrar(*permisos, email=f"u{i}@example.com")
                pagina = self.client.get(ruta)
                self.assertEqual(self.secciones(pagina)[0], esperadas)
                self.assertNotContains(pagina, "Panel técnico")

    def test_un_administrador_ve_las_cuatro_secciones_y_el_panel_tecnico(self):
        self.client.force_login(crear_admin())
        pagina = self.client.get("/usuarios/")
        textos, activas = self.secciones(pagina)
        self.assertEqual(textos, ["Clientes", "Proveedores", "Usuarios", "Auditoría"])
        self.assertEqual(activas, ["Usuarios"])
        self.assertContains(pagina, "Panel técnico")

    def test_resalta_el_tablero_tambien_en_las_paginas_de_un_contacto(self):
        admin = crear_admin()
        self.client.force_login(admin)
        contacto = guardar_contacto(admin, tipo="proveedor")
        for ruta in ("/contactos/proveedor/", f"/contactos/{contacto.pk}/"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.secciones(self.client.get(ruta))[1], ["Proveedores"])

    def test_al_pie_muestra_quien_es_y_su_rol(self):
        self.entrar("ver_cliente", first_name="Rosa", last_name="Quispe")
        pagina = self.client.get("/contactos/cliente/")
        for texto in (">RQ</span>", "Rosa Quispe", "Usuario", "Cerrar sesión"):
            with self.subTest(texto=texto):
                self.assertContains(pagina, texto)

    def test_sin_sesion_no_hay_menu(self):
        self.assertNotContains(self.client.get("/entrar/"), "menu-cuenta")

    def test_tambien_aparece_en_una_direccion_que_no_existe(self):
        self.entrar("ver_cliente")
        pagina = self.client.get("/no-existe/")
        self.assertEqual(pagina.status_code, 404)
        self.assertEqual(self.secciones(pagina)[0], ["Clientes"])
