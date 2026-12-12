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


class DocumentoTests(SimpleTestCase):
    def test_acepta_documentos_validos_y_conserva_los_ceros(self):
        casos = [
            ("dni", "01234567"),
            ("ce", "001234567"),
            ("pasaporte", "AB123"),
            ("pasaporte", "012345678901"),
            ("ruc", "20123456786"),
            ("ruc", "10123456781"),
        ]
        for tipo, numero in casos:
            with self.subTest(tipo=tipo, numero=numero):
                self.assertEqual(v.limpiar_documento(tipo, f" {numero} "), numero)

    def test_rechaza_formatos_incorrectos(self):
        casos = [
            ("dni", "1234567"),
            ("dni", "123456789"),
            ("dni", "1234567a"),
            ("dni", "1234 5678"),
            ("dni", "١٢٣٤٥٦٧٨"),
            ("ce", "12345678"),
            ("ruc", "2012345678"),
            ("ruc", "30123456789"),
            ("pasaporte", "AB12"),
            ("pasaporte", "AB12345678901"),
            ("pasaporte", "AB 12345"),
            ("pasaporte", "AB-12345"),
            ("pasaporte", "ÑB12345"),
            ("licencia", "12345678"),
            ("", "12345678"),
        ]
        for tipo, numero in casos:
            with self.subTest(tipo=tipo, numero=numero), self.assertRaises(ValidationError):
                v.limpiar_documento(tipo, numero)

    def test_el_pasaporte_se_guarda_en_mayusculas(self):
        self.assertEqual(v.limpiar_documento("pasaporte", " ab123456 "), "AB123456")

    def test_rechaza_un_ruc_con_digito_verificador_incorrecto(self):
        with self.assertRaisesMessage(ValidationError, "El RUC no es válido"):
            v.limpiar_documento("ruc", "20123456780")

    def test_el_ruc_solo_se_acepta_para_proveedores(self):
        v.validar_documento_para_tipo("proveedor", "ruc")
        for tipo in ("cliente", "ambos"):
            with self.subTest(tipo=tipo), self.assertRaises(ValidationError):
                v.validar_documento_para_tipo(tipo, "ruc")

    def test_los_documentos_personales_se_aceptan_para_cualquier_tipo(self):
        for tipo in v.Tipo.values:
            for documento in ("dni", "ce", "pasaporte"):
                with self.subTest(tipo=tipo, documento=documento):
                    v.validar_documento_para_tipo(tipo, documento)


class RazonSocialTests(SimpleTestCase):
    def test_con_ruc_es_obligatoria_y_admite_numeros_y_signos(self):
        nombre = "Servicios 3 Hermanos S.A.C."
        self.assertEqual(v.limpiar_razon_social("ruc", f" {nombre} "), nombre)
        for texto in ("", "  ", "a" * 201):
            with self.subTest(texto=texto[:5]), self.assertRaises(ValidationError):
                v.limpiar_razon_social("ruc", texto)

    def test_con_otro_documento_se_descarta(self):
        self.assertEqual(v.limpiar_razon_social("dni", "Servicios S.A.C."), "")


class EquivalenciaTests(SimpleTestCase):
    def test_un_dni_equivale_al_ruc_que_lo_contiene_y_viceversa(self):
        dni, ruc = ("dni", "12345678"), ("ruc", "10123456781")
        self.assertCountEqual(v.documentos_equivalentes(*dni), [dni, ruc])
        self.assertCountEqual(v.documentos_equivalentes(*ruc), [dni, ruc])

    def test_los_demas_documentos_solo_equivalen_a_si_mismos(self):
        for documento in (
            ("ce", "001234567"),
            ("pasaporte", "12345678"),
            ("ruc", "20123456786"),
        ):
            with self.subTest(documento=documento):
                self.assertEqual(v.documentos_equivalentes(*documento), [documento])
