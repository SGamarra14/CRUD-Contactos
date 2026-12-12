from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from contactos import services
from contactos.models import AuditoriaContacto, Contacto, Correo, Telefono
from contactos.tests.utiles import datos_de_contacto, foto, fotos_en_memoria, fotos_guardadas
from cuentas.models import Usuario
from cuentas.tests.utiles import crear_usuario


@fotos_en_memoria
class CrearContactoTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()
        self.fotos_antes = fotos_guardadas()

    def crear(self, **cambios):
        return services.crear_contacto(
            **datos_de_contacto(**cambios), usuario=self.usuario, ip="203.0.113.5"
        )

    def assertNoQuedoNada(self):
        for modelo in (Contacto, Telefono, Correo, AuditoriaContacto):
            self.assertFalse(modelo.objects.exists(), modelo)
        self.assertEqual(fotos_guardadas(), self.fotos_antes)

    def test_guarda_el_contacto_completo(self):
        contacto = self.crear(
            telefonos=[
                {"numero": "987 654 321", "tipo": "movil"},
                {"numero": "+34 912 345 678", "tipo": "fijo"},
            ],
            correos=["Rosa@Example.com", "ventas@example.com"],
        )
        self.assertEqual(
            list(contacto.telefonos.values_list("numero", "pais", "tipo")),
            [("+51987654321", "PE", "movil"), ("+34912345678", "ES", "fijo")],
        )
        self.assertEqual(
            list(contacto.correos.values_list("email", flat=True)),
            ["rosa@example.com", "ventas@example.com"],
        )
        self.assertEqual(contacto.foto_mime, "image/jpeg")
        self.assertIn(contacto.foto.name.removeprefix("contactos/"), fotos_guardadas())
        self.assertEqual((contacto.created_by, contacto.updated_by), (self.usuario,) * 2)

    def test_registra_el_estado_completo_en_la_auditoria(self):
        contacto = self.crear()
        registro = AuditoriaContacto.objects.get()
        self.assertEqual(
            (registro.contacto, registro.usuario, registro.accion, registro.ip),
            (contacto, self.usuario, "crear", "203.0.113.5"),
        )
        self.assertIsNone(registro.datos_antes)
        self.assertEqual(
            registro.datos_despues,
            {
                "nombres": "Rosa",
                "apellidos": "Quispe",
                "tipo": "cliente",
                "tipo_documento": "dni",
                "numero_documento": "12345678",
                "razon_social": "",
                "foto": contacto.foto.name,
                "foto_mime": "image/jpeg",
                "foto_bytes": contacto.foto_bytes,
                "deleted_at": None,
                "telefonos": [{"numero": "+51987654321", "pais": "PE", "tipo": "movil"}],
                "correos": ["rosa@example.com"],
            },
        )

    def test_rechaza_datos_invalidos_aunque_no_haya_formulario(self):
        movil = {"numero": "987654321", "tipo": "movil"}
        casos = {
            "sin teléfono": {"telefonos": []},
            "sin correo": {"correos": []},
            "sin foto": {"foto": None},
            "foto falsa": {"foto": foto(b"texto")},
            "teléfono repetido en otro formato": {
                "telefonos": [movil, {"numero": "+51 987-654-321", "tipo": "fijo"}]
            },
            "un teléfono válido y otro no": {"telefonos": [movil, {"numero": "1", "tipo": "fijo"}]},
            "tipo de teléfono": {"telefonos": [{**movil, "tipo": "otro"}]},
            "correo repetido": {"correos": ["a@example.com", "A@example.com"]},
            "nombre": {"nombres": "R2"},
            "tipo de contacto": {"tipo": "otro"},
            "documento": {"numero_documento": "123"},
            "cliente con RUC": {
                "tipo_documento": "ruc",
                "numero_documento": "20123456786",
                "razon_social": "Servicios S.A.C.",
            },
        }
        for caso, cambios in casos.items():
            with self.subTest(caso), self.assertRaises(ValidationError):
                self.crear(**cambios)
        self.assertNoQuedoNada()

    def test_si_falla_la_auditoria_no_se_guarda_nada_ni_queda_la_foto(self):
        with patch.object(AuditoriaContacto.objects, "create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.crear()
        self.assertNoQuedoNada()

    def test_una_cuenta_que_no_esta_activa_no_puede_crear(self):
        self.usuario.estado = Usuario.Estado.INACTIVO
        self.usuario.save()
        with self.assertRaises(PermissionDenied):
            self.crear()
        self.assertNoQuedoNada()
