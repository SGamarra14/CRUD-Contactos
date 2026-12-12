"""Las pantallas de un contacto abiertas en una ventana. Como páginas las prueban los demás archivos."""
from django.test import TestCase

from contactos import services
from contactos.tests.utiles import datos_de_contacto, fotos_en_memoria
from cuentas.tests.utiles import crear_admin, crear_usuario

IP = "203.0.113.5"
HTMX = {"HX-Request": "true"}


@fotos_en_memoria
class VentanasTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.contacto = services.crear_contacto(**datos_de_contacto(), usuario=self.admin, ip=IP)
        self.ruta = f"/contactos/{self.contacto.pk}/"

    def entrar(self, *acciones):
        permisos = [f"{accion}_cliente" for accion in ("ver", *acciones)]
        self.client.force_login(crear_usuario("persona@example.com", permisos=permisos))

    # --- Ver ---

    def test_la_ficha_muestra_lo_mismo_como_pagina_y_como_ventana(self):
        self.entrar()
        textos = (
            "Rosa Quispe",
            "12345678",
            'href="tel:+51987654321">+51 987 654 321</a>',
            'href="mailto:rosa@example.com">rosa@example.com</a>',
            'src="/contactos/{}/foto/" alt="Foto de Rosa Quispe"'.format(self.contacto.pk),
            '<span class="etiqueta etiqueta-azul">Cliente</span>',
            "Última modificación",
        )
        for cabeceras in ({}, HTMX):
            pagina = self.client.get(self.ruta, headers=cabeceras)
            for texto in textos:
                with self.subTest(cabeceras=cabeceras, texto=texto):
                    self.assertContains(pagina, texto)
