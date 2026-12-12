"""Abrir una pantalla en una ventana no es otro camino: exige lo mismo que abrirla como página."""
import re
from pathlib import PurePosixPath

from django.db import transaction
from django.test import TestCase

from config.tests.test_acceso_global import rutas_registradas
from contactos import services
from contactos.permisos import CODIGOS
from contactos.tests.utiles import datos_de_contacto, fotos_en_memoria
from cuentas.tests.utiles import crear_admin, crear_usuario

HTMX = {"HX-Request": "true"}
# Lo que responde una ventana en lugar de cada respuesta de una página.
EQUIVALENTES = {200: {200, 422}, 302: {204}, 403: {403}, 404: {404}, 405: {405}}


@fotos_en_memoria
class AccesoConHtmxTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.con_todos = crear_usuario("todo@example.com", permisos=CODIGOS)
        self.sin_permisos = crear_usuario("nada@example.com")
        contacto = services.crear_contacto(
            **datos_de_contacto(), usuario=self.admin, ip="198.51.100.9"
        )
        self.valores = {
            "contacto_id": contacto.pk,
            "tipo": contacto.tipo,
            "foto_id": PurePosixPath(contacto.foto.name).stem,
            "cuenta_id": self.con_todos.pk,
            "nombre": "bloquear",
            "pestana": "contactos",
            "registro_id": contacto.auditoria.get().pk,
        }
        # El panel técnico no tiene ventanas.
        self.rutas = sorted(
            re.sub(r"<(?:\w+:)?(\w+)>", lambda m: str(self.valores[m[1]]), ruta)
            for ruta in rutas_registradas()
            if not ruta.startswith("/admin/")
        )

    def responder(self, metodo, ruta, cabeceras):
        """Deshace lo que cambie, para que la siguiente petición parta de lo mismo."""
        with transaction.atomic():
            respuesta = getattr(self.client, metodo)(ruta, headers=cabeceras)
            transaction.set_rollback(True)
        return respuesta

    def test_cada_ruta_acepta_y_rechaza_lo_mismo_que_como_pagina(self):
        rechazos = 0
        for cuenta in (self.sin_permisos, self.con_todos, self.admin):
            for ruta in self.rutas:
                for metodo in ("get", "post"):
                    with self.subTest(cuenta=cuenta.email, ruta=ruta, metodo=metodo):
                        estados = []
                        for cabeceras in ({}, HTMX):
                            self.client.force_login(cuenta)
                            respuesta = self.responder(metodo, ruta, cabeceras)
                            estados.append(respuesta.status_code)
                        pagina, ventana = estados
                        rechazos += pagina in (403, 404)
                        self.assertIn(ventana, EQUIVALENTES[pagina])
        self.assertGreater(rechazos, 50)

    def test_sin_sesion_toda_la_pagina_va_al_inicio_de_sesion(self):
        for ruta in self.rutas:
            if ruta == "/entrar/":
                continue
            for metodo in ("get", "post"):
                with self.subTest(ruta=ruta, metodo=metodo):
                    respuesta = self.responder(metodo, ruta, HTMX)
                    self.assertEqual(respuesta.status_code, 204)
                    self.assertEqual(respuesta.content, b"")
                    self.assertTrue(respuesta["HX-Redirect"].startswith("/entrar/"))
