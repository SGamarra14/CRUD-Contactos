"""Las pantallas de un contacto abiertas en una ventana. Como páginas las prueban los demás archivos."""
import json

from django.test import TestCase

from contactos import services
from contactos.models import Contacto
from contactos.tests.utiles import (
    datos_de_contacto,
    filas,
    formulario_enviado,
    fotos_en_memoria,
    guardar_contacto,
)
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

    def enviar(self, ruta, **cambios):
        return self.client.post(ruta, formulario_enviado(**cambios), headers=HTMX)

    def assertAviso(self, respuesta, texto, nivel="success"):
        self.assertEqual(respuesta.status_code, 204)
        eventos = json.loads(respuesta["HX-Trigger"])
        self.assertEqual(eventos["aviso"], {"texto": texto, "nivel": nivel})
        self.assertIn("ventana-cerrar", eventos)
        self.assertIn("vista-cambiada", eventos)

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

    # --- Crear y editar ---

    def test_crear_y_editar_guardan_cierran_y_avisan(self):
        self.entrar("agregar", "editar")
        respuesta = self.enviar("/contactos/cliente/nuevo/", nombres="Ana", dni="87654321")
        self.assertAviso(respuesta, "Cliente guardado.")
        self.assertTrue(Contacto.objects.filter(nombres="Ana").exists())
        # Sin ser administrador, el DNI está solo a la vista.
        pagina = self.client.get(f"{self.ruta}editar/", headers=HTMX)
        self.assertNotContains(pagina, 'name="dni"')
        respuesta = self.enviar(f"{self.ruta}editar/", nombres="Luz", dni=None, foto=None)
        self.assertAviso(respuesta, "Cliente guardado.")
        self.contacto.refresh_from_db()
        self.assertEqual(self.contacto.nombres, "Luz")
        # El aviso ya se entregó: no debe repetirse en la siguiente página.
        self.assertNotContains(self.client.get("/contactos/cliente/"), "Cliente guardado.")

    def test_con_errores_vuelve_el_formulario_con_todos_y_lo_escrito(self):
        self.entrar("agregar")
        malo = {"numero": "987 654", "tipo": "movil"}
        bueno = {"numero": "01 4567890", "tipo": "fijo"}
        cambios = {
            "nombres": "R2",
            "dni": "12",
            **filas("telefonos", malo, bueno),
            **filas("correos", {"email": "sin arroba"}),
        }
        esperados = (
            "Usa solo letras",
            "El DNI tiene 8 dígitos.",
            "El número no existe",
            "Introduzca una dirección de correo",
            'value="R2"',
            'value="987 654"',
            'value="01 4567890"',
            'value="sin arroba"',
        )
        respuesta = self.enviar("/contactos/cliente/nuevo/", **cambios)
        self.assertEqual(respuesta.status_code, 422)
        self.assertNotContains(respuesta, "<html", status_code=422)
        # La ventana conserva la foto elegida; una página no puede, y lo dice.
        self.assertNotContains(respuesta, "Vuelve a elegir la foto", status_code=422)
        pagina = self.client.post("/contactos/cliente/nuevo/", formulario_enviado(**cambios))
        self.assertContains(pagina, "Vuelve a elegir la foto")
        for texto in esperados:
            with self.subTest(texto=texto):
                self.assertContains(respuesta, texto, status_code=422)
                self.assertContains(pagina, texto)
        self.assertEqual(Contacto.objects.count(), 1)

    def test_si_lo_eliminaron_mientras_se_editaba_la_ventana_se_cierra_y_lo_explica(self):
        services.eliminar_contacto(self.contacto.pk, usuario=self.admin, ip=IP)
        self.entrar("editar")
        respuesta = self.enviar(f"{self.ruta}editar/", dni=None, foto=None)
        texto = "Este contacto ya no está disponible. No se guardó ningún cambio."
        self.assertAviso(respuesta, texto, nivel="danger")

    # --- Eliminar y restaurar ---

    def test_eliminar_pide_confirmar_con_el_nombre(self):
        self.entrar("eliminar")
        ruta = f"{self.ruta}eliminar/"
        ventana = self.client.get(ruta, headers=HTMX)
        self.assertContains(ventana, "¿Eliminar a <strong>Rosa Quispe</strong>?")
        self.assertContains(ventana, f'data-cancelar hx-boost="false" href="{self.ruta}"')
        self.assertTrue(Contacto.objects.exists())
        self.assertAviso(self.client.post(ruta, headers=HTMX), "Contacto eliminado.")
        self.assertFalse(Contacto.objects.exists())
        # Otra persona tenía abierta la misma ventana.
        texto = "Este contacto ya no está disponible. No se guardó ningún cambio."
        self.assertAviso(self.client.post(ruta, headers=HTMX), texto, nivel="danger")

    def test_restaurar_cierra_y_avisa_tambien_si_no_se_puede(self):
        services.eliminar_contacto(self.contacto.pk, usuario=self.admin, ip=IP)
        self.client.force_login(self.admin)
        ruta = f"{self.ruta}restaurar/"
        self.assertContains(self.client.get(ruta, headers=HTMX), "Rosa Quispe")
        otro = guardar_contacto(self.admin)
        texto = "No se restauró el contacto. Ya existe un cliente con este DNI."
        self.assertAviso(self.client.post(ruta, headers=HTMX), texto, nivel="danger")
        otro.delete()
        self.assertAviso(self.client.post(ruta, headers=HTMX), "Contacto restaurado.")
        texto = "Este contacto ya no está entre los eliminados."
        self.assertAviso(self.client.post(ruta, headers=HTMX), texto, nivel="danger")
