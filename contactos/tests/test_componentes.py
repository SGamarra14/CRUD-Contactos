from django.template import Context, Template
from django.test import TestCase

from contactos.models import Contacto
from cuentas.models import AuditoriaCuenta, Usuario
from cuentas.tests.utiles import crear_admin, crear_usuario


def mostrar(plantilla, **contexto):
    return Template("{% load componentes %}" + plantilla).render(Context(contexto)).strip()


class ComponentesTests(TestCase):
    def test_cada_etiqueta_tiene_siempre_su_color_y_su_texto(self):
        casos = [
            ("{% badge_tipo x %}", Contacto(tipo="cliente"), "azul", "Cliente"),
            ("{% badge_tipo x %}", Contacto(tipo="proveedor"), "violeta", "Proveedor"),
            ("{% badge_estado x %}", Usuario(estado="activo"), "verde", "Activo"),
            ("{% badge_estado x %}", Usuario(estado="bloqueado"), "rojo", "Bloqueado"),
            ("{% badge_estado x %}", Usuario(estado="inactivo"), "gris", "Inactivo"),
            ("{% badge_rol x %}", Usuario(is_staff=True), "marino", "Administrador"),
            ("{% badge_accion 'crear' 'Crear' %}", None, "verde", "Crear"),
            ("{% badge_accion 'editar' 'Editar' %}", None, "azul", "Editar"),
            ("{% badge_accion 'eliminar' 'Eliminar' %}", None, "rojo", "Eliminar"),
            ("{% badge_accion 'restaurar' 'Restaurar' %}", None, "turquesa", "Restaurar"),
            ("{% badge_accion 'permisos' 'Permisos' %}", None, "violeta", "Permisos"),
        ]
        for etiqueta, objeto, color, texto in casos:
            with self.subTest(texto=texto):
                self.assertHTMLEqual(
                    mostrar(etiqueta, x=objeto),
                    f'<span class="etiqueta etiqueta-{color}">{texto}</span>',
                )

    def test_las_demas_acciones_de_cuentas_van_en_gris(self):
        for valor, texto in AuditoriaCuenta.Accion.choices:
            if valor in ("crear", "editar"):
                continue
            with self.subTest(accion=valor):
                html = mostrar("{% badge_accion valor texto %}", valor=valor, texto=texto)
                self.assertIn("etiqueta-gris", html)

    def test_un_usuario_normal_no_lleva_etiqueta_de_rol(self):
        self.assertEqual(mostrar("{% badge_rol x %}", x=Usuario()), "Usuario")

    def test_el_avatar_usa_las_iniciales_o_la_letra_del_correo(self):
        for datos, iniciales in [
            (("rosa", "quispe", ""), "RQ"),
            (("Óscar", "", "o@example.com"), "Ó"),
            (("", "", "ana@example.com"), "A"),
        ]:
            with self.subTest(datos=datos):
                html = mostrar("{% avatar a b c %}", a=datos[0], b=datos[1], c=datos[2])
                self.assertIn(f">{iniciales}<", html)

    def test_el_telefono_se_lee_en_formato_internacional(self):
        for guardado, legible in [
            ("+51987654321", "+51 987 654 321"),
            ("+5114567890", "+51 1 4567890"),
            ("+34912345678", "+34 912 34 56 78"),
            ("+12125552368", "+1 212-555-2368"),
        ]:
            with self.subTest(guardado=guardado):
                self.assertEqual(mostrar("{{ x|telefono }}", x=guardado), legible)


class AccionTests(TestCase):
    ETIQUETA = "{% accion nombre 'cliente' '/ruta/' 'Hacer' 'pencil' solo_icono=solo %}"

    def boton(self, usuario, nombre, solo=False):
        return mostrar(self.ETIQUETA, user=usuario, nombre=nombre, solo=solo)

    def test_solo_aparece_si_puede(self):
        usuario = crear_usuario(permisos=["ver_cliente", "editar_cliente", "ver_proveedor"])
        self.assertIn('href="/ruta/"', self.boton(usuario, "editar"))
        for nombre in ("agregar", "eliminar", "administrar"):
            with self.subTest(nombre=nombre):
                self.assertEqual(self.boton(usuario, nombre), "")

    def test_un_administrador_las_ve_todas(self):
        admin = crear_admin()
        for nombre in ("ver", "agregar", "editar", "eliminar", "administrar"):
            with self.subTest(nombre=nombre):
                self.assertIn('href="/ruta/"', self.boton(admin, nombre))

    def test_un_boton_de_solo_icono_dice_que_hace(self):
        html = self.boton(crear_admin(), "editar", solo=True)
        self.assertIn('aria-label="Hacer"', html)
        self.assertIn('title="Hacer"', html)
        self.assertNotIn(">Hacer<", html)
