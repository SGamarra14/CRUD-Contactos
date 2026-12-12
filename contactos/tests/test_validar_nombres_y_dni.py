from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from contactos import validadores as v


class NombreTests(SimpleTestCase):
    def test_acepta_nombres_reales(self):
        for nombre in ("Núñez", "D'Angelo", "Ana-María", "José de la Cruz", "Ü"):
            with self.subTest(nombre=nombre):
                self.assertEqual(v.limpiar_nombre(nombre), nombre)

    def test_quita_espacios_sobrantes_y_unifica_el_apostrofo_y_las_tildes(self):
        self.assertEqual(v.limpiar_nombre("  Ana   María "), "Ana María")
        self.assertEqual(v.limpiar_nombre("D’Angelo"), "D'Angelo")
        self.assertEqual(v.limpiar_nombre("José"), "José")

    def test_rechaza_lo_que_no_es_un_nombre(self):
        for nombre in ("", "   ", "-", "' -", "Rosa2", "rosa@example.com", "Rosa_Q", "<b>"):
            with self.subTest(nombre=nombre), self.assertRaises(ValidationError):
                v.limpiar_nombre(nombre)

    def test_limite_de_100_caracteres(self):
        self.assertEqual(v.limpiar_nombre("a" * 100), "a" * 100)
        with self.assertRaises(ValidationError):
            v.limpiar_nombre("a" * 101)


class DniTests(SimpleTestCase):
    def test_quita_los_espacios_y_conserva_los_ceros(self):
        self.assertEqual(v.limpiar_dni(" 01234567 "), "01234567")

    def test_solo_acepta_8_digitos(self):
        casos = ("", "1234567", "123456789", "1234567a", "1234 5678", "١٢٣٤٥٦٧٨", "20123456786")
        for dni in casos:
            with self.subTest(dni=dni), self.assertRaises(ValidationError):
                v.limpiar_dni(dni)


class TiposQueCoincidenTests(SimpleTestCase):
    def test_ambos_coincide_con_cliente_y_con_proveedor(self):
        self.assertCountEqual(v.tipos_que_coinciden("cliente"), ["cliente", "ambos"])
        self.assertCountEqual(v.tipos_que_coinciden("proveedor"), ["proveedor", "ambos"])
        self.assertCountEqual(v.tipos_que_coinciden("ambos"), ["cliente", "proveedor", "ambos"])
