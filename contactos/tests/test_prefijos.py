import phonenumbers
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from contactos import prefijos, services
from contactos.forms import TelefonoForm
from contactos.models import Contacto
from contactos.tests.utiles import (
    crear_editor,
    datos_de_contacto,
    filas,
    formulario_enviado,
    fotos_en_memoria,
    guardar_contacto,
)


class ListaTests(SimpleTestCase):
    def test_estan_todos_los_paises_con_peru_al_inicio(self):
        self.assertEqual(set(prefijos.NOMBRES), set(phonenumbers.SUPPORTED_REGIONS))
        self.assertEqual(prefijos.OPCIONES[0], ("PE", "Perú (+51)"))
        self.assertIn(("ES", "España (+34)"), prefijos.OPCIONES)

    def test_una_fila_nueva_empieza_con_peru_elegido(self):
        html = str(TelefonoForm()["pais"])
        self.assertInHTML('<option value="PE" selected>Perú (+51)</option>', html)


class FormularioTests(SimpleTestCase):
    def comprobar(self, pais, numero, tipo):
        """Lo que se guardaría, o el error que se ve junto al número."""
        formulario = TelefonoForm({"pais": pais, "numero": numero, "tipo": tipo})
        if formulario.is_valid():
            return formulario.cleaned_data["numero"]
        return formulario.errors["numero"][0]

    def test_numero_prefijo_y_clase_deben_coincidir(self):
        no_existe = "El número no existe en el plan telefónico de su país."
        otro_prefijo = "El número empieza con +34. Elige ese prefijo en la lista."
        casos = [
            ("PE", "987 654 321", "movil", "+51987654321"),
            ("PE", "(01) 456-7890", "fijo", "+5114567890"),
            ("ES", "612 345 678", "movil", "+34612345678"),
            # Un número que no existe con ese prefijo, aunque exista con otro.
            ("ES", "987 654 3210", "movil", no_existe),
            ("PE", "612 345 678", "movil", no_existe),
            # Pegado con prefijo: debe ser el elegido.
            ("PE", "+51 987 654 321", "movil", "+51987654321"),
            ("PE", "+34 612 345 678", "movil", otro_prefijo),
            # +1 es de varios países.
            ("US", "604 555 0123", "movil", "+16045550123"),
            ("CA", "415 555 2671", "fijo", "+14155552671"),
            # La clase contraria se rechaza donde el plan la distingue.
            ("PE", "987 654 321", "fijo", "Este número es móvil."),
            ("PE", "01 456 7890", "movil", "Este número es fijo."),
            ("ES", "612 345 678", "fijo", "Este número es móvil."),
            ("ES", "912 345 678", "movil", "Este número es fijo."),
            # Donde no la distingue, o si es de servicio, vale lo indicado.
            ("US", "415 555 2671", "movil", "+14155552671"),
            ("PE", "0800 12345", "fijo", "+5180012345"),
            ("PE", "0800 12345", "movil", "+5180012345"),
        ]
        for pais, numero, tipo, esperado in casos:
            with self.subTest(pais=pais, numero=numero, tipo=tipo):
                self.assertEqual(self.comprobar(pais, numero, tipo), esperado)

    def test_un_pais_que_no_esta_en_la_lista_se_rechaza(self):
        formulario = TelefonoForm({"pais": "ZZ", "numero": "987654321", "tipo": "movil"})
        self.assertIn("pais", formulario.errors)


@fotos_en_memoria
class GuardarTests(TestCase):
    def setUp(self):
        self.usuario = crear_editor()
        self.client.force_login(self.usuario)

    def test_guarda_el_pais_al_que_pertenece_el_numero(self):
        fila = {"pais": "US", "numero": "604 555 0123", "tipo": "movil"}
        self.client.post("/contactos/cliente/nuevo/", formulario_enviado(**filas("telefonos", fila)))
        telefono = Contacto.objects.get().telefonos.get()
        self.assertEqual((telefono.numero, telefono.pais), ("+16045550123", "CA"))

    def test_al_editar_se_ve_el_pais_guardado_y_el_numero_sin_prefijo(self):
        contacto = guardar_contacto(self.usuario)
        contacto.telefonos.create(numero="+34912345678", pais="ES", tipo="fijo")
        pagina = self.client.get(f"/contactos/{contacto.pk}/editar/")
        self.assertContains(pagina, 'value="912 34 56 78"')
        self.assertContains(pagina, '<option value="ES" selected>España (+34)</option>', count=1)

    def test_un_telefono_antiguo_con_la_clase_equivocada_se_corrige_al_editar(self):
        contacto = guardar_contacto(self.usuario)
        contacto.telefonos.create(numero="+5114567890", pais="PE", tipo="movil")
        ruta = f"/contactos/{contacto.pk}/editar/"
        fila = {"pais": "PE", "numero": "(01) 4567890"}
        cambios = {"dni": None, "foto": None}
        mal = formulario_enviado(**cambios, **filas("telefonos", {**fila, "tipo": "movil"}))
        self.assertContains(self.client.post(ruta, mal), "Este número es fijo.")
        bien = formulario_enviado(**cambios, **filas("telefonos", {**fila, "tipo": "fijo"}))
        self.assertEqual(self.client.post(ruta, bien).status_code, 302)
        self.assertEqual(contacto.telefonos.get().tipo, "fijo")

    def test_el_servicio_tambien_rechaza_la_clase_equivocada(self):
        datos = datos_de_contacto(telefonos=[{"numero": "987654321", "tipo": "fijo"}])
        with self.assertRaisesMessage(ValidationError, "Este número es móvil."):
            services.crear_contacto(**datos, usuario=self.usuario, ip="203.0.113.5")
