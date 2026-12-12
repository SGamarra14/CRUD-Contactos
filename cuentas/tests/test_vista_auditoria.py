from datetime import UTC, datetime
from unittest.mock import patch

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from contactos import services as contactos
from contactos.historial import fotos_de
from contactos.tests.utiles import (
    bytes_de_imagen,
    datos_de_contacto,
    datos_editados,
    foto,
    fotos_en_memoria,
)
from cuentas import services
from cuentas.models import AuditoriaCuenta, AuditoriaPermisos
from cuentas.tests.utiles import crear_admin, crear_usuario

IP = "198.51.100.9"


@fotos_en_memoria
class ListadoDeAuditoriaTests(TestCase):
    def setUp(self):
        self.admin = crear_admin(first_name="Ana", last_name="Díaz")
        self.cuenta = crear_usuario()
        self.client.force_login(self.admin)

    def ver(self, pestana, **filtros):
        return self.client.get(f"/auditoria/{pestana}/", filtros)

    def alternar_bloqueo(self, veces):
        for i in range(veces):
            operacion = services.desbloquear if i % 2 else services.bloquear
            operacion(self.cuenta.pk, actor=self.admin, ip=IP)

    def test_el_menu_abre_la_primera_pestana(self):
        pagina = self.client.get("/usuarios/")
        self.assertContains(pagina, 'href="/auditoria/"')
        # El panel técnico sigue aparte, al pie del menú.
        self.assertContains(pagina, 'href="/admin/"', count=1)
        self.assertRedirects(self.client.get("/auditoria/"), "/auditoria/contactos/")
        self.assertContains(self.ver("permisos"), "nav-item active", count=1)

    def test_cada_pestana_muestra_fecha_quien_accion_afectado_e_ip(self):
        with patch(
            "django.utils.timezone.now", return_value=datetime(2026, 3, 5, 2, 30, tzinfo=UTC)
        ):
            contactos.crear_contacto(**datos_de_contacto(), usuario=self.admin, ip=IP)
            services.asignar_permisos(self.cuenta.pk, ["ver_cliente"], actor=self.admin, ip=IP)
            services.bloquear(self.cuenta.pk, actor=self.admin, ip=IP)
        for pestana, accion, afectado in [
            ("contactos", "etiqueta-verde", "Rosa Quispe"),
            ("permisos", "etiqueta-violeta", "usuario@example.com"),
            ("cuentas", "etiqueta-gris", "usuario@example.com"),
        ]:
            pagina = self.ver(pestana)
            # 02:30 en UTC es la noche anterior en Lima.
            for texto in ("04/03/2026 21:30:00", "Ana Díaz", accion, afectado, IP, "1 cambio"):
                with self.subTest(pestana=pestana, texto=texto):
                    self.assertContains(pagina, texto)

    def test_los_filtros_se_aplican_y_se_conservan_al_paginar(self):
        self.alternar_bloqueo(50)
        filtros = {"usuario": self.admin.pk, "accion": "bloquear", "desde": "2020-01-01"}
        pagina = self.ver("cuentas", **filtros)
        self.assertContains(pagina, "25 cambios")
        self.assertContains(pagina, 'value="2020-01-01"')
        siguiente = f"?usuario={self.admin.pk}&amp;accion=bloquear&amp;desde=2020-01-01&amp;pagina=2"
        self.assertContains(pagina, f'href="{siguiente}"')
        self.assertEqual(len(self.ver("cuentas", **filtros, pagina=2).context["registros"]), 5)
        # En la dirección va el número de la cuenta, no su correo.
        self.assertNotRegex(pagina.content.decode(), r'(href|action)="[^"]*example\.com')

    def test_un_filtro_invalido_explica_el_error_y_no_filtra(self):
        self.alternar_bloqueo(2)
        for filtros, campo in [
            ({"desde": "ayer"}, "desde"),
            ({"desde": "2026-03-05", "hasta": "2026-03-04"}, "hasta"),
            ({"usuario": "999999"}, "usuario"),
            ({"accion": "borrar"}, "accion"),
        ]:
            with self.subTest(filtros=filtros):
                pagina = self.ver("cuentas", **filtros)
                self.assertEqual(list(pagina.context["filtros"].errors), [campo])
                self.assertContains(pagina, 'class="error"')
                self.assertContains(pagina, "2 cambios")

    def test_permisos_no_tiene_filtro_por_accion(self):
        self.assertContains(self.ver("cuentas"), 'name="accion"')
        self.assertNotContains(self.ver("permisos"), 'name="accion"')

    def test_sin_resultados_lo_indica(self):
        self.assertContains(self.ver("permisos"), "Todavía no hay cambios registrados.")
        self.assertContains(self.ver("permisos", hasta="2020-01-01"), "Ningún cambio cumple")

    def test_las_consultas_no_aumentan_con_los_registros(self):
        contactos.crear_contacto(**datos_de_contacto(), usuario=self.admin, ip=IP)
        services.asignar_permisos(self.cuenta.pk, ["ver_cliente"], actor=self.admin, ip=IP)
        self.alternar_bloqueo(1)
        antes = {}
        for pestana in ("contactos", "permisos", "cuentas"):
            with CaptureQueriesContext(connection) as consultas:
                self.ver(pestana)
            antes[pestana] = len(consultas)
        for i in range(8):
            contactos.crear_contacto(
                **datos_de_contacto(dni=f"4000000{i}"), usuario=self.admin, ip=IP
            )
            otra = crear_usuario(f"u{i}@example.com")
            services.asignar_permisos(otra.pk, ["ver_cliente"], actor=self.admin, ip=IP)
            services.bloquear(otra.pk, actor=self.admin, ip=IP)
        for pestana, cantidad in antes.items():
            with self.subTest(pestana=pestana), self.assertNumQueries(cantidad):
                self.ver(pestana)

    def test_solo_la_ve_un_administrador_y_una_pestana_desconocida_es_404(self):
        self.assertEqual(self.ver("otra").status_code, 404)
        self.assertEqual(self.client.post("/auditoria/cuentas/").status_code, 405)
        self.client.force_login(self.cuenta)
        for ruta in ("/auditoria/", "/auditoria/contactos/", "/auditoria/otra/"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(ruta).status_code, 403)


