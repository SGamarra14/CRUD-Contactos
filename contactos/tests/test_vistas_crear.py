from django.test import TestCase
from django.utils import timezone

from contactos.models import AuditoriaContacto, Contacto
from contactos.tests.utiles import (
    crear_editor,
    filas,
    formulario_enviado,
    foto,
    fotos_en_memoria,
    guardar_contacto,
)


@fotos_en_memoria
class CrearTests(TestCase):
    def setUp(self):
        self.usuario = crear_editor()
        self.client.force_login(self.usuario)

    def enviar(self, **cambios):
        return self.client.post("/contactos/cliente/nuevo/", formulario_enviado(**cambios))

    def test_el_formulario_empieza_con_una_fila_de_cada_medio(self):
        pagina = self.client.get("/contactos/cliente/nuevo/")
        self.assertContains(pagina, 'name="telefonos-0-numero"')
        self.assertContains(pagina, 'name="correos-0-email"')
        self.assertContains(pagina, 'enctype="multipart/form-data"')

    def test_el_tipo_es_el_del_tablero_y_no_se_elige(self):
        for tipo in ("cliente", "proveedor"):
            with self.subTest(tipo=tipo):
                ruta = f"/contactos/{tipo}/nuevo/"
                pagina = self.client.get(ruta)
                self.assertContains(pagina, f"Nuevo {tipo}")
                self.assertContains(pagina, f'href="/contactos/{tipo}/">Cancelar<')
                self.assertNotContains(pagina, 'name="tipo"')
                self.client.post(ruta, formulario_enviado())
                self.assertEqual(Contacto.objects.filter(tipo=tipo).count(), 1)
                self.assertEqual(AuditoriaContacto.objects.first().datos_despues["tipo"], tipo)

    def test_ya_no_existe_una_direccion_sin_tablero(self):
        self.assertEqual(self.client.get("/contactos/nuevo/").status_code, 404)

    def test_crea_el_contacto_y_muestra_su_ficha(self):
        respuesta = self.enviar(
            **filas(
                "telefonos",
                {"numero": "987 654 321", "tipo": "movil"},
                {"numero": "01 4567890", "tipo": "fijo"},
            ),
            **filas("correos", {"email": "Rosa@Example.com"}, {"email": "ventas@example.com"}),
        )
        contacto = Contacto.objects.get()
        self.assertRedirects(respuesta, f"/contactos/{contacto.pk}/")
        pagina = self.client.get(f"/contactos/{contacto.pk}/")
        esperados = (
            "Rosa Quispe",
            "Cliente",
            "12345678",
            "+51987654321",
            "+5114567890",
            "rosa@example.com",
            "ventas@example.com",
        )
        for texto in esperados:
            self.assertContains(pagina, texto)

    def test_la_auditoria_guarda_quien_y_la_ip_de_la_peticion(self):
        self.client.post("/contactos/cliente/nuevo/", formulario_enviado(), REMOTE_ADDR="203.0.113.5")
        registro = AuditoriaContacto.objects.get()
        self.assertEqual((registro.usuario, registro.ip), (self.usuario, "203.0.113.5"))

    def test_con_errores_no_guarda_y_conserva_lo_ingresado(self):
        respuesta = self.enviar(
            nombres="R2",
            dni="123",
            **filas("telefonos", {"numero": "999", "tipo": "fijo"}),
        )
        self.assertContains(respuesta, "Usa solo letras")
        self.assertContains(respuesta, "El DNI tiene 8 dígitos.")
        self.assertContains(respuesta, "El número no existe")
        self.assertContains(respuesta, 'value="Quispe"')
        self.assertContains(respuesta, 'value="999"')
        self.assertContains(respuesta, "Vuelve a elegir la foto")
        self.assertFalse(Contacto.objects.exists())

    def test_indica_lo_que_falta(self):
        casos = {
            "Selecciona una foto.": {"foto": None},
            "Agrega al menos un teléfono.": {"telefonos-0-DELETE": "on"},
            "Agrega al menos un correo.": {"correos-0-DELETE": "on"},
        }
        for mensaje, cambios in casos.items():
            with self.subTest(mensaje):
                self.assertContains(self.enviar(**cambios), mensaje)
        self.assertFalse(Contacto.objects.exists())

    def test_rechaza_una_foto_con_extension_falsa(self):
        respuesta = self.enviar(foto=foto(b"esto es texto"))
        self.assertContains(respuesta, "no es una foto JPG, PNG o WebP")

    def test_lo_ingresado_se_muestra_como_texto_y_no_como_html(self):
        respuesta = self.enviar(nombres="<script>alert(1)</script>")
        self.assertNotContains(respuesta, "<script>alert(1)")


class ListadoTests(TestCase):
    def setUp(self):
        self.usuario = crear_editor()
        self.client.force_login(self.usuario)

    def test_pagina_de_20_en_20_por_apellidos_sin_repetir_ni_omitir(self):
        for i in range(45):
            guardar_contacto(
                self.usuario,
                apellidos="Igual" if i % 2 else "Otro",
                dni=f"400000{i:02}",
            )
        vistos = []
        for numero in (1, 2, 3):
            pagina = self.client.get(f"/contactos/cliente/?pagina={numero}").context["pagina"]
            vistos += [c.pk for c in pagina]
        self.assertEqual(vistos, [c.pk for c in Contacto.objects.all()])
        self.assertEqual(len(set(vistos)), 45)

    def test_una_pagina_inexistente_no_falla(self):
        guardar_contacto(self.usuario)
        for valor in ("0", "999", "abc"):
            with self.subTest(valor=valor):
                self.assertContains(self.client.get(f"/contactos/cliente/?pagina={valor}"), "Quispe")

    def test_no_muestra_los_eliminados(self):
        contacto = guardar_contacto(self.usuario, deleted_at=timezone.now())
        self.assertNotContains(self.client.get("/contactos/cliente/"), "Quispe")
        self.assertEqual(self.client.get(f"/contactos/{contacto.pk}/").status_code, 404)
