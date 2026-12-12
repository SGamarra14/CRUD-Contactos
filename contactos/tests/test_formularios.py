from django.test import SimpleTestCase, TestCase

from contactos.forms import ContactoForm, CorreoFormSet, TelefonoFormSet
from contactos.tests.utiles import filas, foto


class ContactoFormTests(TestCase):
    def formulario(self, **cambios):
        datos = {
            "nombres": "Rosa",
            "apellidos": "Quispe",
            "tipo": "cliente",
            "tipo_documento": "dni",
            "numero_documento": "12345678",
            "razon_social": "",
        }
        archivo = cambios.pop("foto", foto())
        return ContactoForm({**datos, **cambios}, {"foto": archivo} if archivo else {})

    def assertErrores(self, formulario, *campos):
        self.assertCountEqual(formulario.errors, campos, formulario.errors)

    def test_datos_validos(self):
        formulario = self.formulario(nombres=" Rosa  María ", foto=foto(nombre="sin_extension"))
        self.assertTrue(formulario.is_valid(), formulario.errors)
        self.assertEqual(formulario.cleaned_data["nombres"], "Rosa María")

    def test_cada_error_aparece_en_su_campo(self):
        formulario = self.formulario(
            nombres="R2", apellidos="", numero_documento="123", foto=foto(b"texto")
        )
        self.assertErrores(formulario, "nombres", "apellidos", "numero_documento", "foto")

    def test_conserva_lo_ingresado(self):
        html = self.formulario(nombres="R2", numero_documento="123").as_p()
        self.assertIn('value="R2"', html)
        self.assertIn('value="123"', html)
        self.assertIn('value="Quispe"', html)

    def test_la_foto_es_obligatoria(self):
        self.assertErrores(self.formulario(foto=None), "foto")

    def test_avisa_que_hay_que_elegir_la_foto_otra_vez(self):
        self.assertTrue(self.formulario().hay_que_elegir_la_foto_otra_vez)
        self.assertFalse(self.formulario(foto=None).hay_que_elegir_la_foto_otra_vez)

    def test_un_cliente_no_puede_usar_ruc(self):
        ruc = {
            "tipo_documento": "ruc",
            "numero_documento": "20123456786",
            "razon_social": "Servicios S.A.C.",
        }
        self.assertErrores(self.formulario(**ruc), "tipo_documento")
        self.assertErrores(self.formulario(**ruc, tipo="ambos"), "tipo_documento")
        self.assertErrores(self.formulario(**ruc, tipo="proveedor"))

    def test_la_razon_social_es_obligatoria_solo_con_ruc(self):
        formulario = self.formulario(
            tipo="proveedor", tipo_documento="ruc", numero_documento="20123456786"
        )
        self.assertErrores(formulario, "razon_social")
        formulario = self.formulario(razon_social="Servicios S.A.C.")
        self.assertErrores(formulario)
        self.assertEqual(formulario.cleaned_data["razon_social"], "")


class FilasTests(SimpleTestCase):
    def test_entrega_los_valores_limpios(self):
        telefonos = TelefonoFormSet(
            filas("form", {"numero": "987 654 321", "tipo": "movil"}), prefix="form"
        )
        correos = CorreoFormSet(filas("form", {"email": "Rosa@Example.com"}))
        self.assertTrue(telefonos.is_valid())
        self.assertTrue(correos.is_valid())
        self.assertEqual(telefonos.valores(), [{"numero": "+51987654321", "tipo": "movil"}])
        self.assertEqual(correos.valores(), ["rosa@example.com"])

    def test_el_mismo_numero_en_otro_formato_se_marca_en_su_fila(self):
        telefonos = TelefonoFormSet(
            filas(
                "form",
                {"numero": "987654321", "tipo": "movil"},
                {"numero": "+51 987-654-321", "tipo": "fijo"},
            )
        )
        self.assertFalse(telefonos.is_valid())
        self.assertEqual(telefonos.errors[0], {})
        self.assertIn("numero", telefonos.errors[1])

    def test_el_mismo_correo_con_mayusculas_se_marca_en_su_fila(self):
        correos = CorreoFormSet(
            filas("form", {"email": "ana@empresa.pe"}, {"email": "Ana@Empresa.pe"})
        )
        self.assertFalse(correos.is_valid())
        self.assertIn("email", correos.errors[1])

    def test_exige_al_menos_una_fila(self):
        telefono = {"numero": "987654321", "tipo": "movil"}
        casos = {"sin filas": [], "todas quitadas": [{**telefono, "DELETE": "on"}]}
        for caso, valores in casos.items():
            with self.subTest(caso):
                telefonos = TelefonoFormSet(filas("form", *valores))
                self.assertFalse(telefonos.is_valid())
                self.assertEqual(telefonos.non_form_errors(), ["Agrega al menos un teléfono."])

    def test_una_fila_anadida_y_vacia_se_ignora(self):
        telefonos = TelefonoFormSet(
            filas("form", {"numero": "987654321", "tipo": "movil"}, {"numero": "", "tipo": "movil"})
        )
        self.assertTrue(telefonos.is_valid(), telefonos.errors)
        self.assertEqual(len(telefonos.valores()), 1)

    def test_una_fila_quitada_no_se_valida_ni_cuenta_como_repetida(self):
        telefonos = TelefonoFormSet(
            filas(
                "form",
                {"numero": "987654321", "tipo": "movil"},
                {"numero": "987654321", "tipo": "movil", "DELETE": "on"},
                {"numero": "abc", "tipo": "movil", "DELETE": "on"},
            )
        )
        self.assertTrue(telefonos.is_valid(), telefonos.errors)
        self.assertEqual(len(telefonos.valores()), 1)

    def test_una_fila_quitada_no_marca_repetida_a_otra_aunque_haya_mas_errores(self):
        telefonos = TelefonoFormSet(
            filas(
                "form",
                {"numero": "987654321", "tipo": "movil", "DELETE": "on"},
                {"numero": "987654321", "tipo": "movil"},
                {"numero": "abc", "tipo": "movil"},
            )
        )
        self.assertFalse(telefonos.is_valid())
        self.assertEqual(telefonos.forms[1].errors, {})
