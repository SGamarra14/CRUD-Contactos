from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from contactos.validadores import limpiar_correo, limpiar_telefono


class TelefonoTests(SimpleTestCase):
    def test_sin_codigo_de_pais_se_asume_peru(self):
        self.assertEqual(limpiar_telefono("987 654 321"), ("+51987654321", "PE"))
        self.assertEqual(limpiar_telefono("01 4567890"), ("+5114567890", "PE"))

    def test_el_mismo_numero_escrito_de_varias_formas_da_un_solo_resultado(self):
        formas = ("987654321", "987-654-321", "(987) 654 321", "+51 987654321", "0051987654321")
        self.assertEqual({limpiar_telefono(f) for f in formas}, {("+51987654321", "PE")})

    def test_acepta_numeros_de_otros_paises(self):
        self.assertEqual(limpiar_telefono("+1 415 555 2671"), ("+14155552671", "US"))
        self.assertEqual(limpiar_telefono("+34 912 345 678"), ("+34912345678", "ES"))

    def test_rechaza_numeros_que_no_existen_aunque_tengan_el_largo_correcto(self):
        for numero in ("123456789", "+34 12345678", "+51 999999999999", "+999123456", "", "abc"):
            with self.subTest(numero=numero), self.assertRaises(ValidationError):
                limpiar_telefono(numero)

    def test_rechaza_letras(self):
        with self.assertRaises(ValidationError):
            limpiar_telefono("+1 800 FLOWERS")

    def test_pide_quitar_el_anexo(self):
        with self.assertRaisesMessage(ValidationError, "sin el anexo"):
            limpiar_telefono("987654321 anexo 12")

    def test_rechaza_numeros_que_no_son_de_ningun_pais(self):
        with self.assertRaisesMessage(ValidationError, "ningún país"):
            limpiar_telefono("+80012345678")

    def test_limpiar_dos_veces_da_lo_mismo(self):
        numero, pais = limpiar_telefono("987654321")
        self.assertEqual(limpiar_telefono(numero), (numero, pais))


class CorreoTests(SimpleTestCase):
    def test_se_guarda_en_minusculas_y_sin_espacios(self):
        self.assertEqual(limpiar_correo(" Ana@Empresa.PE "), "ana@empresa.pe")

    def test_rechaza_formatos_invalidos(self):
        for correo in ("", "ana", "ana@", "@empresa.pe", "ana@empresa", "a b@empresa.pe"):
            with self.subTest(correo=correo), self.assertRaises(ValidationError):
                limpiar_correo(correo)
