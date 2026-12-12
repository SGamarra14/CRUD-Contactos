"""Lo que una persona no puede hacer no aparece en ninguna pantalla, ni escondido en el HTML."""
from django.test import TestCase

from contactos.permisos import Accion
from contactos.tests.utiles import guardar_contacto
from contactos.validadores import Tipo
from cuentas.tests.utiles import crear_admin, crear_usuario

HTMX = {"HX-Request": "true"}


class NadaNoPermitidoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        admin = crear_admin()
        cls.contactos = {tipo: guardar_contacto(admin, tipo=tipo) for tipo in Tipo}

    def huellas(self, accion, tipo):
        """Lo que delataría esa acción en el HTML: su dirección y su nombre."""
        ficha = f"/contactos/{self.contactos[tipo].pk}/"
        return {
            Accion.VER: [f"/contactos/{tipo}/", f'"{ficha}', tipo.label, tipo.plural],
            Accion.AGREGAR: [f"/contactos/{tipo}/nuevo/", f"Nuevo {tipo.label.lower()}"],
            Accion.EDITAR: [f"{ficha}editar/"],
            Accion.ELIMINAR: [f"{ficha}eliminar/"],
        }[accion]

    def pantallas(self, tipos):
        rutas = [f"/contactos/{tipo}/" for tipo in tipos]
        rutas += [f"/contactos/{self.contactos[tipo].pk}/" for tipo in tipos]
        for ruta in rutas:
            for cabeceras in ({}, HTMX):
                respuesta = self.client.get(ruta, headers=cabeceras)
                self.assertEqual(respuesta.status_code, 200)
                yield f"{ruta} {cabeceras}", respuesta.content.decode()

    def test_cada_accion_denegada_no_deja_rastro_y_las_demas_si(self):
        todas = {(accion, tipo) for accion in Accion for tipo in Tipo}
        for i, (accion, tipo) in enumerate(sorted(todas)):
            # Sin ver un tipo no se puede hacer nada con él.
            negadas = {(a, tipo) for a in Accion} if accion == Accion.VER else {(accion, tipo)}
            permisos = [f"{a}_{t}" for a, t in todas - negadas]
            self.client.force_login(crear_usuario(f"p{i}@example.com", permisos=permisos))
            visibles = [t for t in Tipo if (Accion.VER, t) not in negadas]
            paginas = dict(self.pantallas(visibles))
            todo = "".join(paginas.values())
            for a, t in todas:
                for huella in self.huellas(a, t):
                    with self.subTest(negada=f"{accion}_{tipo}", huella=huella):
                        self.assertEqual(huella in todo, (a, t) not in negadas)

    def test_quien_no_es_administrador_no_ve_lo_exclusivo_de_ellos(self):
        permisos = [f"{accion}_{tipo}" for accion in Accion for tipo in Tipo]
        self.client.force_login(crear_usuario("todo@example.com", permisos=permisos))
        exclusivo = ("Historial", "Eliminados", "Usuarios", "Auditoría", "Panel técnico", "/admin/")
        for nombre, html in self.pantallas(Tipo):
            for texto in exclusivo:
                with self.subTest(pantalla=nombre, texto=texto):
                    self.assertNotIn(texto, html)