@fotos_en_memoria
class DetalleDeAuditoriaTests(TestCase):
    def setUp(self):
        self.admin = crear_admin(first_name="Ana", last_name="Díaz")
        self.cuenta = crear_usuario(first_name="Rosa", last_name="Quispe")
        self.contexto = {"actor": self.admin, "ip": IP}
        self.client.force_login(self.admin)

    def abrir(self, pestana, **opciones):
        """El detalle del cambio más reciente, por el enlace que ofrece el listado."""
        registro = self.client.get(f"/auditoria/{pestana}/").context["registros"][0]
        return self.client.get(f"/auditoria/{pestana}/{registro.id}/", **opciones)

    def test_el_listado_lo_abre_en_una_ventana_y_tambien_es_una_pagina(self):
        services.asignar_permisos(self.cuenta.pk, ["ver_cliente"], **self.contexto)
        registro = AuditoriaPermisos.objects.get()
        ruta = f"/auditoria/permisos/{registro.pk}/"
        self.assertContains(self.client.get("/auditoria/permisos/"), f'href="{ruta}"')
        self.assertNotContains(self.client.get(ruta, headers={"HX-Request": "true"}), "<html")
        self.assertContains(self.client.get(ruta), "<html")

    def test_un_cambio_de_permisos_marca_solo_el_tipo_que_cambio(self):
        services.asignar_permisos(self.cuenta.pk, ["ver_cliente"], **self.contexto)
        pagina = self.abrir("permisos")
        for texto in ("Ana Díaz", "admin@example.com", "Rosa Quispe", IP, "<div>Ninguno</div>"):
            with self.subTest(texto=texto):
                self.assertContains(pagina, texto)
        # Con fondo, icono y texto.
        self.assertContains(pagina, '<tr class="cambio">', count=1)
        self.assertContains(pagina, "ti-pencil")
        self.assertContains(pagina, "Cambió", count=1)
        self.assertNotContains(pagina, ">Foto")

    def test_una_edicion_de_cuenta_compara_y_las_demas_acciones_se_explican(self):
        services.editar_cuenta(
            self.cuenta.pk,
            correo="rosa@example.com",
            nombres="Rosa",
            apellidos="Quispe",
            **self.contexto,
        )
        pagina = self.abrir("cuentas")
        self.assertContains(pagina, "<div>usuario@example.com</div>")
        self.assertContains(pagina, "<div>rosa@example.com</div>")
        self.assertContains(pagina, '<tr class="cambio">', count=1)
        services.bloquear(self.cuenta.pk, **self.contexto)
        pagina = self.abrir("cuentas")
        self.assertContains(pagina, "La cuenta pasó a estar bloqueada")
        self.assertNotContains(pagina, "Antes")

    def test_un_contacto_muestra_la_foto_cambiada_y_la_borrada(self):
        quien = {"usuario": self.admin, "ip": IP}
        contacto = contactos.crear_contacto(**datos_de_contacto(), **quien)
        nueva = foto(bytes_de_imagen("PNG"), "nueva.png")
        contactos.editar_contacto(contacto.pk, **datos_editados(foto=nueva), **quien)
        pagina = self.abrir("contactos")
        self.assertContains(pagina, "Foto anterior")
        self.assertContains(pagina, "Foto nueva")
        self.assertContains(pagina, f'href="/contactos/{contacto.pk}/historial/"')
        # Es solo de lectura: la foto anterior se borra desde el historial del contacto.
        self.assertNotContains(pagina, "Borrar definitivamente")
        contacto.refresh_from_db()
        (anterior,) = [f for f in fotos_de(contacto).values() if not f.es_actual]
        contactos.borrar_foto_anterior(contacto.pk, anterior.id, **quien)
        self.assertContains(self.abrir("contactos"), "Se borró una foto anterior.")

    def test_lo_que_no_existe_responde_404_y_sin_ser_administrador_403(self):
        services.bloquear(self.cuenta.pk, **self.contexto)
        registro = AuditoriaCuenta.objects.get()
        # Cada registro solo se abre en su pestaña.
        for ruta in (f"otra/{registro.pk}", f"permisos/{registro.pk}", "cuentas/999999"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(f"/auditoria/{ruta}/").status_code, 404)
        self.client.force_login(crear_usuario("luz@example.com"))
        for ruta in (f"cuentas/{registro.pk}", "cuentas/999999"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(f"/auditoria/{ruta}/").status_code, 403)
