import re

from django.test import TestCase

from contactos.models import Contacto
from contactos.tests.utiles import guardar_contacto
from cuentas.tests.utiles import crear_admin, crear_usuario

SIN_TABLEROS = "No tienes tableros asignados"


class TablerosTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = crear_admin()
        guardar_contacto(cls.admin, apellidos="Clientela")
        guardar_contacto(cls.admin, apellidos="Proveeduría", tipo="proveedor")

    def entrar(self, *permisos):
        usuario = crear_usuario(f"con-{len(permisos)}@example.com", permisos=permisos)
        self.client.force_login(usuario)

    def buscar(self, tipo, texto):
        return self.client.post(f"/contactos/{tipo}/buscar/", {"texto": texto}, follow=True)

    # --- Entrada ---

    def test_el_inicio_lleva_al_primer_tablero_que_puede_ver(self):
        casos = {
            ("ver_proveedor",): "/contactos/proveedor/",
            ("ver_proveedor", "ver_cliente"): "/contactos/cliente/",
        }
        for permisos, tablero in casos.items():
            with self.subTest(permisos=permisos):
                self.entrar(*permisos)
                self.assertRedirects(self.client.get("/contactos/"), tablero)
        self.client.force_login(self.admin)
        self.assertRedirects(self.client.get("/contactos/"), "/contactos/cliente/")

    def test_sin_tableros_lo_explica_y_no_muestra_nada(self):
        # Agregar sin ver es una combinación inválida: no concede nada.
        for permisos in ((), ("agregar_cliente",)):
            with self.subTest(permisos=permisos):
                self.entrar(*permisos)
                pagina = self.client.get("/contactos/")
                self.assertContains(pagina, SIN_TABLEROS)
                self.assertNotContains(pagina, "/contactos/cliente/")
                self.assertNotContains(pagina, "/contactos/proveedor/")

    def test_un_tablero_no_visible_o_inexistente_responde_404(self):
        self.entrar("ver_cliente")
        for tipo in ("proveedor", "cliente_y_proveedor", "Cliente"):
            with self.subTest(tipo=tipo):
                self.assertEqual(self.client.get(f"/contactos/{tipo}/").status_code, 404)
                self.assertEqual(self.buscar(tipo, "a").status_code, 404)

    # --- Contenido ---

    def test_cada_tablero_muestra_y_cuenta_solo_los_suyos(self):
        for i in range(21):
            guardar_contacto(self.admin, dni=f"400000{i:02}")
        self.client.force_login(self.admin)
        clientes = self.client.get("/contactos/cliente/?pagina=1")
        self.assertEqual(clientes.context["pagina"].paginator.count, 22)
        self.assertContains(clientes, "<h1 class=\"h3 mb-0\">Clientes</h1>", html=True)
        self.assertNotContains(clientes, "Proveeduría")
        # Una página que solo existe en el otro tablero muestra la última de este.
        proveedores = self.client.get("/contactos/proveedor/?pagina=2")
        self.assertEqual(proveedores.context["pagina"].paginator.count, 1)
        self.assertEqual(proveedores.context["pagina"].paginator.num_pages, 1)
        self.assertContains(proveedores, "Proveeduría")
        self.assertNotContains(proveedores, "Clientela")

    def test_la_busqueda_de_un_tablero_no_pasa_al_otro(self):
        self.client.force_login(self.admin)
        self.assertNotContains(self.buscar("cliente", "nadie"), "Clientela")
        proveedores = self.client.get("/contactos/proveedor/")
        self.assertContains(proveedores, "Proveeduría")
        self.assertNotContains(proveedores, "nadie")
        # Y cada uno conserva la suya.
        self.buscar("proveedor", "prov")
        self.assertContains(self.client.get("/contactos/cliente/"), 'value="nadie"')
        self.assertContains(self.client.get("/contactos/proveedor/"), 'value="prov"')

    # --- Menú y botones ---

    def test_el_menu_solo_muestra_los_tableros_visibles(self):
        self.entrar("ver_cliente")
        pagina = self.client.get("/contactos/cliente/")
        self.assertContains(pagina, 'href="/contactos/cliente/"')
        self.assertNotContains(pagina, "roveedor")
        self.client.force_login(self.admin)
        pagina = self.client.get("/contactos/cliente/")
        self.assertContains(pagina, 'href="/contactos/proveedor/"')

    def test_el_boton_de_nuevo_depende_del_permiso_de_ese_tipo(self):
        self.entrar("ver_cliente", "ver_proveedor", "agregar_proveedor")
        self.assertNotContains(self.client.get("/contactos/cliente/"), "/nuevo/")
        pagina = self.client.get("/contactos/proveedor/")
        self.assertContains(pagina, 'href="/contactos/proveedor/nuevo/"')
        self.assertContains(pagina, "Nuevo proveedor")

    # --- Pestañas y tabla ---

    def pestanas(self, pagina):
        return re.findall(r'nav-link( active)?" href="([^"]+)"[^>]*><i', pagina.content.decode())

    def test_hay_una_pestana_por_cada_tipo_visible(self):
        self.entrar("ver_cliente")
        pagina = self.client.get("/contactos/cliente/")
        self.assertEqual(self.pestanas(pagina), [(" active", "/contactos/cliente/")])
        self.client.force_login(self.admin)
        pagina = self.client.get("/contactos/proveedor/")
        esperadas = [("", "/contactos/cliente/"), (" active", "/contactos/proveedor/")]
        self.assertEqual(self.pestanas(pagina), esperadas)

    def test_una_fila_muestra_el_primer_telefono_y_correo_y_cuantos_faltan(self):
        contacto = guardar_contacto(self.admin, apellidos="Zárate", dni="87654321", tipo="proveedor")
        for numero in ("+51987654321", "+51987654322", "+51987654323"):
            contacto.telefonos.create(numero=numero, pais="PE", tipo="movil")
        contacto.correos.create(email="uno@example.com")
        self.client.force_login(self.admin)
        pagina = self.client.get("/contactos/proveedor/")
        for texto in (">RZ<", "Zárate, Rosa", "DNI 87654321", "+51 987 654 321", "uno@example.com"):
            with self.subTest(texto=texto):
                self.assertContains(pagina, texto)
        self.assertNotContains(pagina, "654 322")
        self.assertContains(pagina, ">+2<", count=1)
        self.assertNotContains(pagina, ">+0<")

    def test_vacio_y_sin_coincidencias_se_explican_distinto(self):
        Contacto.objects.filter(tipo="cliente").delete()
        self.client.force_login(self.admin)
        pagina = self.client.get("/contactos/cliente/")
        self.assertContains(pagina, "Todavía no hay clientes.")
        self.assertNotContains(pagina, "<table")
        pagina = self.buscar("cliente", "nadie")
        self.assertContains(pagina, "Ningún contacto coincide con «nadie».")
        self.assertNotContains(pagina, "Todavía no hay")
