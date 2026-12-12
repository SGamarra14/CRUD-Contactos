"""La matriz de permisos vista desde el navegador: tipo × acción × concedida o denegada."""
import re

from django.test import TestCase

from contactos import services
from contactos.models import AuditoriaContacto, Contacto
from contactos.permisos import CODIGOS
from contactos.tests.utiles import datos_de_contacto, formulario_enviado, fotos_en_memoria
from cuentas.services import asignar_permisos
from cuentas.tests.utiles import crear_admin, crear_usuario

IP = "198.51.100.9"
OTRO = {"cliente": "proveedor", "proveedor": "cliente"}
INEXISTENTE = 999999
TOKEN_CSRF = rb'name="csrfmiddlewaretoken" value="\w+"'

# Datos sin nada en común, para reconocer de quién es cualquier fragmento que aparezca.
DATOS = {
    "cliente": {
        "nombres": "Rosa",
        "apellidos": "Quispe",
        "dni": "12345678",
        "telefonos": [{"numero": "987 654 321", "tipo": "movil"}],
        "correos": ["rosa@example.com"],
    },
    "proveedor": {
        "nombres": "Luis",
        "apellidos": "Paredes",
        "dni": "44556677",
        "telefonos": [{"numero": "911 222 333", "tipo": "movil"}],
        "correos": ["ventas@example.org"],
    },
}
FRAGMENTOS = {
    "cliente": ("Rosa", "Quispe", "12345678", "987654321", "rosa@example.com"),
    "proveedor": ("Luis", "Paredes", "44556677", "911222333", "ventas@example.org"),
}


