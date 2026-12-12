from django.test import Client, TestCase

from cuentas.models import Usuario
from cuentas.tests.utiles import CONTRASENA, crear_usuario

GENERICO = "Correo o contraseña incorrectos."
BLOQUEADA = "Cuenta bloqueada, contacta al administrador."


class EntrarTests(TestCase):
    def setUp(self):
        self.rosa = crear_usuario("rosa@example.com")

    def entrar(self, correo="rosa@example.com", contrasena=CONTRASENA, **extra):
        return self.client.post(
            "/entrar/", {"username": correo, "password": contrasena, **extra}
        )

    def test_lleva_al_listado(self):
        respuesta = self.entrar()
        self.assertRedirects(respuesta, "/contactos/")
        self.assertContains(self.client.get("/contactos/"), "rosa@example.com")

    def test_el_mensaje_es_identico_exista_o_no_el_correo(self):
        paginas = [
            self.entrar(contrasena="incorrecta"),
            self.entrar(correo="nadie@example.com"),
        ]
        for pagina in paginas:
            self.assertContains(pagina, GENERICO)
            self.assertNotContains(pagina, BLOQUEADA)

    def test_una_cuenta_inactiva_ve_el_mensaje_generico(self):
        self.rosa.estado = Usuario.Estado.INACTIVO
        self.rosa.save()
        self.assertContains(self.entrar(), GENERICO)

    def test_el_aviso_de_bloqueo_exige_la_contrasena_correcta(self):
        for _ in range(5):
            self.assertContains(self.entrar(contrasena="incorrecta"), GENERICO)
        self.assertContains(self.entrar(contrasena="incorrecta"), GENERICO)
        self.assertContains(self.entrar(), BLOQUEADA)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_vuelve_a_la_pagina_pedida(self):
        self.assertRedirects(
            self.entrar(next="/contactos/?pagina=2"), "/contactos/?pagina=2"
        )

    def test_no_redirige_a_otro_sitio(self):
        self.assertRedirects(self.entrar(next="https://malicioso.example/"), "/contactos/")

    def test_con_sesion_abierta_redirige_al_listado(self):
        self.client.force_login(self.rosa)
        self.assertRedirects(self.client.get("/entrar/"), "/contactos/")

    def test_la_contrasena_no_vuelve_en_la_pagina(self):
        self.assertNotContains(self.entrar(contrasena="Clave-Mal-Escrita"), "Clave-Mal-Escrita")

    def test_exige_csrf(self):
        estricto = Client(enforce_csrf_checks=True)
        datos = {"username": "rosa@example.com", "password": CONTRASENA}
        self.assertContains(
            estricto.post("/entrar/", datos), "El formulario caducó", status_code=403
        )


class SalirTests(TestCase):
    def setUp(self):
        self.client.force_login(crear_usuario())

    def test_cierra_la_sesion(self):
        self.assertRedirects(self.client.post("/salir/"), "/entrar/")
        self.assertRedirects(self.client.get("/contactos/"), "/entrar/?next=/contactos/")

    def test_solo_acepta_post(self):
        self.assertEqual(self.client.get("/salir/").status_code, 405)
        self.assertEqual(self.client.get("/contactos/").status_code, 200)

    def test_exige_csrf(self):
        estricto = Client(enforce_csrf_checks=True)
        estricto.force_login(crear_usuario("otra@example.com"))
        self.assertEqual(estricto.post("/salir/").status_code, 403)
