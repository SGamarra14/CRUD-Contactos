"""Recorre todas las rutas registradas, también las que se agreguen después."""
import re
from pathlib import PurePosixPath

from django.test import TestCase
from django.urls import URLResolver, get_resolver
from django.urls.resolvers import RegexPattern

from contactos import services
from contactos.tests.utiles import crear_editor, datos_de_contacto, fotos_en_memoria
from cuentas.tests.utiles import crear_admin

# Rutas que puede usar cualquier cuenta. Toda otra ruta debe responder 403 a un usuario normal: si
# se agrega una para todos, la prueba falla hasta que alguien la incluya aquí a propósito.
PARA_CUALQUIER_CUENTA = {
    "/",
    "/entrar/",
    "/salir/",
    "/contactos/",
    "/contactos/<tipo:tipo>/",
    "/contactos/<tipo:tipo>/buscar/",
    "/contactos/<tipo:tipo>/nuevo/",
    "/contactos/<int:contacto_id>/",
    "/contactos/<int:contacto_id>/foto/",
    "/contactos/<int:contacto_id>/editar/",
}

# Las rutas del admin escritas como expresión regular, con un ejemplo de cada una.
EJEMPLOS_DE_REGEX = {
    "^(?P<app_label>cuentas|contactos)/$": "cuentas/",
    "^(?P<app_label>contactos|cuentas)/$": "cuentas/",
    "(?P<url>.*)$": "no-existe/",
}


def rutas_registradas(patrones=None, prefijo="/"):
    for patron in get_resolver().url_patterns if patrones is None else patrones:
        ruta = str(patron.pattern)
        if isinstance(patron.pattern, RegexPattern):
            ruta = EJEMPLOS_DE_REGEX[ruta]
        if isinstance(patron, URLResolver):
            yield from rutas_registradas(patron.url_patterns, prefijo + ruta)
        else:
            yield prefijo + ruta


@fotos_en_memoria
class AccesoGlobalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = crear_editor()
        cls.admin = crear_admin()

    def setUp(self):
        contacto = services.crear_contacto(
            **datos_de_contacto(), usuario=self.usuario, ip="198.51.100.9"
        )
        self.valores = {
            "contacto_id": contacto.pk,
            "tipo": contacto.tipo,
            "foto_id": PurePosixPath(contacto.foto.name).stem,
            "object_id": self.usuario.pk,
            "id": self.usuario.pk,
            "cuenta_id": self.usuario.pk,
            "content_type_id": 1,
        }

    def peticiones(self, rutas):
        """Cada ruta con valores reales, por GET y por POST."""
        for ruta in sorted(rutas):
            url = re.sub(r"<(?:\w+:)?(\w+)>", lambda m: str(self.valores[m[1]]), ruta)
            yield url, "get"
            yield url, "post"

    def test_sin_sesion_toda_ruta_termina_en_el_inicio_de_sesion(self):
        rutas = set(rutas_registradas()) - {"/entrar/"}
        self.assertGreater(len(rutas), 30)
        for url, metodo in self.peticiones(rutas):
            with self.subTest(url=url, metodo=metodo):
                respuesta = getattr(self.client, metodo)(url, follow=True)
                self.assertTrue(respuesta.redirect_chain)
                self.assertEqual(respuesta.redirect_chain[-1][0].split("?")[0], "/entrar/")

    def test_un_usuario_normal_recibe_403_en_toda_ruta_de_administrador(self):
        rutas = set(rutas_registradas())
        self.assertLessEqual(PARA_CUALQUIER_CUENTA, rutas)
        self.client.force_login(self.usuario)
        respuestas = {}
        for url, metodo in self.peticiones(rutas - PARA_CUALQUIER_CUENTA):
            respuestas.setdefault(url, set()).add(getattr(self.client, metodo)(url).status_code)
        for url, estados in respuestas.items():
            with self.subTest(url=url):
                # El método que una ruta no acepta puede responder 405. El que acepta, siempre 403.
                self.assertIn(403, estados)
                self.assertLessEqual(estados, {403, 405})

    def test_un_usuario_normal_puede_usar_las_demas(self):
        for url, metodo in self.peticiones(PARA_CUALQUIER_CUENTA):
            with self.subTest(url=url, metodo=metodo):
                # En cada vuelta, porque una de las rutas cierra la sesión.
                self.client.force_login(self.usuario)
                respuesta = getattr(self.client, metodo)(url)
                self.assertIn(respuesta.status_code, (200, 302, 405))
