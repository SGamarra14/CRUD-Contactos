"""El tipo de un contacto lo da su tablero y no cambia, aunque alguien lo envíe a mano."""
from django.test import TestCase

from contactos import services
from contactos.models import AuditoriaContacto, Contacto
from contactos.tests.utiles import (
    crear_editor,
    datos_de_contacto,
    formulario_enviado,
    foto,
    fotos_en_memoria,
    fotos_guardadas,
)
from cuentas.tests.utiles import crear_admin

MENSAJE = "El tipo de un contacto no se puede cambiar."


@fotos_en_memoria
class TipoFijoTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        # Puede todo en ambos tipos: lo que se rechaza es el cambio, no la falta de permiso.
        self.cuentas = (crear_editor(), self.admin)
        self.contacto = services.crear_contacto(
            **datos_de_contacto(), usuario=self.admin, ip="198.51.100.9"
        )
        self.editar = f"/contactos/{self.contacto.pk}/editar/"

    def todo(self):
        return (
            [services.estado_completo(c) for c in Contacto.todos.order_by("pk")],
            AuditoriaContacto.objects.count(),
            sorted(fotos_guardadas()),
        )

    def test_otro_tipo_se_rechaza_completo_al_editar_y_al_crear(self):
        antes = self.todo()
        rutas = (self.editar, "/contactos/cliente/nuevo/")
        for cuenta in self.cuentas:
            self.client.force_login(cuenta)
            for ruta in rutas:
                for tipo in ("proveedor", "ambos", "", "Cliente"):
                    with self.subTest(cuenta=cuenta.email, ruta=ruta, tipo=tipo):
                        envio = formulario_enviado(tipo=tipo, nombres="Otra", foto=foto())
                        respuesta = self.client.post(ruta, envio)
                        self.assertContains(respuesta, MENSAJE)
                        self.assertEqual(self.todo(), antes)

    def test_el_mismo_tipo_si_se_guarda(self):
        for cuenta in self.cuentas:
            with self.subTest(cuenta=cuenta.email):
                self.client.force_login(cuenta)
                nombre = "Ana" if cuenta == self.admin else "Luisa"
                envio = formulario_enviado(tipo="cliente", nombres=nombre, foto=None)
                self.assertRedirects(
                    self.client.post(self.editar, envio), f"/contactos/{self.contacto.pk}/"
                )
                self.contacto.refresh_from_db()
                self.assertEqual((self.contacto.nombres, self.contacto.tipo), (nombre, "cliente"))
