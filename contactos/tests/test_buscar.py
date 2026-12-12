from django.test import TestCase
from django.utils import timezone

from contactos.services import buscar_contactos
from contactos.tests.utiles import guardar_contacto
from cuentas.tests.utiles import crear_usuario


class BuscarContactosTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = crear_usuario()
        cls.rosa = guardar_contacto(cls.usuario)
        cls.rosa.telefonos.create(numero="+51987654321", pais="PE", tipo="movil")
        cls.rosa.telefonos.create(numero="+5114567890", pais="PE", tipo="fijo")
        cls.rosa.correos.create(email="rosa@example.com")
        cls.rosa.correos.create(email="rosa.ventas@example.com")
        cls.nunez = guardar_contacto(
            cls.usuario,
            nombres="José",
            apellidos="Núñez D'Angelo",
            tipo="proveedor",
            tipo_documento="ruc",
            numero_documento="20555666777",
            razon_social="Construcción 100% Perú_SAC",
        )

    def assertEncuentra(self, contacto, *textos):
        for texto in textos:
            with self.subTest(texto=texto):
                # assertEqual sobre la lista: también falla si el contacto sale repetido.
                self.assertEqual(list(buscar_contactos(texto)), [contacto])

    def assertNoEncuentra(self, *textos):
        for texto in textos:
            with self.subTest(texto=texto):
                self.assertEqual(list(buscar_contactos(texto)), [])

    def test_por_nombres_y_apellidos(self):
        self.assertEncuentra(self.rosa, "ros", "quis", "QUIS", "uisp")

    def test_por_nombre_completo_en_cualquier_orden(self):
        self.assertEncuentra(self.rosa, "rosa quispe", "quispe rosa", "  rosa   quispe ")

    def test_por_razon_social(self):
        self.assertEncuentra(self.nunez, "construcción", "CONSTRUCCION")

    def test_por_documento(self):
        self.assertEncuentra(self.rosa, "12345678", "3456")
        self.assertEncuentra(self.nunez, "555666")
        extranjero = guardar_contacto(
            self.usuario,
            nombres="Ana",
            apellidos="Silva",
            tipo_documento="pasaporte",
            numero_documento="XK740912",
        )
        self.assertEncuentra(extranjero, "xk7409", "XK740912")

    def test_por_correo_sin_repetir_al_contacto(self):
        self.assertEncuentra(self.rosa, "rosa@", "VENTAS", "example.com")

    def test_por_telefono_con_separadores_o_sin_ellos(self):
        self.assertEncuentra(
            self.rosa, "987 654", "987-654-321", "+51 987", "(987) 654.321", "654321"
        )

    def test_por_telefono_fijo_como_se_escribe_en_el_pais(self):
        self.assertEncuentra(self.rosa, "01 456 7890", "(01) 456-7890")

    def test_ignora_tildes_y_ene_en_ambos_sentidos(self):
        self.assertEncuentra(self.nunez, "jose", "josé", "nunez", "núñez", "NUÑEZ")
        # La misma tilde, pero separada de la letra.
        self.assertEncuentra(self.nunez, "josé")
        otro = guardar_contacto(
            self.usuario, nombres="Ana", apellidos="Perez", numero_documento="87654321"
        )
        self.assertEncuentra(otro, "pérez")

    def test_los_comodines_de_la_base_de_datos_se_buscan_tal_cual(self):
        self.assertEncuentra(self.nunez, "100%", "perú_sac")
        self.assertNoEncuentra("r%a", "ros_", "\\")

    def test_un_texto_que_solo_tiene_separadores_no_devuelve_todo(self):
        self.assertNoEncuentra("-", "()")

    def test_un_apostrofo_no_rompe_la_busqueda(self):
        self.assertEncuentra(self.nunez, "d'angelo", "d’angelo")

    def test_sin_texto_devuelve_todos_ordenados(self):
        for texto in ("", "   "):
            self.assertEqual(list(buscar_contactos(texto)), [self.nunez, self.rosa])

    def test_no_devuelve_eliminados(self):
        self.rosa.deleted_at = timezone.now()
        self.rosa.save()
        self.assertNoEncuentra("quispe", "12345678", "987654321", "rosa@example.com")
        self.assertNotIn(self.rosa, buscar_contactos(""))
