from datetime import UTC, datetime
from unittest.mock import patch

from django.test import TestCase

from contactos import services
from contactos.tests.utiles import datos_de_contacto, fotos_en_memoria
from cuentas.tests.utiles import crear_admin, crear_usuario


@fotos_en_memoria
class HistorialTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()
        self.admin = crear_admin()
        # 02:30 en UTC es la noche anterior en Lima.
        creacion = datetime(2026, 3, 5, 2, 30, tzinfo=UTC)
        with patch("django.utils.timezone.now", return_value=creacion):
            self.contacto = services.crear_contacto(
                **datos_de_contacto(), usuario=self.usuario, ip="198.51.100.9"
            )
        self.ruta = f"/contactos/{self.contacto.pk}/historial/"
        self.client.force_login(self.admin)

    def editar(self, **cambios):
        datos = datos_de_contacto(**{"foto": None, **cambios})
        services.editar_contacto(
            self.contacto.pk, **datos, usuario=self.admin, ip="203.0.113.5"
        )

    def filas(self, posicion=0):
        entrada = self.client.get(self.ruta).context["entradas"][posicion]
        return {fila["etiqueta"]: fila for fila in entrada["filas"]}

    def test_muestra_quien_cuando_en_lima_desde_donde_y_que(self):
        pagina = self.client.get(self.ruta)
        self.assertContains(pagina, "04/03/2026 21:30:00 (hora de Lima)")
        self.assertContains(pagina, "usuario@example.com")
        self.assertContains(pagina, "198.51.100.9")
        self.assertContains(pagina, "Crear")

    def test_al_crear_no_hay_estado_anterior(self):
        filas = self.filas()
        self.assertEqual(filas["DNI"]["antes"], [""])
        self.assertEqual(filas["DNI"]["despues"], ["12345678"])
        self.assertEqual(filas["Teléfonos"]["despues"], ["+51987654321 (Móvil, PE)"])
        self.assertEqual(filas["Correos"]["despues"], ["rosa@example.com"])

    def test_al_editar_muestra_el_estado_completo_y_marca_lo_que_cambio(self):
        self.editar(correos=["rosa@example.com", "otra@example.com"])
        filas = self.filas()
        self.assertEqual(filas["Correos"]["antes"], ["rosa@example.com"])
        self.assertEqual(filas["Correos"]["despues"], ["rosa@example.com", "otra@example.com"])
        self.assertEqual(filas["Nombres"]["antes"], ["Rosa"])
        cambiadas = [etiqueta for etiqueta, fila in filas.items() if fila["cambio"]]
        self.assertEqual(cambiadas, ["Correos"])

    def test_lee_los_registros_con_datos_que_ya_no_se_usan(self):
        estado = services.estado_completo(self.contacto)
        del estado["dni"]
        antiguo = {
            **estado,
            "tipo": "ambos",
            "tipo_documento": "dni",
            "numero_documento": "12345678",
        }
        self.contacto.auditoria.create(
            accion="editar",
            datos_antes=antiguo,
            datos_despues=antiguo,
            usuario=self.admin,
            ip="203.0.113.5",
        )
        filas = self.filas()
        self.assertEqual(filas["DNI"]["despues"], ["12345678"])
        self.assertEqual(filas["Tipo"]["despues"], ["Cliente y proveedor"])

    def test_incluye_la_eliminacion_y_sigue_visible_despues(self):
        services.eliminar_contacto(self.contacto.pk, usuario=self.admin, ip="203.0.113.5")
        pagina = self.client.get(self.ruta)
        self.assertEqual(pagina.status_code, 200)
        fila = self.filas()["Eliminado"]
        self.assertEqual(fila["antes"], ["No"])
        self.assertRegex(fila["despues"][0], r"^\d\d/\d\d/\d{4} \d\d:\d\d$")

    def test_muestra_el_mas_reciente_primero_y_solo_lo_de_ese_contacto(self):
        services.crear_contacto(
            **datos_de_contacto(dni="87654321"), usuario=self.admin, ip="203.0.113.5"
        )
        self.editar(nombres="Ana")
        entradas = self.client.get(self.ruta).context["entradas"]
        acciones = [entrada["registro"].accion for entrada in entradas]
        self.assertEqual(acciones, ["editar", "crear"])

    def test_solo_lo_ve_un_administrador(self):
        ficha = f"/contactos/{self.contacto.pk}/"
        self.assertContains(self.client.get(ficha), self.ruta)
        self.client.force_login(self.usuario)
        self.assertNotContains(self.client.get(ficha), self.ruta)
        self.assertEqual(self.client.get(self.ruta).status_code, 403)

    def test_un_contacto_inexistente_responde_404(self):
        self.assertEqual(self.client.get("/contactos/999999/historial/").status_code, 404)
