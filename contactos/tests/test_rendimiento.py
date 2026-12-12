from time import perf_counter

from django.test import TestCase

from contactos.models import Contacto, Correo, Telefono
from contactos.tests.utiles import crear_editor

CANTIDAD = 5000
SEGUNDOS_MAXIMOS = 1

NOMBRES = ["Rosa María", "José Luis", "Ana", "Óscar", "Lucía", "Pedro", "Íngrid"]
APELLIDOS = ["Quispe Mamani", "Núñez", "Pérez Díaz", "Huamán", "García", "Flores", "Rojas", "Sánchez"]


def contacto_de_ejemplo(i, usuario):
    return Contacto(
        nombres=NOMBRES[i % len(NOMBRES)],
        apellidos=APELLIDOS[i % len(APELLIDOS)],
        foto="contactos/prueba.jpg",
        foto_mime="image/jpeg",
        foto_bytes=100,
        created_by=usuario,
        updated_by=usuario,
        tipo="cliente",
        dni=f"{40000000 + i}",
    )


class RendimientoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = crear_editor()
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

    def test_abrir_el_tablero_tarda_menos_de_un_segundo(self):
        self.client.force_login(self.usuario)
        self.client.get("/contactos/cliente/")  # La primera visita también carga las plantillas.
        inicio = perf_counter()
        respuesta = self.client.get("/contactos/cliente/")
        tiempo = perf_counter() - inicio
        self.assertEqual(respuesta.context["pagina"].paginator.count, CANTIDAD)
        self.assertLess(tiempo, SEGUNDOS_MAXIMOS)

    def test_buscar_por_cada_campo_tarda_menos_de_un_segundo(self):
        """Mide lo que espera la persona: enviar la búsqueda y recibir el listado (SC-006)."""
        self.client.force_login(self.usuario)
        busquedas = {
            "nombre": ("maria quispe", 90),
            "apellido": ("nunez", CANTIDAD // len(APELLIDOS)),
            "DNI": ("40004999", 1),
            "teléfono": ("900 004 999", 1),
            "correo": ("persona4999@", 1),
            "coincide con todos": ("example", CANTIDAD),
            "sin coincidencias": ("zzz", 0),
        }
        for campo, (texto, esperados) in busquedas.items():
            with self.subTest(campo=campo):
                inicio = perf_counter()
                respuesta = self.client.post("/contactos/cliente/buscar/", {"texto": texto}, follow=True)
                tiempo = perf_counter() - inicio
                self.assertEqual(respuesta.context["pagina"].paginator.count, esperados)
                self.assertLess(tiempo, SEGUNDOS_MAXIMOS)