@fotos_en_memoria
class AccesoPorTipoTests(TestCase):
    def setUp(self):
        self.admin = crear_admin()
        self.contactos = {
            tipo: services.crear_contacto(
                **datos_de_contacto(tipo=tipo, **datos), usuario=self.admin, ip=IP
            )
            for tipo, datos in DATOS.items()
        }
        self.cuentas = 0

    def entrar(self, permisos):
        self.cuentas += 1
        usuario = crear_usuario(f"cuenta{self.cuentas}@example.com", permisos=permisos)
        self.client.force_login(usuario)
        return usuario

    def ruta(self, tipo, final=""):
        return f"/contactos/{self.contactos[tipo].pk}/{final}"

    def hacer(self, accion, tipo):
        """Estado de la respuesta, y si el efecto de la acción se produjo."""
        pk = self.contactos[tipo].pk
        if accion == "ver":
            respuesta = self.client.get(self.ruta(tipo))
            return respuesta.status_code, FRAGMENTOS[tipo][1] in respuesta.content.decode()
        if accion == "agregar":
            envio = formulario_enviado(dni="87654321")
            respuesta = self.client.post(f"/contactos/{tipo}/nuevo/", envio)
            creado = Contacto.objects.filter(tipo=tipo, dni="87654321").exists()
            return respuesta.status_code, creado
        if accion == "editar":
            envio = formulario_enviado(dni=DATOS[tipo]["dni"], nombres="Cambiado", foto=None)
            respuesta = self.client.post(self.ruta(tipo, "editar/"), envio)
            return respuesta.status_code, Contacto.objects.get(pk=pk).nombres == "Cambiado"
        respuesta = self.client.post(self.ruta(tipo, "eliminar/"))
        return respuesta.status_code, not Contacto.objects.filter(pk=pk).exists()

    # --- Matriz ---

    def test_concedida_se_completa_con_solo_ver_y_esa_accion(self):
        estados = {"ver": 200, "agregar": 302, "editar": 302, "eliminar": 302}
        for tipo in OTRO:
            for accion, estado in estados.items():
                with self.subTest(tipo=tipo, accion=accion):
                    self.entrar({f"ver_{tipo}", f"{accion}_{tipo}"})
                    self.assertEqual(self.hacer(accion, tipo), (estado, True))

    def test_denegada_se_rechaza_aunque_tenga_todos_los_demas(self):
        registros = AuditoriaContacto.objects.count()
        estados = {"ver": 404, "agregar": 403, "editar": 403, "eliminar": 403}
        for tipo in OTRO:
            for accion, estado in estados.items():
                with self.subTest(tipo=tipo, accion=accion):
                    self.entrar(set(CODIGOS) - {f"{accion}_{tipo}"})
                    self.assertEqual(self.hacer(accion, tipo), (estado, False))
        self.assertEqual(AuditoriaContacto.objects.count(), registros)

    def test_el_formulario_de_nuevo_tambien_exige_el_permiso(self):
        for permisos, estado in (
            (set(CODIGOS) - {"agregar_cliente"}, 403),
            (set(CODIGOS) - {"ver_cliente"}, 404),
            ({"ver_cliente", "agregar_cliente"}, 200),
        ):
            with self.subTest(estado=estado):
                self.entrar(permisos)
                self.assertEqual(self.client.get("/contactos/cliente/nuevo/").status_code, estado)
                if estado != 200:
                    self.assertEqual(self.hacer("agregar", "cliente"), (estado, False))

    # --- Nada del otro tipo ---

    def assertSinDatosDe(self, tipo, respuesta):
        contenido = respuesta.content.decode()
        for fragmento in FRAGMENTOS[tipo]:
            self.assertNotIn(fragmento, contenido)
        self.assertNotIn(self.ruta(tipo), contenido)

    def test_el_tablero_y_la_ficha_propios_no_muestran_nada_del_otro_tipo(self):
        for tipo, otro in OTRO.items():
            with self.subTest(tipo=tipo):
                self.entrar({f"{accion}_{tipo}" for accion in ("ver", "agregar", "editar")})
                tablero = self.client.get(f"/contactos/{tipo}/")
                self.assertEqual(tablero.context["pagina"].paginator.count, 1)
                self.assertEqual(tablero.context["pagina"].paginator.num_pages, 1)
                for respuesta in (
                    tablero,
                    self.client.get(f"/contactos/{tipo}/?pagina=2"),
                    self.client.get(self.ruta(tipo)),
                    self.client.get(f"/contactos/{otro}/"),
                ):
                    self.assertSinDatosDe(otro, respuesta)

    def test_buscar_un_dato_del_otro_tipo_responde_igual_que_uno_que_no_existe(self):
        for tipo, otro in OTRO.items():
            self.entrar({f"ver_{tipo}"})
            for fragmento in FRAGMENTOS[otro]:
                with self.subTest(tipo=tipo, fragmento=fragmento):
                    respuesta = self.client.post(
                        f"/contactos/{tipo}/buscar/", {"texto": fragmento}, follow=True
                    )
                    self.assertEqual(respuesta.context["pagina"].paginator.count, 0)
                    self.assertContains(respuesta, "Ningún contacto coincide")
                    # Tampoco por el tablero del otro tipo.
                    respuesta = self.client.post(
                        f"/contactos/{otro}/buscar/", {"texto": fragmento}
                    )
                    self.assertEqual(respuesta.status_code, 404)

    def test_por_direccion_directa_la_respuesta_es_identica_a_la_de_uno_inexistente(self):
        finales = ("", "foto/", "editar/", "eliminar/", "historial/", "restaurar/")
        for tipo, otro in OTRO.items():
            self.entrar({codigo for codigo in CODIGOS if codigo.endswith(tipo)})
            for final in finales:
                for metodo in ("get", "post"):
                    with self.subTest(tipo=tipo, final=final, metodo=metodo):
                        pedir = getattr(self.client, metodo)
                        ajena = pedir(self.ruta(otro, final))
                        ninguna = pedir(f"/contactos/{INEXISTENTE}/{final}")
                        self.assertIn(ajena.status_code, (404, 405))
                        self.assertEqual(ajena.status_code, ninguna.status_code)
                        # Solo cambia el token, distinto en cada respuesta.
                        self.assertEqual(
                            re.sub(TOKEN_CSRF, b"", ajena.content),
                            re.sub(TOKEN_CSRF, b"", ninguna.content),
                        )

    # --- Efecto inmediato ---

    def test_un_permiso_retirado_deja_de_valer_sin_cerrar_la_sesion(self):
        usuario = self.entrar({"ver_cliente", "editar_cliente", "ver_proveedor"})
        sesion = self.client.session.session_key
        self.assertEqual(self.client.get(self.ruta("cliente", "editar/")).status_code, 200)

        asignar_permisos(usuario.pk, ["ver_cliente", "ver_proveedor"], actor=self.admin, ip=IP)
        self.assertEqual(self.hacer("editar", "cliente"), (403, False))
        self.assertEqual(self.hacer("ver", "cliente"), (200, True))

        asignar_permisos(usuario.pk, ["ver_proveedor"], actor=self.admin, ip=IP)
        self.assertEqual(self.hacer("ver", "cliente"), (404, False))
        self.assertRedirects(self.client.get("/contactos/"), "/contactos/proveedor/")

        asignar_permisos(usuario.pk, [], actor=self.admin, ip=IP)
        self.assertContains(self.client.get("/contactos/"), "No tienes tableros asignados")
        self.assertEqual(self.client.session.session_key, sesion)

        # Y uno concedido rige igual de rápido.
        asignar_permisos(usuario.pk, ["ver_cliente"], actor=self.admin, ip=IP)
        self.assertEqual(self.hacer("ver", "cliente"), (200, True))
