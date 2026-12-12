"""Recorre todas las rutas registradas, también las que se agreguen después."""
import re
from pathlib import PurePosixPath

from django.db import transaction
from django.test import TestCase
from django.urls import URLResolver, get_resolver
from django.urls.resolvers import RegexPattern

from contactos import services
from contactos.permisos import CODIGOS
from contactos.tests.utiles import datos_de_contacto, fotos_en_memoria
from cuentas.tests.utiles import crear_admin, crear_usuario

# Toda ruta debe estar en una de estas listas, salvo las de /admin/, que son de administrador. Si se
# agrega una sin clasificar, la prueba falla hasta que alguien decida a propósito quién puede usarla.
PARA_CUALQUIER_CUENTA = {
    "/",
    "/entrar/",
    "/salir/",
    "/contactos/",
}
SEGUN_PERMISO = {
    "/contactos/<tipo:tipo>/",
    "/contactos/<tipo:tipo>/buscar/",
    "/contactos/<tipo:tipo>/nuevo/",
    "/contactos/<int:contacto_id>/",
    "/contactos/<int:contacto_id>/foto/",
    "/contactos/<int:contacto_id>/editar/",
    "/contactos/<int:contacto_id>/eliminar/",
}
DE_ADMINISTRADOR_SOBRE_UN_CONTACTO = {
    "/contactos/<int:contacto_id>/historial/",
    "/contactos/<int:contacto_id>/fotos/<uuid:foto_id>/",
    "/contactos/<int:contacto_id>/fotos/<uuid:foto_id>/borrar/",
    "/contactos/<int:contacto_id>/restaurar/",
}
DE_ADMINISTRADOR = {
    "/contactos/eliminados/",
    "/usuarios/",
    "/usuarios/buscar/",
    "/usuarios/nuevo/",
    "/usuarios/<int:cuenta_id>/",
    "/usuarios/<int:cuenta_id>/editar/",
    "/usuarios/<int:cuenta_id>/permisos/",
    "/usuarios/<int:cuenta_id>/contrasena/",
    "/usuarios/<int:cuenta_id>/confirmar/<str:nombre>/",
    "/usuarios/<int:cuenta_id>/bloquear/",
    "/usuarios/<int:cuenta_id>/desbloquear/",
    "/usuarios/<int:cuenta_id>/desactivar/",
    "/usuarios/<int:cuenta_id>/reactivar/",
    "/usuarios/<int:cuenta_id>/dar-admin/",
    "/usuarios/<int:cuenta_id>/quitar-admin/",
    "/auditoria/",
    "/auditoria/<str:pestana>/",
    "/auditoria/<str:pestana>/<int:registro_id>/",
}
PROPIAS = (
    PARA_CUALQUIER_CUENTA | SEGUN_PERMISO | DE_ADMINISTRADOR_SOBRE_UN_CONTACTO | DE_ADMINISTRADOR
)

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


def rutas_del_admin():
    return {ruta for ruta in rutas_registradas() if ruta.startswith("/admin/")}


@fotos_en_memoria
class AccesoGlobalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sin_permisos = crear_usuario("nada@example.com")
        cls.con_todos = crear_usuario("todo@example.com", permisos=CODIGOS)
        cls.admin = crear_admin()

    def setUp(self):
        contacto = services.crear_contacto(
            **datos_de_contacto(), usuario=self.admin, ip="198.51.100.9"
        )
        self.valores = {
            "contacto_id": contacto.pk,
            "tipo": contacto.tipo,
            "foto_id": PurePosixPath(contacto.foto.name).stem,
            "object_id": self.con_todos.pk,
            "id": self.con_todos.pk,
            "cuenta_id": self.con_todos.pk,
            "nombre": "bloquear",
            "pestana": "contactos",
            "registro_id": contacto.auditoria.get().pk,
            "content_type_id": 1,
        }

    def direccion(self, ruta):
        return re.sub(r"<(?:\w+:)?(\w+)>", lambda m: str(self.valores[m[1]]), ruta)

    def estados(self, cuenta, ruta):
        """Lo que responde la ruta a esa cuenta por GET y por POST, deshaciendo lo que cambie."""
        estados = set()
        for metodo in ("get", "post"):
            with transaction.atomic():
                self.client.force_login(cuenta)
                respuesta = getattr(self.client, metodo)(self.direccion(ruta))
                estados.add(respuesta.status_code)
                transaction.set_rollback(True)
        return estados

    def assertResponde(self, cuenta, rutas, *permitidos):
        for ruta in sorted(rutas):
            with self.subTest(cuenta=cuenta.email, ruta=ruta):
                # El método que una ruta no acepta puede responder 405. El que acepta, no.
                estados = self.estados(cuenta, ruta)
                self.assertNotEqual(estados, {405})
                self.assertLessEqual(estados - {405}, set(permitidos))

    def test_toda_ruta_esta_clasificada(self):
        self.assertEqual(set(rutas_registradas()) - rutas_del_admin(), PROPIAS)
        self.assertGreater(len(rutas_del_admin()), 10)

    def test_sin_sesion_toda_ruta_termina_en_el_inicio_de_sesion(self):
        for ruta in sorted(set(rutas_registradas()) - {"/entrar/"}):
            for metodo in ("get", "post"):
                with self.subTest(ruta=ruta, metodo=metodo):
                    pedir = getattr(self.client, metodo)
                    respuesta = pedir(self.direccion(ruta), follow=True)
                    self.assertTrue(respuesta.redirect_chain)
                    self.assertEqual(respuesta.redirect_chain[-1][0].split("?")[0], "/entrar/")

    def test_sin_permisos_no_hay_contactos(self):
        self.assertResponde(self.sin_permisos, PARA_CUALQUIER_CUENTA, 200, 302)
        # Como si no existieran: 403 revelaría que ese contacto está ahí.
        self.assertResponde(
            self.sin_permisos, SEGUN_PERMISO | DE_ADMINISTRADOR_SOBRE_UN_CONTACTO, 404
        )
        self.assertResponde(self.sin_permisos, DE_ADMINISTRADOR | rutas_del_admin(), 403)

    def test_con_todos_los_permisos_se_usa_todo_salvo_lo_de_administrador(self):
        self.assertResponde(self.con_todos, PARA_CUALQUIER_CUENTA | SEGUN_PERMISO, 200, 302)
        self.assertResponde(
            self.con_todos,
            DE_ADMINISTRADOR_SOBRE_UN_CONTACTO | DE_ADMINISTRADOR | rutas_del_admin(),
            403,
        )

    def test_un_administrador_usa_todas(self):
        # El contacto no está eliminado y su foto es la actual: no hay nada que restaurar ni borrar.
        sin_objeto = {
            "/contactos/<int:contacto_id>/restaurar/",
            "/contactos/<int:contacto_id>/fotos/<uuid:foto_id>/borrar/",
        }
        self.assertResponde(self.admin, PROPIAS - sin_objeto, 200, 302)
        self.assertResponde(self.admin, sin_objeto, 404, 302)
