# Implementation Plan: Permisos por tipo de contacto

**Branch**: `master` (feature `002-permisos-por-tipo`) | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/002-permisos-por-tipo/spec.md`

## Summary

Cada usuario accede solo a los tipos de contacto y a las acciones que le asigne un administrador. Se usan los permisos
de Django: 8 permisos propios en `Contacto`, asignados por usuario. Una sola función, `puede(usuario, accion, tipo)`,
decide el acceso, y toda lectura de contactos pasa por selectores que filtran por los tipos visibles. El tipo de un
contacto viene del tablero donde se crea y no cambia nunca. Las cuentas y sus permisos se gestionan en pantallas
propias, que reemplazan a las de `/admin/`.

Documentos relacionados:

- [research.md](research.md): decisiones y alternativas descartadas (R16 a R24; continúan las de la 001).
- [data-model.md](data-model.md): permisos, `AuditoriaPermisos` y cambios en `Contacto`.
- [contracts/rutas.md](contracts/rutas.md): rutas nuevas y modificadas, y qué responde cada una.
- [quickstart.md](quickstart.md): validación.

## Technical Context

**Language/Version**: Python 3.12+ y Django 5.2 LTS, como en la 001

**Primary Dependencies**: las de la 001. Ninguna nueva: los permisos son parte de `django.contrib.auth`.

**Storage**: PostgreSQL 16+. Una tabla nueva, un trigger nuevo y ninguna columna nueva en las tablas existentes.

**Testing**: Django `TestCase` contra PostgreSQL, con una matriz de tipo × acción × concedido/denegado

**Target Platform**: servidor con Python; navegadores actuales de escritorio y móvil

**Project Type**: aplicación web monolítica renderizada en el servidor

**Performance Goals**: los de la 001: búsqueda en menos de 1 segundo con 5 000 contactos. Comprobar los permisos añade
como máximo 2 consultas cortas por petición.

**Constraints**: un solo archivo nuevo de JavaScript, sin librerías (R18); ningún dato personal en URLs ni logs; un
permiso retirado deja de valer en la siguiente petición (FR-063)

**Scale/Scope**: decenas de cuentas, 8 permisos, 2 tableros y 5 pantallas de usuarios

## Constitution Check

*GATE: revisado antes de la fase 0 y otra vez después de la fase 1. Resultado: cumple, sin excepciones.*

| Principio | Cómo lo cumple el plan |
|-----------|------------------------|
| I. Reglas en el servidor | Los servicios comprueban el permiso aunque la vista ya lo haya hecho. Las plantillas solo ocultan lo que el servidor rechazaría. |
| II. Integridad en dos niveles | La base de datos impide cambiar el tipo, repetir el DNI en un tipo, registrar permisos inexistentes y modificar la auditoría. "Una acción exige *ver*" cruza varias filas, y ningún `CHECK` puede comprobarlo: lo garantiza el servicio, y `puede` no concede nada a una combinación inválida (R18). |
| III. Seguro por defecto | Una cuenta nueva no puede ver nada. Olvidar un filtro no muestra contactos, porque las vistas no tienen acceso al modelo (R19). |
| IV. Monolito ordenado | `permisos.py` y `selectores.py` forman parte de la capa de servicios: reglas y lectura. Las vistas traducen el resultado a 404 o 403. |
| V. Simplicidad | Sin dependencias ni grupos. El único JavaScript nuevo son unas líneas para las casillas de la matriz. Los registros de auditoría siguen en el admin de Django, en solo lectura (R23). |
| VI. Pruebas | Matriz completa de permisos y una prueba por cada vía de acceso (ver "Pruebas"). |
| VII. Agentes verificables | Cada fase termina con un resumen y revisión humana. |
| VIII. Git como bitácora | El orden está pensado para commits pequeños que dejan las pruebas en verde. |
| IX. Documentación | El README se actualiza en la última fase. |

## Decisiones del solicitante y cómo se aplican

| Indicación | Aplicación |
|------------|------------|
| 8 permisos en el `Meta` de `Contacto`, por usuario | Tal cual (R16). |
| Administradores: superusuarios o con todos los permisos | `puede` les concede todo por su rol, `is_staff`. No se usa `is_superuser`, para no mantener dos marcas del mismo rol (R17). |
| `puede(usuario, accion, tipo)` como único lugar que decide | Tal cual, en `contactos/permisos.py`. Lo usan servicios, selectores, vistas y menú (R17). |
| Toda consulta pasa por un selector | Tal cual, en `contactos/selectores.py`. Una prueba comprueba que `views.py` no importa `Contacto` (R19). |
| El tipo va en la URL al crear | Tal cual: `/contactos/cliente/nuevo/` y `/contactos/proveedor/nuevo/` (R20). |
| La edición excluye el tipo y nunca lo modifica | Tal cual. Además, una petición que traiga otro tipo se rechaza completa, como exige FR-074, y un trigger lo impide en la base de datos (R21). |
| `UniqueConstraint(tipo, dni)` condicionada, en la misma migración que retira la global | **Ya existe**: `contacto_dni_unico_por_tipo`, creada en la migración `contactos/0008`. No queda ninguna restricción global, así que no hace falta otra migración. |
| La caché de permisos dura una petición | Tal cual: no hay que invalidar nada (R22). |
| `AuditoriaPermisos` de solo inserción | Tal cual, en la app `cuentas`. La especificación hablaba de un solo registro de cuentas; se ajustó a dos (R24). |

## Project Structure

### Documentation (this feature)

```text
specs/002-permisos-por-tipo/
├── spec.md
├── plan.md              # Este archivo
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── rutas.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Lo genera /speckit-tasks
```

### Source Code (repository root)

Solo lo que se crea (+), cambia (~) o elimina (−):

```text
config/
├── settings.py                      ~ procesador de contexto y destino tras entrar
├── urls.py                          ~ la raíz lleva al primer tablero
└── tests/test_acceso_global.py      ~ rutas por permiso, no solo por rol
contactos/
├── permisos.py                      + los 8 permisos y quién puede hacer qué
├── selectores.py                    + todas las lecturas de contactos, incluida la búsqueda
├── contexto.py                      + tableros visibles para el menú
├── models.py                        ~ Meta.permissions
├── services.py                      ~ comprueba permisos; la búsqueda pasa a selectores
├── forms.py                         ~ sin el campo tipo
├── views.py                         ~ tableros; sin acceso al modelo
├── urls.py                          ~ rutas por tablero
├── migrations/0009, 0010            + permisos; trigger del tipo fijo
├── templates/contactos/             ~ listado, ficha, formulario; + sin_tableros.html
└── tests/                           + matriz de permisos, selectores, tipo fijo
cuentas/
├── models.py                        ~ AuditoriaPermisos
├── services.py                      ~ asignar_permisos; cambiar_rol retira permisos
├── forms.py                         ~ matriz; formularios sin dependencia del admin
├── views.py, urls.py                ~ pantallas de usuarios
├── admin.py                         ~ solo las auditorías; − CuentaAdmin
├── migrations/0005, 0006            + AuditoriaPermisos y su trigger
├── templates/cuentas/               + usuarios, usuario, usuario_formulario, permisos, contrasena
│                                    − cambiar_contrasena (era del admin)
└── tests/                           ~ las del admin pasan a las pantallas nuevas
static/js/permisos.js                + marcar una acción marca ver; desmarcar ver desmarca las acciones
templates/base.html                  ~ menú con los tableros y Usuarios
```

**Structure Decision**: se mantienen las dos apps. Los permisos viven en `contactos`, porque hablan de contactos;
asignarlos es una operación sobre cuentas y vive en `cuentas`. `contactos/permisos.py` no importa modelos, así que
`cuentas` puede usarlo sin dependencias circulares.

## Funciones principales

**`contactos/permisos.py`**

- `es_admin(usuario)`: cuenta activa con el rol.
- `puede(usuario, accion, tipo)`: un administrador, siempre; un usuario, si tiene *ver* y también el permiso de la acción.
- `tipos_visibles(usuario)` y `acciones_de(usuario, tipo)`: se calculan con `puede`.
- `tipos_sin_ver(permisos)`: tipos con alguna acción y sin *ver*; la usa la asignación.

**`contactos/selectores.py`** (todas reciben el usuario)

- `vigentes(usuario)`: contactos no eliminados de los tipos visibles.
- `accesibles(usuario)`: los que puede abrir por su dirección: los vigentes y, si es administrador, también los eliminados.
- `eliminados(usuario)`: todos para un administrador; ninguno para los demás.
- `buscar(usuario, tipo, texto)`: la búsqueda de la 001 sobre un tablero.
- `recien_eliminado(usuario, contacto_id)`: un contacto eliminado de un tipo visible, solo para avisar al guardar.

**`contactos/services.py`**: `crear_contacto` recibe el `tipo` aparte de los datos; `editar_contacto` ya no lo recibe.
`crear`, `editar` y `eliminar` exigen el permiso; `restaurar_contacto` y `borrar_foto_anterior`, `es_admin`.

**`cuentas/services.py`**: `asignar_permisos(cuenta_id, permisos, *, actor, ip)`.

## Orden de implementación

Primero la asignación y después las restricciones: así, en ningún commit queda un usuario sin acceso y sin forma de
dárselo. Cada paso incluye sus pruebas.

1. **Permisos**: `permisos.py`, `Meta.permissions`, migración y ayudas de prueba para dar permisos a una cuenta.
2. **Asignación**: `AuditoriaPermisos` con su trigger, `asignar_permisos`, cambio de rol y pantalla con la matriz y su
   `permisos.js`.
3. **Selectores y reglas de acceso**: `selectores.py`, servicios y vistas con 404 y 403, también en fotos e historial.
4. **Tableros**: rutas por tipo, búsqueda propia de cada uno, menú, inicio y mensaje sin tableros.
5. **Tipo fijo**: formulario sin tipo, servicio de edición, rechazo de otro tipo y trigger.
6. **Pantallas de usuarios**: listado, alta, edición, rol, estado y contraseña; retirar `CuentaAdmin`.
7. **Cierre**: matriz completa, acceso global, recorrido en navegador, README y documentos de la 001.

## Pruebas

| Qué se comprueba | Cómo |
|------------------|------|
| 8 combinaciones concedidas y denegadas (SC-011) | Matriz con `subTest` por petición HTTP real: concedido cambia los datos; sin la acción, 403; sin *ver*, 404; en los dos rechazos no cambia nada |
| Los servicios también comprueban | La misma matriz llamando a los servicios, sin pasar por las vistas |
| Ninguna fuga entre tipos (SC-009) | Cuenta solo de Cliente y otra solo de Proveedor: listado, conteo, paginación, búsqueda por cada dato, ficha, foto, historial y peticiones manuales. La respuesta es la misma que con un id inexistente |
| El tipo no cambia (SC-010) | POST con otro tipo como usuario y como administrador; y `UPDATE` directo, rechazado por la base de datos |
| DNI (SC-012) | Ya cubierto en `test_repetidos.py` y `test_restaurar.py`; se adapta a los tableros |
| Efecto inmediato (SC-013) | Dos peticiones con la misma sesión y un cambio de permisos entre ellas |
| Matriz y registro (SC-014) | Petición con una acción sin *ver*, rechazada; antes y después correctos; sin cambios no hay registro; el registro no se puede modificar |
| Gestión de usuarios | Las reglas de cuentas de la 001, ahora sobre las pantallas nuevas |
| Nada queda sin proteger | `test_acceso_global.py` recorre todas las rutas: una ruta nueva sin clasificar hace fallar la prueba |

El ajuste automático de las casillas ocurre en el navegador, así que se comprueba en el recorrido manual de la fase.

## Complexity Tracking

Sin excepciones a la constitución que justificar.
