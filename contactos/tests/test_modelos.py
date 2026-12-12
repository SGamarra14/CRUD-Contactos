from django.contrib.auth.models import Permission
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from contactos.models import Contacto, Correo, Telefono, ruta_de_foto
from contactos.tests.utiles import guardar_contacto
from cuentas.tests.utiles import crear_usuario


class PermisosTests(TestCase):
    def test_existen_los_ocho_permisos_y_ninguno_mas(self):
        permisos = Permission.objects.filter(
            content_type__app_label="contactos", content_type__model="contacto"
        )
        esperados = {
            f"{accion}_{tipo}"
            for accion in ("ver", "agregar", "editar", "eliminar")
            for tipo in ("cliente", "proveedor")
        }
        self.assertEqual(set(permisos.values_list("codename", flat=True)), esperados)

    def test_una_cuenta_nueva_no_tiene_ninguno(self):
        self.assertFalse(crear_usuario().user_permissions.exists())


class PruebaDeRestricciones(TestCase):
    """Guarda sin validaciones previas: solo puede rechazar la base de datos."""

    def setUp(self):
        self.usuario = crear_usuario()

    def assertRechazado(self, restriccion, guardar, **datos):
        with self.subTest(restriccion=restriccion, **datos):
            with self.assertRaisesMessage(IntegrityError, restriccion), transaction.atomic():
                guardar(**datos)


class ContactoTests(PruebaDeRestricciones):
    def assertContactoRechazado(self, restriccion, **datos):
        self.assertRechazado(restriccion, lambda **d: guardar_contacto(self.usuario, **d), **datos)

    def test_un_cliente_y_un_proveedor_pueden_compartir_el_dni(self):
        guardar_contacto(self.usuario, tipo="cliente")
        guardar_contacto(self.usuario, tipo="proveedor")
        self.assertEqual(Contacto.objects.filter(dni="12345678").count(), 2)

    def test_dos_contactos_del_mismo_tipo_no_pueden_compartir_el_dni(self):
        for tipo in ("cliente", "proveedor"):
            guardar_contacto(self.usuario, tipo=tipo)
            self.assertContactoRechazado("contacto_dni_unico_por_tipo", tipo=tipo)

    def test_los_eliminados_no_ocupan_su_dni(self):
        for _ in range(2):
            guardar_contacto(self.usuario, deleted_at=timezone.now())
        guardar_contacto(self.usuario)

    def test_exige_nombres_apellidos_y_foto(self):
        for campo in ("nombres", "apellidos", "foto"):
            self.assertContactoRechazado("contacto_textos_obligatorios", **{campo: ""})

    def test_rechaza_un_tipo_desconocido(self):
        for tipo in ("otro", "ambos"):
            self.assertContactoRechazado("contacto_tipo_valido", tipo=tipo)

    def test_el_tipo_no_cambia_nunca(self):
        for tipo, otro in (("cliente", "proveedor"), ("proveedor", "cliente")):
            contacto = guardar_contacto(self.usuario, tipo=tipo)
            vigente = Contacto.todos.filter(pk=contacto.pk)
            self.assertRechazado("contacto_tipo_fijo", vigente.update, tipo=otro)
            contacto.tipo = otro
            self.assertRechazado("contacto_tipo_fijo", contacto.save)
            # Tampoco el de uno eliminado.
            vigente.update(deleted_at=timezone.now())
            self.assertRechazado("contacto_tipo_fijo", vigente.update, tipo=otro)
            self.assertEqual(vigente.get().tipo, tipo)

    def test_guardar_sin_tocar_el_tipo_funciona(self):
        contacto = guardar_contacto(self.usuario)
        contacto.nombres = "Ana"
        contacto.save()
        Contacto.objects.filter(pk=contacto.pk).update(apellidos="Díaz", tipo="cliente")
        contacto.refresh_from_db()
        self.assertEqual(str(contacto), "Ana Díaz")

    def test_rechaza_un_dni_con_formato_incorrecto(self):
        for dni in ("", "1234567", "1234567a", "١٢٣٤٥٦٧٨"):
            self.assertContactoRechazado("contacto_dni_valido", dni=dni)

    def test_limita_el_tipo_y_el_tamano_de_la_foto(self):
        self.assertContactoRechazado("contacto_foto_valida", foto_mime="image/gif")
        self.assertContactoRechazado("contacto_foto_valida", foto_bytes=0)
        self.assertContactoRechazado("contacto_foto_valida", foto_bytes=2 * 1024 * 1024 + 1)

    def test_por_defecto_no_se_ven_los_eliminados(self):
        vigente = guardar_contacto(self.usuario)
        eliminado = guardar_contacto(self.usuario, deleted_at=timezone.now())
        self.assertCountEqual(Contacto.objects.all(), [vigente])
        self.assertCountEqual(Contacto.todos.all(), [vigente, eliminado])

    def test_el_servidor_genera_el_nombre_de_la_foto(self):
        contacto = Contacto(foto_mime="image/png")
        rutas = {ruta_de_foto(contacto, "DNI 12345678.exe") for _ in range(2)}
        self.assertEqual(len(rutas), 2)
        for ruta in rutas:
            self.assertRegex(ruta, r"^contactos/[0-9a-f-]{36}\.png$")


class TelefonoYCorreoTests(PruebaDeRestricciones):
    def setUp(self):
        super().setUp()
        self.contacto = guardar_contacto(self.usuario)

    def guardar_telefono(self, **cambios):
        datos = {"contacto": self.contacto, "numero": "+51987654321", "pais": "PE", "tipo": "movil"}
        return Telefono.objects.create(**{**datos, **cambios})

    def guardar_correo(self, email):
        return Correo.objects.create(contacto=self.contacto, email=email)

    def test_no_se_repiten_en_el_mismo_contacto(self):
        self.guardar_telefono()
        self.guardar_correo("rosa@example.com")
        self.assertRechazado("telefono_unico_por_contacto", self.guardar_telefono, tipo="fijo")
        self.assertRechazado(
            "correo_unico_por_contacto", self.guardar_correo, email="rosa@example.com"
        )

    def test_pueden_repetirse_en_contactos_distintos(self):
        self.guardar_telefono()
        self.guardar_telefono(contacto=guardar_contacto(self.usuario, dni="87654321"))

    def test_rechaza_telefonos_con_formato_incorrecto(self):
        for numero in ("987654321", "+0987654321", "+51 987654321"):
            self.assertRechazado("telefono_en_formato_e164", self.guardar_telefono, numero=numero)
        self.assertRechazado("telefono_pais_valido", self.guardar_telefono, pais="pe")
        self.assertRechazado("telefono_tipo_valido", self.guardar_telefono, tipo="otro")

    def test_rechaza_correos_con_mayusculas(self):
        self.assertRechazado("correo_en_minusculas", self.guardar_correo, email="Rosa@example.com")
