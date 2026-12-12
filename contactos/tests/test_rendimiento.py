from time import perf_counter

from django.test import TestCase

from contactos.models import Contacto, Correo, Telefono
from cuentas.tests.utiles import crear_usuario

CANTIDAD = 5000
SEGUNDOS_MAXIMOS = 1

NOMBRES = ["Rosa María", "José Luis", "Ana", "Óscar", "Lucía", "Pedro", "Íngrid"]
APELLIDOS = ["Quispe Mamani", "Núñez", "Pérez Díaz", "Huamán", "García", "Flores", "Rojas", "Sánchez"]


def contacto_de_ejemplo(i, usuario):
    datos = {"tipo": "cliente", "tipo_documento": "dni", "numero_documento": f"{40000000 + i}"}
    if i % 3 == 0:
        datos = {
            "tipo": "proveedor",
            "tipo_documento": "ruc",
            "numero_documento": f"{20500000000 + i}",
            "razon_social": f"Comercialización y Servicios {i} S.A.C.",
        }
    return Contacto(
        nombres=NOMBRES[i % len(NOMBRES)],
        apellidos=APELLIDOS[i % len(APELLIDOS)],
        foto="contactos/prueba.jpg",
        foto_mime="image/jpeg",
        foto_bytes=100,
        created_by=usuario,
        updated_by=usuario,
        **datos,
    )


class RendimientoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = crear_usuario()
        contactos = Contacto.objects.bulk_create(
            contacto_de_ejemplo(i, cls.usuario) for i in range(CANTIDAD)
        )
        telefonos, correos = [], []
        for i, contacto in enumerate(contactos):
            for prefijo in ("+519", "+518"):
                telefonos.append(
                    Telefono(contacto=contacto, numero=f"{prefijo}{i:08}", pais="PE", tipo="movil")
                )
            for dominio in ("example.com", "example.org"):
                correos.append(Correo(contacto=contacto, email=f"persona{i}@{dominio}"))
        Telefono.objects.bulk_create(telefonos)
        Correo.objects.bulk_create(correos)

    def test_buscar_por_cada_campo_tarda_menos_de_un_segundo(self):
        """Mide lo que espera la persona: enviar la búsqueda y recibir el listado (SC-006)."""
        self.client.force_login(self.usuario)
        busquedas = {
            "nombre": ("maria quispe", 90),
            "apellido": ("nunez", CANTIDAD // len(APELLIDOS)),
            "razón social": ("servicios 4998", 1),
            "documento": ("40004999", 1),
            "teléfono": ("900 004 999", 1),
            "correo": ("persona4999@", 1),
            "coincide con todos": ("example", CANTIDAD),
            "sin coincidencias": ("zzz", 0),
        }
        for campo, (texto, esperados) in busquedas.items():
            with self.subTest(campo=campo):
                inicio = perf_counter()
                respuesta = self.client.post("/contactos/buscar/", {"texto": texto}, follow=True)
                tiempo = perf_counter() - inicio
                self.assertEqual(respuesta.context["pagina"].paginator.count, esperados)
                self.assertLess(tiempo, SEGUNDOS_MAXIMOS)
