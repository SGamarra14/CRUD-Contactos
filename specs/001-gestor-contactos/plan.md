# Implementation Plan: Gestor de contactos

**Branch**: `001-gestor-contactos` | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-gestor-contactos/spec.md`

## Summary

Aplicación web para que una pequeña empresa gestione clientes y proveedores con acceso controlado, sin
perder información y con advertencia de duplicados. Es un monolito Django con pantallas renderizadas en el
servidor y PostgreSQL. Las reglas viven en servicios, la base de datos impone las que puede y cada cambio se
audita en la misma transacción.

Documentos relacionados:

- [research.md](research.md): decisiones y alternativas descartadas (R1 a R15).
- [data-model.md](data-model.md): tablas, restricciones y transiciones.
- [contracts/rutas.md](contracts/rutas.md) y [contracts/comandos.md](contracts/comandos.md): rutas y comandos.
- [quickstart.md](quickstart.md): puesta en marcha y validación.

## Technical Context

**Language/Version**: Python 3.12+ y Django 5.2 LTS

**Primary Dependencies**: django-environ, psycopg 3, Pillow, phonenumbers y argon2-cffi; Bootstrap 5 como
archivo estático local. Ninguna otra.

**Storage**: PostgreSQL 16+ con la extensión `unaccent`, también en desarrollo y pruebas. Las fotos se guardan
en `MEDIA_ROOT`, fuera de las URLs públicas.

**Testing**: Django `TestCase` contra PostgreSQL; `TransactionTestCase` solo para casos de concurrencia

**Target Platform**: servidor con Python; navegadores actuales de escritorio y móvil

**Project Type**: aplicación web monolítica renderizada en el servidor

**Performance Goals**: búsqueda en menos de 1 segundo con 5 000 contactos (SC-006)

**Constraints**: sin SPA, API REST ni frameworks de JavaScript; ningún dato personal en URLs ni logs; fotos de
hasta 2 MB (2 097 152 bytes)

**Scale/Scope**: una empresa, decenas de cuentas, unos 5 000 contactos y unas 10 pantallas además del admin

## Constitution Check

*GATE: revisado antes de la fase 0 y otra vez después de la fase 1. Resultado: cumple, sin excepciones.*

| Principio | Cómo lo cumple el plan |
|-----------|------------------------|
| I. Reglas en el servidor | Los servicios aplican todas las reglas. El JavaScript solo adelanta el aviso de documento repetido; el servidor la comprueba otra vez al guardar. |
| II. Integridad en dos niveles | `CHECK`, `UNIQUE`, `NOT NULL` y claves foráneas en [data-model.md](data-model.md). Cada servicio usa `transaction.atomic()`. Un trigger impide modificar o borrar la auditoría, que existe desde el primer commit que guarda contactos. |
| III. Seguro por defecto | `LoginRequiredMiddleware`, Argon2, CSRF, fotos validadas por contenido y servidas con sesión, búsqueda por POST y logs sin datos personales (R7, R8, R12, R13). |
| IV. Monolito ordenado | Un proyecto con dos apps. Las vistas y el admin llaman a servicios; las plantillas solo presentan. |
| V. Simplicidad | Solo las cinco dependencias aprobadas. Cada decisión no obvia está justificada en [research.md](research.md). |
| VI. Pruebas | Al menos una por regla y por control de seguridad (ver "Pruebas"). |
| VII. Agentes verificables | Cada paso termina con un resumen y revisión humana. Las propuestas corregidas se anotan para el README. |
| VIII. Git como bitácora | El orden de implementación está pensado para commits pequeños. `.gitignore` es lo primero. |
| IX. Documentación | [quickstart.md](quickstart.md) es la base del README. |

## Project Structure

### Documentation (this feature)

```text
specs/001-gestor-contactos/
├── spec.md
├── plan.md              # Este archivo
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rutas.md
│   └── comandos.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Lo genera /speckit-tasks
```

### Source Code (repository root)

```text
manage.py
requirements.txt
docker-compose.yml          # Solo PostgreSQL
.env.example
.gitignore
README.md
config/
├── settings.py             # Lee el entorno
├── urls.py
├── wsgi.py
├── apps.py                 # Activa el SitioAdmin
├── ip.py                   # IP de la petición
├── middleware.py           # Sesión obligatoria en toda página
├── registro.py             # Formateador de logs sin datos personales
└── tests/                  # Configuración, seguridad, privacidad y acceso global
cuentas/
├── models.py               # Usuario, AuditoriaCuenta
├── forms.py                # Inicio de sesión; alta, edición y contraseña en el admin
├── services.py             # Autenticación, bloqueo, estados, datos, rol, contraseñas y sesiones
├── views.py                # Entrar y salir
├── sitio_admin.py          # Admin sin inicio de sesión ni cambio de contraseña propios
├── admin.py                # Cuentas y su auditoría
├── management/commands/    # crear_usuario_prueba, desbloquear_admin
├── migrations/
├── templates/cuentas/
└── tests/
contactos/
├── models.py               # Contacto, Telefono, Correo, AuditoriaContacto
├── validadores.py          # Nombres, documentos, teléfonos y fotos: funciones puras
├── forms.py                # ContactoForm y formsets de teléfonos y correos
├── services.py             # Crear, editar, eliminar, restaurar, buscar, auditar y borrar fotos anteriores
├── historial.py            # Convierte la auditoría en datos legibles para la pantalla
├── views.py
├── admin.py                # AuditoriaContacto, solo lectura
├── migrations/
├── templates/contactos/
└── tests/
templates/                  # base.html, 403.html, 404.html, 500.html
static/
├── vendor/bootstrap/
└── js/                     # documento.js (advertencia) y formsets.js (filas de teléfonos y correos)
media/                      # Fotos; no se versiona
```

**Structure Decision**: un proyecto Django con las apps `cuentas` y `contactos`, según la estructura pedida. Se
añade `contactos/validadores.py` para que formularios y servicios usen las mismas funciones sin duplicarlas.

## Reparto de responsabilidades

| Capa | Hace | No hace |
|------|------|---------|
| Formulario | Limpia la entrada, llama a los validadores y asocia cada error a su campo | Decidir permisos o escribir en la base de datos |
| Servicio | Comprueba reglas y permisos, abre la transacción, guarda y audita | Conocer `request` o plantillas: recibe usuario e IP como argumentos |
| Modelo | Define datos y restricciones | Orquestar operaciones |
| Vista | Pasa los datos al servicio y elige la respuesta | Contener reglas de negocio |

Los servicios comprueban también lo que una llamada sin formulario podría saltarse: permisos, documento
permitido por tipo de contacto, confirmación de repetidos y mínimo de un teléfono y un correo.

**`cuentas/services.py`**

- `autenticar`: devuelve el resultado (correcto, genérico o bloqueada) y maneja el contador.
- `crear_cuenta`, `bloquear`, `desbloquear`, `desactivar`, `reactivar`, `cambiar_rol`, `cambiar_contrasena`.
- `cerrar_sesiones`: borra las sesiones abiertas de una cuenta.

**`contactos/services.py`**

- `crear_contacto`, `editar_contacto`, `eliminar_contacto`, `restaurar_contacto`.
- `buscar_ocupados`, `buscar_repetidos`: documento en el mismo tipo o en otro; los usan el aviso del formulario y
  el guardado.
- `buscar_contactos`: listado y búsqueda.
- `estado_completo`: diccionario que se guarda en la auditoría.

## Orden de implementación

Cada paso incluye sus pruebas y cabe en uno o pocos commits.

1. **Configuración y entorno**: `.gitignore`, `requirements.txt`, `docker-compose.yml`, proyecto, settings,
   formateador de logs y verificación de `SECRET_KEY`.
2. **Usuario personalizado**: `Usuario` y `AuditoriaCuenta` con su trigger, antes de la primera migración;
   servicio `crear_cuenta` y comando `crear_usuario_prueba`.
3. **Inicio de sesión y sesión persistente**: `autenticar`, bloqueo por intentos, cierre de sesión y
   `LoginRequiredMiddleware`.
4. **Modelos de contactos**: contactos, teléfonos, correos y auditoría, con restricciones, managers, `unaccent`
   y trigger.
5. **Validadores**: nombres, documentos, teléfonos y fotos.
6. **Crear y ver contactos**: con teléfonos, correos, foto y auditoría en la misma transacción, y la vista que
   sirve las fotos con sesión.
7. **Documento repetido**: comprobación en el servicio, confirmación y advertencia al llenar el formulario.
8. **Editar y eliminar**: con los permisos sobre el documento y la eliminación.
9. **Búsqueda y paginación**.
10. **Historial y restauración**: pantallas para el administrador.
11. **Administración de cuentas**: admin, acciones, último administrador y `desbloquear_admin`.
12. **README** y validación completa con [quickstart.md](quickstart.md).

Dos cambios respecto al orden propuesto al inicio:

- **La auditoría se adelanta** al paso 4, para que ningún cambio de contactos quede sin registro.
- **Teléfonos, correos y foto** entran junto con la creación, porque son obligatorios y un contacto sin ellos no
  sería válido.

## Pruebas

| Regla o control | Qué se comprueba |
|-----------------|------------------|
| Documento repetido | En el mismo tipo no guarda nunca; en otro, solo con confirmación. También con una petición directa y con dos a la vez; equivalencia entre DNI y RUC que empieza con 10, solo entre proveedores |
| Documento por tipo | Formatos, dígito verificador, RUC solo para proveedor y razón social solo con RUC; también en la base de datos |
| Cambio de documento | Un usuario normal que lo envía a mano recibe 403 y nada cambia |
| Nombres | Tildes, ñ, apóstrofo y guion aceptados; números, solo signos y más de 100 caracteres rechazados |
| Teléfonos | Nacionales e internacionales, válidos e inválidos; mismo número en otro formato; mínimo uno |
| Correos | Minúsculas, repetidos y mínimo uno |
| Foto | Extensión falsa, imagen dañada, 2 MB exactos, un byte más y ausencia al crear |
| Todo o nada | Un teléfono inválido o un fallo de auditoría no deja ningún cambio |
| Acceso sin sesión | Se recorren todas las rutas de [contracts/rutas.md](contracts/rutas.md), incluidas las fotos |
| Permisos | Un usuario normal recibe 403 en cada ruta de administrador |
| Contraseñas | Cortas y comunes rechazadas; se guardan con Argon2 |
| Bloqueo | Quinto intento, reinicio del contador, mensajes y cuenta inactiva que no pasa a bloqueada |
| Sesiones | Persistencia; cierre al bloquear, desactivar o cambiar la contraseña, también la propia; no reviven al reactivar |
| Último administrador | No se puede bloquear, desactivar ni quitarle el rol, tampoco con dos peticiones a la vez |
| Recuperación | `desbloquear_admin` recupera el acceso y deja registro |
| Auditoría | Una fila por operación con antes y después; `UPDATE` y `DELETE` fallan en la base de datos |
| Restauración | Documento sin otro contacto; en el mismo tipo, rechazada; en otro, con y sin confirmación |
| Búsqueda | Cada campo, parcial, tildes, sin repetidos, sin eliminados, sin texto en la URL y con 5 000 contactos |
| Privacidad | Un error de base de datos no escribe documentos, teléfonos ni correos en el log |
| Configuración | No arranca con `DEBUG=False` y la `SECRET_KEY` de ejemplo |

## Complexity Tracking

No hay violaciones de la constitución que justificar.
