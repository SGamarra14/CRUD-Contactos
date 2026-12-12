from datetime import UTC, date, datetime
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase

from contactos import services as contactos
from contactos.tests.utiles import datos_de_contacto, datos_editados, fotos_en_memoria
from cuentas import services
from cuentas.auditoria import (
    CONSECUENCIAS,
    Pestana,
    acciones,
    autores,
    detalle,
    registros,
    resumir,
)
from cuentas.models import AuditoriaCuenta
from cuentas.tests.utiles import CONTRASENA, crear_admin, crear_usuario

IP = "198.51.100.9"


def en(*momento):
    """Hace que lo de dentro ocurra en ese momento, en UTC. Lima va cinco horas por detrás."""
    return patch("django.utils.timezone.now", return_value=datetime(*momento, tzinfo=UTC))


@fotos_en_memoria
class ConsultarAuditoriaTests(TestCase):
    def setUp(self):
        self.admin = crear_admin(first_name="Ana", last_name="Díaz")
        self.otro = crear_admin("otro@example.com")
        self.cuenta = crear_usuario(first_name="Rosa", last_name="Quispe")

    def permisos(self, *codigos, actor=None):
        services.asignar_permisos(self.cuenta.pk, codigos, actor=actor or self.admin, ip=IP)

    def resumen(self, pestana, **filtros):
        return [resumir(pestana, r) for r in registros(self.admin, pestana, **filtros)]

    def detalle(self, pestana, posicion=0):
        registro = registros(self.admin, pestana)[posicion]
        return detalle(self.admin, pestana, registro.pk)

    def filas(self, pestana, posicion=0):
        filas = self.detalle(pestana, posicion)["entrada"]["filas"]
        return {f["etiqueta"]: (f["antes"], f["despues"], f["cambio"]) for f in filas}

    # --- Forma común ---

    def test_las_tres_tienen_la_misma_forma_y_el_mas_reciente_va_primero(self):
        contacto = contactos.crear_contacto(**datos_de_contacto(), usuario=self.admin, ip=IP)
        contactos.eliminar_contacto(contacto.pk, usuario=self.otro, ip=IP)
        self.permisos("ver_cliente")
        services.bloquear(self.cuenta.pk, actor=self.admin, ip=IP)
        for pestana, esperado in {
            Pestana.CONTACTOS: ("otro@example.com", "eliminar", "Rosa Quispe", "Cliente"),
            Pestana.PERMISOS: ("Ana Díaz", "permisos", "Rosa Quispe", "usuario@example.com"),
            Pestana.CUENTAS: ("Ana Díaz", "bloquear", "Rosa Quispe", "usuario@example.com"),
        }.items():
            with self.subTest(pestana=pestana):
                r = self.resumen(pestana)[0]
                self.assertEqual((r.autor, r.accion, r.afectado, r.afectado_detalle), esperado)
                self.assertEqual(r.ip, IP)
        # El contacto ya no está en los tableros, pero sus cambios siguen aquí.
        self.assertEqual([r.accion for r in self.resumen("contactos")], ["eliminar", "crear"])

    def test_dice_si_lo_hizo_la_consola_o_el_sistema(self):
        for _ in range(services.MAXIMO_INTENTOS_FALLIDOS):
            services.autenticar(correo=self.admin.email, contrasena="incorrecta", ip=IP)
        with patch("sys.stdout"):
            call_command("desbloquear_admin", self.admin.email)
        consola, sistema = self.resumen("cuentas")
        self.assertEqual((consola.autor, consola.ip), ("Consola del servidor", "—"))
        self.assertEqual((sistema.autor, sistema.ip), ("Automático", IP))

    # --- Filtros ---

    def test_cada_filtro_y_todos_juntos(self):
        with en(2026, 3, 10, 15):
            services.bloquear(self.cuenta.pk, actor=self.admin, ip=IP)
        with en(2026, 3, 11, 15):
            services.desbloquear(self.cuenta.pk, actor=self.otro, ip=IP)
        with en(2026, 3, 12, 15):
            services.bloquear(self.cuenta.pk, actor=self.otro, ip=IP)
        for filtros, dias in [
            ({}, [12, 11, 10]),
            ({"desde": date(2026, 3, 11)}, [12, 11]),
            ({"hasta": date(2026, 3, 11)}, [11, 10]),
            ({"autor": self.otro}, [12, 11]),
            ({"accion": "bloquear"}, [12, 10]),
            (
                {
                    "desde": date(2026, 3, 11),
                    "hasta": date(2026, 3, 12),
                    "autor": self.otro,
                    "accion": "bloquear",
                },
                [12],
            ),
        ]:
            with self.subTest(filtros=filtros):
                self.assertEqual([r.fecha.day for r in self.resumen("cuentas", **filtros)], dias)

    def test_los_dias_son_completos_en_hora_de_lima(self):
        # El 5 de marzo en Lima va de las 05:00 del 5 a las 04:59 del 6, en UTC.
        momentos = [(5, 4, 59), (5, 5, 0), (6, 4, 59), (6, 5, 0)]
        for i, (dia, hora, minuto) in enumerate(momentos):
            with en(2026, 3, dia, hora, minuto):
                self.permisos(*(["ver_cliente"] if i % 2 == 0 else []))
        del_dia = self.resumen("permisos", desde=date(2026, 3, 5), hasta=date(2026, 3, 5))
        self.assertEqual([(r.fecha.day, r.fecha.hour) for r in del_dia], [(6, 4), (5, 5)])

    def test_solo_ofrece_a_quienes_hicieron_cambios_y_las_acciones_de_la_pestana(self):
        self.permisos("ver_cliente", actor=self.otro)
        self.assertEqual(list(autores("permisos")), [self.otro])
        self.assertEqual(list(autores("cuentas")), [])
        self.assertEqual(acciones("permisos"), [])
        self.assertIn(("restaurar", "Restaurar"), acciones("contactos"))
        self.assertIn(("bloquear", "Bloquear"), acciones("cuentas"))

    # --- Detalle ---

    def test_un_contacto_muestra_su_antes_y_despues(self):
        contacto = contactos.crear_contacto(**datos_de_contacto(), usuario=self.admin, ip=IP)
        contactos.editar_contacto(
            contacto.pk, **datos_editados(nombres="Luz"), usuario=self.admin, ip=IP
        )
        filas = self.filas("contactos")
        self.assertEqual(filas["Nombres"], (["Rosa"], ["Luz"], True))
        self.assertEqual(filas["DNI"], (["12345678"], ["12345678"], False))
        # También los registros antiguos, que guardaban el documento con otro nombre.
        antiguo = contactos.estado_completo(contacto)
        antiguo["numero_documento"] = antiguo.pop("dni")
        contacto.auditoria.create(
            accion="editar",
            datos_antes=antiguo,
            datos_despues=antiguo,
            usuario=self.admin,
            ip=IP,
        )
        self.assertEqual(self.filas("contactos")["DNI"][0], ["12345678"])

    def test_los_permisos_se_comparan_por_tipo(self):
        self.permisos("ver_cliente")
        self.permisos("ver_cliente", "editar_cliente")
        self.assertEqual(
            self.filas("permisos"),
            {
                "Clientes": (["Ver"], ["Ver", "Editar"], True),
                "Proveedores": (["Ninguno"], ["Ninguno"], False),
            },
        )

    def test_una_cuenta_compara_sus_datos_solo_al_editarla(self):
        services.editar_cuenta(
            self.cuenta.pk,
            correo="rosa@example.com",
            nombres="Rosa",
            apellidos="Quispe",
            actor=self.admin,
            ip=IP,
        )
        filas = self.filas("cuentas")
        self.assertEqual(filas["Correo"], (["usuario@example.com"], ["rosa@example.com"], True))
        self.assertFalse(filas["Apellidos"][2])
        # Cada una de las demás acciones tiene su frase.
        self.assertEqual(set(CONSECUENCIAS), set(AuditoriaCuenta.Accion) - {"editar"})
        services.bloquear(self.cuenta.pk, actor=self.admin, ip=IP)
        self.assertIn("bloqueada", self.detalle("cuentas")["consecuencia"])

    def test_nunca_aparece_una_contrasena(self):
        nueva = "Otra-Clave-De-Prueba-37"
        services.cambiar_contrasena(self.cuenta.pk, contrasena=nueva, actor=self.admin, ip=IP)
        self.cuenta.refresh_from_db()
        visto = str(self.detalle("cuentas")) + str(self.resumen("cuentas"))
        for secreto in (nueva, CONTRASENA, self.cuenta.password):
            self.assertNotIn(secreto, visto)

    # --- Acceso ---

    def test_quien_no_es_administrador_no_recibe_nada(self):
        self.permisos("ver_cliente")
        registro = registros(self.admin, "permisos").get()
        inactivo = crear_admin("inactivo@example.com", estado="inactivo")
        for persona in (self.cuenta, inactivo):
            with self.subTest(persona=persona.email):
                self.assertFalse(registros(persona, "permisos").exists())
                self.assertIsNone(detalle(persona, "permisos", registro.pk))
        self.assertIsNone(detalle(self.admin, "permisos", 999999))
