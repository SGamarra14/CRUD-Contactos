from django.test import TestCase

from cuentas.models import AuditoriaPermisos
from cuentas.tests.utiles import crear_admin, crear_usuario


class PantallaDePermisosTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.cuenta = crear_usuario()
        self.ruta = f"/usuarios/{self.cuenta.pk}/permisos/"
        self.client.force_login(self.admin)

    def guardar(self, *codigos):
        return self.client.post(self.ruta, {"permisos": codigos})

    def asignados(self):
        return set(self.cuenta.user_permissions.values_list("codename", flat=True))

    def marcadas(self, respuesta):
        return {
            casilla["codigo"]
            for fila in respuesta.context["formulario"].filas()
            for casilla in fila["casillas"]
            if casilla["marcada"]
        }

    def test_una_cuenta_nueva_no_tiene_casillas_marcadas(self):
        pagina = self.client.get(self.ruta)
        self.assertContains(pagina, "usuario@example.com")
        self.assertContains(pagina, 'type="checkbox"', count=8)
        self.assertNotContains(pagina, "checked")

    def test_guarda_registra_y_vuelve_a_mostrar_lo_marcado(self):
        respuesta = self.guardar("ver_cliente", "agregar_cliente")
        self.assertRedirects(respuesta, self.ruta)
        self.assertEqual(self.asignados(), {"ver_cliente", "agregar_cliente"})
        pagina = self.client.get(self.ruta)
        self.assertEqual(self.marcadas(pagina), self.asignados())
        self.assertContains(pagina, " checked", count=2)
        registro = AuditoriaPermisos.objects.get()
        self.assertEqual((registro.actor, registro.ip), (self.admin, "127.0.0.1"))

    def test_sin_marcar_nada_se_retiran_todos(self):
        self.guardar("ver_cliente")
        self.guardar()
        self.assertEqual(self.asignados(), set())

    def test_rechaza_una_accion_sin_ver_y_conserva_lo_marcado(self):
        self.guardar("ver_proveedor")
        pagina = self.guardar("editar_cliente", "ver_proveedor")
        self.assertContains(
            pagina, "Para agregar, editar o eliminar clientes hay que marcar también ver."
        )
        self.assertEqual(self.marcadas(pagina), {"editar_cliente", "ver_proveedor"})
        self.assertEqual(self.asignados(), {"ver_proveedor"})

    def test_rechaza_un_permiso_desconocido(self):
        pagina = self.guardar("ver_cliente", "add_usuario")
        self.assertEqual(pagina.status_code, 200)
        self.assertIn("permisos", pagina.context["formulario"].errors)
        self.assertEqual(self.asignados(), set())

    def test_una_cuenta_de_administrador_no_tiene_matriz(self):
        ruta = f"/usuarios/{self.admin.pk}/permisos/"
        pagina = self.client.get(ruta)
        self.assertContains(pagina, "tiene todos los permisos")
        self.assertNotContains(pagina, "checkbox")
        respuesta = self.client.post(ruta, {"permisos": ["ver_cliente"]})
        self.assertContains(respuesta, "Un administrador ya tiene todos los permisos.")
        self.assertFalse(self.admin.user_permissions.exists())

    def test_una_cuenta_inexistente_responde_404(self):
        for metodo in (self.client.get, self.client.post):
            self.assertEqual(metodo("/usuarios/999999/permisos/").status_code, 404)

    def test_un_usuario_normal_no_puede_verla_ni_darse_permisos(self):
        self.client.force_login(self.cuenta)
        self.assertEqual(self.client.get(self.ruta).status_code, 403)
        self.assertEqual(self.guardar("ver_cliente").status_code, 403)
        self.assertEqual(self.asignados(), set())
        self.assertFalse(AuditoriaPermisos.objects.exists())

    def test_se_llega_desde_la_ficha_de_la_cuenta(self):
        ficha = self.client.get(f"/admin/cuentas/usuario/{self.cuenta.pk}/change/")
        self.assertContains(ficha, f'href="{self.ruta}"')
