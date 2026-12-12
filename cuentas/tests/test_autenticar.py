from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from django.contrib.sessions.models import Session
from django.db import connection
from django.test import Client, TestCase, TransactionTestCase

from cuentas import services
from cuentas.models import AuditoriaCuenta, Usuario
from cuentas.services import Acceso
from cuentas.tests.utiles import CONTRASENA, crear_admin, crear_usuario


def intentar(contrasena, correo="rosa@example.com"):
    acceso, _ = services.autenticar(correo=correo, contrasena=contrasena, ip="203.0.113.5")
    return acceso


class AutenticarTests(TestCase):
    def setUp(self):
        self.rosa = crear_usuario("rosa@example.com")

    def fallar(self, veces):
        for _ in range(veces):
            self.assertEqual(intentar("incorrecta"), Acceso.RECHAZADO)
        self.rosa.refresh_from_db()

    def test_acepta_los_datos_correctos_sin_distinguir_mayusculas_en_el_correo(self):
        acceso, cuenta = services.autenticar(
            correo=" Rosa@Example.com ", contrasena=CONTRASENA, ip="203.0.113.5"
        )
        self.assertEqual((acceso, cuenta), (Acceso.CORRECTO, self.rosa))

    def test_el_cuarto_fallo_no_bloquea(self):
        self.fallar(4)
        self.assertEqual(self.rosa.estado, Usuario.Estado.ACTIVO)
        self.assertEqual(self.rosa.intentos_fallidos, 4)

    def test_el_quinto_fallo_bloquea_cierra_sesiones_y_queda_registrado(self):
        Client().force_login(self.rosa)
        self.fallar(5)
        self.assertEqual(self.rosa.estado, Usuario.Estado.BLOQUEADO)
        self.assertFalse(self.rosa.is_active)
        self.assertIsNotNone(self.rosa.bloqueado_at)
        self.assertFalse(Session.objects.exists())
        registro = AuditoriaCuenta.objects.get(cuenta=self.rosa)
        self.assertEqual(
            (registro.accion, registro.origen, registro.actor, registro.ip),
            ("bloquear", "sistema", None, "203.0.113.5"),
        )

    def test_entrar_bien_reinicia_el_contador(self):
        self.fallar(4)
        self.assertEqual(intentar(CONTRASENA), Acceso.CORRECTO)
        self.fallar(4)
        self.assertEqual(self.rosa.estado, Usuario.Estado.ACTIVO)

    def test_una_cuenta_bloqueada_solo_se_revela_con_la_contrasena_correcta(self):
        self.fallar(5)
        self.assertEqual(intentar("incorrecta"), Acceso.RECHAZADO)
        self.assertEqual(intentar(CONTRASENA), Acceso.BLOQUEADA)
        self.rosa.refresh_from_db()
        self.assertEqual(self.rosa.intentos_fallidos, 5)

    def test_una_cuenta_inactiva_no_entra_ni_pasa_a_bloqueada(self):
        self.rosa.estado = Usuario.Estado.INACTIVO
        self.rosa.save()
        self.assertEqual(intentar(CONTRASENA), Acceso.RECHAZADO)
        self.fallar(6)
        self.assertEqual(self.rosa.estado, Usuario.Estado.INACTIVO)
        self.assertEqual(self.rosa.intentos_fallidos, 0)

    def test_un_correo_inexistente_se_rechaza_y_calcula_un_hash_igualmente(self):
        with patch.object(services, "make_password") as calcular_hash:
            self.assertEqual(intentar("x", correo="nadie@example.com"), Acceso.RECHAZADO)
        calcular_hash.assert_called_once()

    def test_el_bloqueo_automatico_alcanza_al_ultimo_administrador(self):
        admin = crear_admin()
        for _ in range(5):
            intentar("incorrecta", correo=admin.email)
        admin.refresh_from_db()
        self.assertEqual(admin.estado, Usuario.Estado.BLOQUEADO)


class IntentosSimultaneosTests(TransactionTestCase):
    def test_cada_intento_simultaneo_cuenta(self):
        rosa = crear_usuario("rosa@example.com")

        def fallar(_):
            try:
                return intentar("incorrecta")
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=4) as hilos:
            list(hilos.map(fallar, range(4)))
        rosa.refresh_from_db()
        self.assertEqual(rosa.intentos_fallidos, 4)
