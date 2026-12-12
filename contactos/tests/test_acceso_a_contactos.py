"""Qué responde cada ruta de un contacto según lo que la persona puede ver y hacer."""
from pathlib import PurePosixPath

from django.test import TestCase

from contactos import services, views
from contactos.models import AuditoriaContacto, Contacto
from contactos.tests.utiles import (
    datos_de_contacto,
    datos_editados,
    formulario_enviado,
    foto,
    fotos_en_memoria,
    fotos_guardadas,
)
from cuentas.tests.utiles import crear_admin, crear_usuario

IP = "198.51.100.9"
INEXISTENTE = 999999


@fotos_en_memoria
class AccesoAContactosTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.contacto = services.crear_contacto(**datos_de_contacto(), usuario=self.admin, ip=IP)
        self.foto_anterior = PurePosixPath(self.contacto.foto.name).stem
        # Una foto reemplazada, para probar también las rutas de fotos anteriores.
        services.editar_contacto(
            self.contacto.pk, **datos_editados(foto=foto()), usuario=self.admin, ip=IP
        )

    def entrar(self, *permisos):
        usuario = crear_usuario(f"con-{'-'.join(permisos)}@example.com", permisos=permisos)
        self.client.force_login(usuario)

    def rutas(self, contacto_id=None):
        base = f"/contactos/{contacto_id or self.contacto.pk}/"
        return {
            "ficha": base,
            "foto": f"{base}foto/",
            "editar": f"{base}editar/",
            "eliminar": f"{base}eliminar/",
            "historial": f"{base}historial/",
            "foto anterior": f"{base}fotos/{self.foto_anterior}/",
            "borrar foto": f"{base}fotos/{self.foto_anterior}/borrar/",
            "restaurar": f"{base}restaurar/",
        }

    def estados(self, metodo="get", contacto_id=None):
        # Un formulario completo, para que nada se rechace antes por datos inválidos.
        datos = formulario_enviado(nombres="Otra") if metodo == "post" else {}
        return {
            nombre: getattr(self.client, metodo)(ruta, datos).status_code
            for nombre, ruta in self.rutas(contacto_id).items()
        }

    def todo(self):
        return (
            [services.estado_completo(c) for c in Contacto.todos.order_by("pk")],
            AuditoriaContacto.objects.count(),
            sorted(fotos_guardadas()),
        )

    def eliminar(self):
        services.eliminar_contacto(self.contacto.pk, usuario=self.admin, ip=IP)

    # --- 404 y 403 ---

    def test_quien_no_ve_ese_tipo_recibe_lo_mismo_que_si_no_existiera(self):
        self.entrar("ver_proveedor", "agregar_proveedor", "editar_proveedor", "eliminar_proveedor")
        antes = self.todo()
        for metodo in ("get", "post"):
            with self.subTest(metodo=metodo):
                estados = self.estados(metodo)
                self.assertEqual(estados, self.estados(metodo, INEXISTENTE))
                # 405 es la respuesta de las rutas de solo lectura a cualquier POST.
                self.assertLessEqual(set(estados.values()), {404, 405})
        self.assertEqual(self.todo(), antes)

    def test_quien_solo_puede_ver_recibe_403_en_todo_lo_demas(self):
        self.entrar("ver_cliente")
        antes = self.todo()
        resto = ("editar", "eliminar", "historial", "foto anterior", "borrar foto", "restaurar")
        estados = self.estados()
        self.assertEqual(estados, {"ficha": 200, "foto": 200, **dict.fromkeys(resto, 403)})
        estados = self.estados("post")
        for nombre in ("editar", "eliminar", "borrar foto", "restaurar"):
            with self.subTest(ruta=nombre):
                self.assertEqual(estados[nombre], 403)
        self.assertEqual(self.todo(), antes)

    def test_ni_con_todos_los_permisos_se_llega_a_lo_exclusivo_del_administrador(self):
        self.entrar("ver_cliente", "agregar_cliente", "editar_cliente", "eliminar_cliente")
        estados = self.estados()
        for nombre in ("historial", "foto anterior", "borrar foto", "restaurar"):
            with self.subTest(ruta=nombre):
                self.assertEqual(estados[nombre], 403)

    def test_un_eliminado_no_existe_salvo_para_el_administrador(self):
        self.eliminar()
        self.entrar("ver_cliente", "agregar_cliente", "editar_cliente", "eliminar_cliente")
        self.assertEqual(set(self.estados().values()), {404})
        self.client.force_login(self.admin)
        abiertas = ("foto", "historial", "foto anterior", "borrar foto", "restaurar")
        self.assertEqual(
            self.estados(),
            {"ficha": 404, "editar": 404, "eliminar": 404, **dict.fromkeys(abiertas, 200)},
        )

    # --- Eliminado mientras se trabajaba con él ---

    def test_si_lo_eliminaron_se_avisa_solo_a_quien_ve_ese_tipo(self):
        self.eliminar()
        antes = self.todo()
        for nombre in ("editar", "eliminar"):
            with self.subTest(ruta=nombre):
                ruta = self.rutas()[nombre]
                self.entrar("ver_cliente", f"{nombre}_cliente")
                respuesta = self.client.post(ruta, formulario_enviado(), follow=True)
                self.assertRedirects(respuesta, "/contactos/cliente/")
                self.assertContains(respuesta, "ya no está disponible")
                self.entrar("ver_proveedor", f"{nombre}_proveedor")
                self.assertEqual(self.client.post(ruta, formulario_enviado()).status_code, 404)
        self.assertEqual(self.todo(), antes)

    # --- Pantallas ---

    def test_la_ficha_solo_muestra_las_acciones_permitidas(self):
        rutas = self.rutas()
        casos = {
            ("ver_cliente",): set(),
            ("ver_cliente", "editar_cliente"): {"editar"},
            ("ver_cliente", "eliminar_cliente"): {"eliminar"},
            # Los permisos del otro tipo no cuentan.
            ("ver_cliente", "ver_proveedor", "editar_proveedor", "eliminar_proveedor"): set(),
        }
        for permisos, visibles in casos.items():
            with self.subTest(permisos=permisos):
                self.entrar(*permisos)
                pagina = self.client.get(rutas["ficha"]).content.decode()
                botones = {n for n in ("editar", "eliminar", "historial") if rutas[n] in pagina}
                self.assertEqual(botones, visibles)

    def test_los_eliminados_indican_su_tipo(self):
        self.eliminar()
        self.client.force_login(self.admin)
        pagina = self.client.get("/contactos/eliminados/")
        self.assertContains(pagina, '<span class="etiqueta etiqueta-azul">Cliente</span>')

    # --- Estructura ---

    def test_las_vistas_no_tienen_acceso_al_modelo(self):
        """Obliga a pasar por los selectores, que son los que aplican el permiso de ver."""
        self.assertFalse(hasattr(views, "Contacto"))
        self.assertFalse(hasattr(views, "models"))
