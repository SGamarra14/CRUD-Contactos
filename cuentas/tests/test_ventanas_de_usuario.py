"""Las pantallas de una cuenta abiertas en una ventana. Como páginas las prueban los demás archivos."""
import json

from django.test import TestCase

from cuentas.models import AuditoriaCuenta, Usuario
from cuentas.tests.utiles import CONTRASENA, crear_admin, crear_usuario

HTMX = {"HX-Request": "true"}
NUEVA = "Otra-Clave-De-Prueba-37"


class VentanasDeUsuarioTests(TestCase):
    def setUp(self):
        self.admin = crear_admin(first_name="Ana", last_name="Díaz")
        self.cuenta = crear_usuario(first_name="Rosa", last_name="Quispe")
        self.client.force_login(self.admin)

    def ruta(self, pantalla, cuenta=None):
        return f"/usuarios/{(cuenta or self.cuenta).pk}/{pantalla}/"

    def enviar(self, ruta, **datos):
        return self.client.post(ruta, datos, headers=HTMX)

    def crear(self, **cambios):
        datos = {
            "email": "nueva@example.com",
            "first_name": "Luz",
            "last_name": "Rojas",
            "password1": CONTRASENA,
            "password2": CONTRASENA,
        }
        return self.enviar("/usuarios/nuevo/", **{**datos, **cambios})

    def assertAviso(self, respuesta, texto, nivel="success"):
        self.assertEqual(respuesta.status_code, 204)
        eventos = json.loads(respuesta["HX-Trigger"])
        self.assertEqual(set(eventos), {"ventana-cerrar", "vista-cambiada", "aviso"})
        self.assertEqual(eventos["aviso"], {"texto": texto, "nivel": nivel})

    def test_cada_pantalla_se_abre_como_ventana_o_como_pagina(self):
        pantallas = [self.ruta(p) for p in ("editar", "contrasena", "permisos")]
        for ruta in ("/usuarios/nuevo/", *pantallas):
            with self.subTest(ruta=ruta):
                ventana = self.client.get(ruta, headers=HTMX)
                self.assertNotContains(ventana, "<html")
                self.assertContains(ventana, f'action="{ruta}"')
                # app.js decide dónde va el foco: en el título o en el primer error.
                self.assertNotContains(ventana, "autofocus")
                self.assertContains(self.client.get(ruta), "<html")

    # --- Alta y edición ---

    def test_el_alta_de_un_usuario_continua_en_sus_permisos_en_la_misma_ventana(self):
        respuesta = self.crear()
        cuenta = Usuario.objects.get(email="nueva@example.com")
        self.assertEqual(respuesta.status_code, 204)
        siguiente = json.loads(respuesta["HX-Location"])
        self.assertEqual(siguiente["path"], f"/usuarios/{cuenta.pk}/permisos/")
        self.assertEqual(siguiente["target"], "#ventana-contenido")
        # No se cierra, pero sí avisa y refresca la tabla.
        self.assertEqual(set(json.loads(respuesta["HX-Trigger"])), {"vista-cambiada", "aviso"})

    def test_el_alta_de_un_administrador_cierra_y_avisa(self):
        self.assertAviso(self.crear(is_staff="on"), "Se creó la cuenta nueva@example.com.")

    def test_con_errores_vuelve_lo_escrito_sin_las_contrasenas(self):
        respuesta = self.crear(email="ADMIN@example.com", password2=NUEVA)
        for texto in ("Ya existe una cuenta con este correo.", "no coinciden", 'value="Luz"'):
            with self.subTest(texto=texto):
                self.assertContains(respuesta, texto, status_code=422)
        for contrasena in (CONTRASENA, NUEVA):
            self.assertNotContains(respuesta, contrasena, status_code=422)
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_editar_cierra_y_avisa(self):
        datos = {"email": "rosa@example.com", "first_name": "Rosa", "last_name": "Quispe"}
        respuesta = self.enviar(self.ruta("editar"), **datos)
        self.assertAviso(respuesta, "Se guardó la cuenta rosa@example.com.")
        respuesta = self.enviar(self.ruta("editar"), **{**datos, "first_name": ""})
        self.assertContains(respuesta, "obligatorio", status_code=422)

    def test_editar_la_cuenta_propia_lleva_toda_la_pagina_a_entrar(self):
        datos = {"email": "otro@example.com", "first_name": "Ana", "last_name": "Díaz"}
        respuesta = self.enviar(self.ruta("editar", self.admin), **datos)
        self.assertEqual((respuesta.status_code, respuesta["HX-Redirect"]), (204, "/entrar/"))
        self.assertContains(self.client.get("/entrar/"), "Se guardó la cuenta otro@example.com.")

    # --- Contraseña ---

    def test_los_requisitos_de_la_contrasena_estan_a_la_vista_antes_de_escribir(self):
        for ruta in ("/usuarios/nuevo/", self.ruta("contrasena")):
            ventana = self.client.get(ruta, headers=HTMX)
            for texto in ("al menos 10 caracteres", "utilizada comúnmente"):
                with self.subTest(ruta=ruta, texto=texto):
                    self.assertContains(ventana, texto)

    def test_una_contrasena_rechazada_explica_el_motivo_y_no_se_devuelve(self):
        for primera, segunda, motivo in [
            ("Corta-91", "Corta-91", "demasiado corta"),
            ("password123", "password123", "demasiado común"),
            (NUEVA, CONTRASENA, "no coinciden"),
            ("", "", "obligatorio"),
        ]:
            with self.subTest(motivo=motivo):
                respuesta = self.enviar(
                    self.ruta("contrasena"), password1=primera, password2=segunda
                )
                self.assertContains(respuesta, motivo, status_code=422)
                self.assertNotContains(respuesta, primera or NUEVA, status_code=422)
        self.cuenta.refresh_from_db()
        self.assertTrue(self.cuenta.check_password(CONTRASENA))

    def test_cambiar_la_contrasena_cierra_y_avisa(self):
        respuesta = self.enviar(self.ruta("contrasena"), password1=NUEVA, password2=NUEVA)
        self.assertAviso(respuesta, "Se cambió la contraseña de usuario@example.com.")

    def test_cambiar_la_propia_lleva_toda_la_pagina_a_entrar(self):
        ruta = self.ruta("contrasena", self.admin)
        respuesta = self.enviar(ruta, password1=NUEVA, password2=NUEVA)
        self.assertEqual((respuesta.status_code, respuesta["HX-Redirect"]), (204, "/entrar/"))

    # --- Permisos ---

    def test_la_matriz_usa_interruptores_con_nombre(self):
        ventana = self.client.get(self.ruta("permisos"), headers=HTMX)
        self.assertContains(ventana, 'role="switch"', count=8)
        self.assertContains(ventana, 'aria-label="Agregar clientes"')

    def test_guardar_los_permisos_cierra_y_avisa(self):
        respuesta = self.enviar(self.ruta("permisos"), permisos=["ver_cliente", "editar_cliente"])
        self.assertAviso(respuesta, "Se guardaron los permisos de usuario@example.com.")
        self.assertEqual(self.cuenta.user_permissions.count(), 2)

    def test_una_accion_sin_ver_se_rechaza_y_conserva_lo_marcado(self):
        respuesta = self.enviar(self.ruta("permisos"), permisos=["editar_cliente", "ver_proveedor"])
        motivo = "Para agregar, editar o eliminar clientes hay que marcar también ver."
        self.assertContains(respuesta, motivo, status_code=422)
        self.assertContains(respuesta, " checked", count=2, status_code=422)
        self.assertFalse(self.cuenta.user_permissions.exists())

    def test_una_cuenta_de_administrador_no_tiene_matriz(self):
        ruta = self.ruta("permisos", self.admin)
        ventana = self.client.get(ruta, headers=HTMX)
        self.assertContains(ventana, "tiene todos los permisos")
        self.assertNotContains(ventana, "checkbox")
        respuesta = self.enviar(ruta, permisos=["ver_cliente"])
        motivo = "Un administrador ya tiene todos los permisos."
        self.assertContains(respuesta, motivo, status_code=422)
