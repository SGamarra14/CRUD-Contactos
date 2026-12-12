from datetime import timedelta

from django.conf import settings
from django.contrib.sessions.models import Session
from django.test import TestCase
from django.utils import timezone

from cuentas.models import Usuario
from cuentas.tests.utiles import CONTRASENA, crear_usuario


class SesionTests(TestCase):
    def setUp(self):
        self.rosa = crear_usuario("rosa@example.com")
        self.client.post("/entrar/", {"username": self.rosa.email, "password": CONTRASENA})

    def assertDentro(self):
        self.assertEqual(self.client.get("/contactos/").status_code, 200)

    def assertFuera(self):
        self.assertRedirects(self.client.get("/contactos/"), "/entrar/?next=/contactos/")

    def test_dura_al_menos_30_dias_sin_uso(self):
        self.assertGreaterEqual(settings.SESSION_COOKIE_AGE, 30 * 24 * 60 * 60)
        self.assertFalse(settings.SESSION_EXPIRE_AT_BROWSER_CLOSE)

    def test_se_mantiene_al_recargar_y_el_plazo_se_renueva_con_el_uso(self):
        # Como si quedara un solo día de los que tenía la sesión.
        Session.objects.update(expire_date=timezone.now() + timedelta(days=1))
        self.assertDentro()
        plazo = Session.objects.get().expire_date - timezone.now()
        self.assertGreater(plazo, timedelta(seconds=settings.SESSION_COOKIE_AGE - 60))

    def test_caduca_si_no_se_usa(self):
        Session.objects.update(expire_date=timezone.now() - timedelta(seconds=1))
        self.assertFuera()

    def test_bloquear_o_desactivar_la_cuenta_termina_la_sesion(self):
        for estado, fecha in (("bloqueado", timezone.now()), ("inactivo", None)):
            with self.subTest(estado=estado):
                self.client.force_login(self.rosa)
                self.assertDentro()
                Usuario.objects.filter(pk=self.rosa.pk).update(
                    estado=estado, is_active=False, bloqueado_at=fecha
                )
                self.assertFuera()
                Usuario.objects.filter(pk=self.rosa.pk).update(
                    estado="activo", is_active=True, bloqueado_at=None
                )

    def test_cambiar_la_contrasena_termina_la_sesion(self):
        self.assertDentro()
        self.rosa.set_password("Otra-Clave-Nueva-55")
        self.rosa.save()
        self.assertFuera()


class AccesoSinSesionTests(TestCase):
    def test_las_paginas_internas_llevan_al_inicio_de_sesion(self):
        for ruta in ("/contactos/", "/admin/", "/admin/cuentas/usuario/"):
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(ruta)
                self.assertEqual(respuesta.status_code, 302)
                self.assertIn("next=", respuesta["Location"])

    def test_la_raiz_tampoco_se_puede_ver(self):
        self.assertRedirects(self.client.get("/"), "/entrar/?next=/")
