from django.test import TestCase

from cuentas import services
from cuentas.models import AuditoriaCuenta, AuditoriaPermisos
from cuentas.tests.utiles import crear_admin, crear_usuario

LISTADO = "/admin/cuentas/auditoriacuenta/"


class AdminAuditoriaCuentaTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.cuenta = crear_usuario()
        services.bloquear(self.cuenta.pk, actor=self.admin, ip="198.51.100.9")
        self.registro = AuditoriaCuenta.objects.get()
        self.ficha = f"{LISTADO}{self.registro.pk}/change/"
        self.client.force_login(self.admin)

    def test_muestra_quien_que_cuenta_y_desde_donde(self):
        pagina = self.client.get(LISTADO)
        for texto in ("Bloquear", "usuario@example.com", "admin@example.com", "198.51.100.9"):
            with self.subTest(texto=texto):
                self.assertContains(pagina, texto)
        self.assertEqual(self.client.get(self.ficha).status_code, 200)

    def test_el_historial_de_una_cuenta_muestra_solo_lo_suyo(self):
        otra = crear_usuario("otra@example.com")
        services.desactivar(otra.pk, actor=self.admin, ip="198.51.100.9")
        ruta = f"/admin/cuentas/usuario/{self.cuenta.pk}/history/"
        pagina = self.client.get(ruta, follow=True)
        self.assertEqual(list(pagina.context["cl"].result_list), [self.registro])

    def test_no_se_puede_agregar_editar_ni_borrar(self):
        antes = AuditoriaCuenta.objects.values().get()
        for ruta in (f"{LISTADO}add/", self.ficha, f"{LISTADO}{self.registro.pk}/delete/"):
            with self.subTest(ruta=ruta):
                datos = {"accion": "crear", "post": "yes"}
                self.assertEqual(self.client.post(ruta, datos).status_code, 403)
        datos = {"action": "delete_selected", "_selected_action": self.registro.pk, "post": "yes"}
        self.client.post(LISTADO, datos)
        self.assertEqual(AuditoriaCuenta.objects.values().get(), antes)

    def test_un_usuario_normal_no_puede_verla(self):
        self.client.force_login(crear_usuario("rosa@example.com"))
        for ruta in (LISTADO, self.ficha):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(ruta).status_code, 403)


class AdminAuditoriaPermisosTests(TestCase):
    listado = "/admin/cuentas/auditoriapermisos/"

    def setUp(self):
        self.admin = crear_admin()
        self.registro = AuditoriaPermisos.objects.create(
            cuenta=crear_usuario(),
            actor=self.admin,
            permisos_antes=["ver_cliente"],
            permisos_despues=["ver_cliente", "editar_cliente"],
            ip="198.51.100.9",
        )
        self.ficha = f"{self.listado}{self.registro.pk}/change/"
        self.client.force_login(self.admin)

    def test_muestra_quien_a_quien_desde_donde_y_el_antes_y_despues(self):
        esperados = (
            "usuario@example.com",
            "admin@example.com",
            "198.51.100.9",
            "Cliente: ver.",
            "Cliente: ver, editar.",
        )
        for ruta in (self.listado, self.ficha):
            pagina = self.client.get(ruta)
            for texto in esperados:
                with self.subTest(ruta=ruta, texto=texto):
                    self.assertContains(pagina, texto)

    def test_no_se_puede_agregar_editar_ni_borrar(self):
        borrar = f"{self.listado}{self.registro.pk}/delete/"
        for ruta in (f"{self.listado}add/", self.ficha, borrar):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.post(ruta, {"post": "yes"}).status_code, 403)

    def test_un_usuario_normal_no_puede_verla(self):
        self.client.force_login(crear_usuario("rosa@example.com"))
        for ruta in (self.listado, self.ficha):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(ruta).status_code, 403)
