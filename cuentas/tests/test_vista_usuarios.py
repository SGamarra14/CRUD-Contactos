from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from cuentas import services
from cuentas.tests.utiles import crear_admin, crear_usuario

LISTADO = "/usuarios/"


class UsuariosTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.client.force_login(self.admin)

    # --- Listado ---

    def test_muestra_nombre_correo_rol_estado_y_permisos(self):
        crear_usuario(
            "rosa@example.com",
            first_name="Rosa",
            last_name="Quispe",
            permisos=["ver_cliente", "editar_cliente", "ver_proveedor"],
        )
        crear_usuario("luis@example.com", estado="inactivo")
        pagina = self.client.get(LISTADO)
        for texto in (
            "Rosa Quispe",
            "rosa@example.com",
            "Cliente: ver, editar. Proveedor: ver.",
            'data-label="Rol">Usuario',
            '<span class="etiqueta etiqueta-gris">Inactivo</span>',
            '<td data-label="Permisos">Ninguno</td>',
            '<span class="etiqueta etiqueta-marino">Administrador</span>',
            '<td data-label="Permisos">Todos</td>',
            "3 cuentas",
        ):
            with self.subTest(texto=texto):
                self.assertContains(pagina, texto)

    def test_pagina_de_20_en_20_por_correo_sin_repetir_ni_omitir(self):
        correos = [f"u{i:02}@example.com" for i in range(25)]
        for correo in correos:
            crear_usuario(correo)
        vistos = []
        for numero in (1, 2):
            pagina = self.client.get(f"{LISTADO}?pagina={numero}").context["pagina"]
            vistos += [cuenta.email for cuenta in pagina]
        self.assertEqual(vistos, ["admin@example.com", *correos])

    def test_las_consultas_no_aumentan_con_las_cuentas(self):
        crear_usuario(permisos=["ver_cliente"])
        with CaptureQueriesContext(connection) as con_pocas:
            self.client.get(LISTADO)
        for i in range(10):
            crear_usuario(f"u{i}@example.com", permisos=["ver_cliente"])
        with self.assertNumQueries(len(con_pocas)):
            self.client.get(LISTADO)

    # --- Página de una cuenta ---

    def test_la_pagina_muestra_sus_datos_y_enlaza_sus_permisos(self):
        cuenta = crear_usuario(
            first_name="Rosa",
            last_name="Quispe",
            permisos=["ver_proveedor"],
            estado="bloqueado",
            bloqueado_at=timezone.now(),
            intentos_fallidos=5,
        )
        pagina = self.client.get(f"{LISTADO}{cuenta.pk}/")
        for texto in (
            "Rosa Quispe",
            "usuario@example.com",
            "Proveedor: ver.",
            "Bloqueado desde el",
            "Nunca",
            f'href="/usuarios/{cuenta.pk}/permisos/"',
        ):
            with self.subTest(texto=texto):
                self.assertContains(pagina, texto)

    def test_enlaza_las_auditorias_solo_de_esa_cuenta(self):
        cuenta, otra = crear_usuario(), crear_usuario("otra@example.com")
        contexto = {"actor": self.admin, "ip": "198.51.100.9"}
        for c in (cuenta, otra):
            services.asignar_permisos(c.pk, ["ver_cliente"], **contexto)
            services.bloquear(c.pk, **contexto)
        pagina = self.client.get(f"{LISTADO}{cuenta.pk}/")
        for modelo in ("auditoriacuenta", "auditoriapermisos"):
            with self.subTest(modelo=modelo):
                ruta = f"/admin/cuentas/{modelo}/?cuenta__id__exact={cuenta.pk}"
                self.assertContains(pagina, f'href="{ruta}"')
                registros = self.client.get(ruta).context["cl"].result_list
                self.assertEqual([r.cuenta for r in registros], [cuenta])

    def test_una_cuenta_inexistente_responde_404(self):
        self.assertEqual(self.client.get(f"{LISTADO}999999/").status_code, 404)

    # --- Acceso ---

    def test_un_usuario_normal_recibe_403_y_no_ve_el_menu(self):
        cuenta = crear_usuario(permisos=["ver_cliente"])
        self.assertContains(self.client.get("/contactos/cliente/"), 'href="/usuarios/"')
        self.client.force_login(cuenta)
        for ruta in (LISTADO, f"{LISTADO}{cuenta.pk}/", f"{LISTADO}999999/"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(ruta).status_code, 403)
        pagina = self.client.get("/contactos/cliente/")
        self.assertNotContains(pagina, "/usuarios/")
        self.assertNotContains(pagina, "/admin/")
