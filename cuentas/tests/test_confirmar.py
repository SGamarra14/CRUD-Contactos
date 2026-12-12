import json

from django.test import TestCase
from django.utils import timezone

from cuentas.models import AuditoriaCuenta, Usuario
from cuentas.tests.utiles import crear_admin, crear_usuario
from cuentas.views import OPERACIONES

HTMX = {"HX-Request": "true"}


class ConfirmarTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.client.force_login(self.admin)

    def confirmar(self, cuenta, operacion, **opciones):
        return self.client.get(f"/usuarios/{cuenta.pk}/confirmar/{operacion}/", **opciones)

    def operar(self, cuenta, operacion):
        return self.client.post(f"/usuarios/{cuenta.pk}/{operacion}/", headers=HTMX)

    def aviso(self, respuesta):
        self.assertEqual(respuesta.status_code, 204)
        return json.loads(respuesta["HX-Trigger"])["aviso"]

    def test_cada_operacion_explica_su_consecuencia_y_no_cambia_nada(self):
        activa = crear_usuario(first_name="Rosa", last_name="Quispe")
        bloqueada = crear_usuario(
            "bloqueada@example.com", estado="bloqueado", bloqueado_at=timezone.now()
        )
        inactiva = crear_usuario("inactiva@example.com", estado="inactivo")
        otro_admin = crear_admin("otro@example.com")
        antes = list(Usuario.objects.values())
        for cuenta, operacion, consecuencia in [
            (activa, "bloquear", "Se cerrarán sus sesiones abiertas y no podrá entrar hasta"),
            (bloqueada, "desbloquear", "Podrá entrar otra vez"),
            (activa, "desactivar", "Se cerrarán sus sesiones abiertas y no podrá entrar."),
            (inactiva, "reactivar", "Podrá entrar otra vez"),
            (activa, "dar-admin", "Se retirarán los permisos"),
            (otro_admin, "quitar-admin", "No podrá ver ningún contacto hasta"),
        ]:
            for cabeceras in (HTMX, {}):
                with self.subTest(operacion=operacion, cabeceras=cabeceras):
                    pagina = self.confirmar(cuenta, operacion, headers=cabeceras)
                    self.assertContains(pagina, consecuencia)
                    self.assertContains(pagina, cuenta.email)
                    self.assertContains(pagina, f'action="/usuarios/{cuenta.pk}/{operacion}/"')
                    self.assertNotContains(pagina, "Es tu propia cuenta")
        self.assertEqual(list(Usuario.objects.values()), antes)
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_confirmar_cierra_la_ventana_y_avisa(self):
        cuenta = crear_usuario()
        self.assertEqual(
            self.aviso(self.operar(cuenta, "bloquear")),
            {"texto": "Se bloqueó la cuenta y se cerraron sus sesiones.", "nivel": "success"},
        )
        cuenta.refresh_from_db()
        self.assertEqual(cuenta.estado, "bloqueado")

    def test_el_ultimo_administrador_activo_se_rechaza_con_el_motivo(self):
        for operacion in ("bloquear", "desactivar", "quitar-admin"):
            with self.subTest(operacion=operacion):
                self.assertEqual(self.confirmar(self.admin, operacion).status_code, 200)
                aviso = self.aviso(self.operar(self.admin, operacion))
                self.assertEqual(aviso["nivel"], "danger")
                self.assertIn("Es el último administrador activo.", aviso["texto"])
        self.assertFalse(AuditoriaCuenta.objects.exists())

    def test_sobre_la_cuenta_propia_avisa_antes_y_despues_cambia_toda_la_pagina(self):
        crear_admin("otra@example.com")
        for operacion, destino in (("quitar-admin", "/contactos/"), ("bloquear", "/entrar/")):
            with self.subTest(operacion=operacion):
                propia = crear_admin(f"{operacion}@example.com")
                self.client.force_login(propia)
                self.assertContains(self.confirmar(propia, operacion), "Es tu propia cuenta")
                respuesta = self.operar(propia, operacion)
                self.assertEqual((respuesta.status_code, respuesta["HX-Redirect"]), (204, destino))

    def test_lo_que_no_existe_o_no_corresponde_responde_404(self):
        cuenta = crear_usuario()
        for operacion in ("borrar", "desbloquear", "quitar-admin"):
            with self.subTest(operacion=operacion):
                self.assertEqual(self.confirmar(cuenta, operacion).status_code, 404)
        respuesta = self.client.get("/usuarios/999999/confirmar/bloquear/")
        self.assertEqual(respuesta.status_code, 404)

    def test_solo_se_muestra_por_get_y_a_un_administrador(self):
        cuenta = crear_usuario()
        ruta = f"/usuarios/{cuenta.pk}/confirmar/bloquear/"
        self.assertEqual(self.client.post(ruta).status_code, 405)
        self.client.force_login(cuenta)
        self.assertEqual(self.client.get(ruta).status_code, 403)
        cuenta.refresh_from_db()
        self.assertEqual(cuenta.estado, "activo")

    def test_el_listado_ofrece_a_cada_cuenta_lo_que_le_corresponde(self):
        cuenta = crear_usuario(estado="inactivo")
        pagina = self.client.get("/usuarios/")
        esperadas = {
            self.admin.pk: {"bloquear", "desactivar", "quitar-admin"},
            cuenta.pk: {"reactivar", "dar-admin"},
        }
        for pk, operaciones in esperadas.items():
            for operacion in OPERACIONES:
                with self.subTest(cuenta=pk, operacion=operacion):
                    enlace = f'href="/usuarios/{pk}/confirmar/{operacion}/"'
                    self.assertContains(pagina, enlace, count=int(operacion in operaciones))
            for pantalla in ("editar", "permisos", "contrasena"):
                self.assertContains(pagina, f'href="/usuarios/{pk}/{pantalla}/"')
