# Implementation Plan: Rediseño visual corporativo

**Branch**: `master` (feature `003-rediseno-visual`) | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/003-rediseno-visual/spec.md`

## Summary

Todas las pantallas pasan a una misma identidad hecha con Tabler, y los formularios se abren en ventanas con HTMX. Cada
vista responde en su misma dirección una página completa o, si la pide HTMX, solo el contenido de la ventana. Los
permisos no cambian: el menú, las pestañas y los botones se construyen con el mismo `puede` que protege las vistas.

Se añaden tres cosas que no son solo apariencia, porque la especificación las pide: la auditoría con filtros, el
buscador de usuarios, y la comprobación de prefijo, número y clase de un teléfono.

Documentos relacionados:

- [research.md](research.md): decisiones y alternativas descartadas (R25 a R37; continúan las de la 002).
- [data-model.md](data-model.md): sin cambios en la base de datos; reglas de teléfonos y datos de la auditoría.
- [contracts/rutas.md](contracts/rutas.md): rutas nuevas y modificadas.
- [contracts/ventanas.md](contracts/ventanas.md): cómo se comunican el navegador y las vistas.
- [quickstart.md](quickstart.md): validación.

## Technical Context

**Language/Version**: Python 3.12+ y Django 5.2 LTS, como en la 001

**Primary Dependencies**: ninguna nueva en Python. En el navegador, desde un CDN y con versión fija: Tabler 1.8.2
(incluye Bootstrap 5), Tabler Icons 3.57.0, HTMX 2.0.11 y la fuente Inter. Reemplazan a Bootstrap local (R25).

**Storage**: PostgreSQL 16+, sin cambios: ninguna migración

**Testing**: Django `TestCase` contra PostgreSQL; recorrido en Edge para lo que solo ocurre en el navegador

**Target Platform**: servidor con Python; navegadores actuales de escritorio y móvil, desde 360 px de ancho

**Project Type**: aplicación web monolítica renderizada en el servidor

**Performance Goals**: los de la 001 (SC-022): menos de 1 segundo con 5 000 contactos

**Constraints**: contraste mínimo de 4.5:1; ningún color ni comprobación de permisos en las plantillas; todo funciona
sin JavaScript; ningún dato personal en URLs, logs ni almacenamiento del navegador

**Scale/Scope**: unas 20 pantallas, 15 componentes y 5 rutas nuevas

## Constitution Check

*GATE: revisado antes de la fase 0 y otra vez después de la fase 1. Resultado: cumple, sin excepciones.*

| Principio | Cómo lo cumple el plan |
|-----------|------------------------|
| I. Reglas en el servidor | La clase del teléfono se comprueba en el servicio, no solo en el formulario. Los interruptores y la vista previa son ayudas. |
| II. Integridad en dos niveles | No hay tablas ni columnas nuevas. Los planes telefónicos cambian con el tiempo, y un `CHECK` no puede consultarlos: la regla queda en el servicio. |
| III. Seguro por defecto | Las rutas nuevas exigen sesión y rol, y `test_acceso_global.py` falla si alguna queda sin clasificar. CSRF en todo envío, también de HTMX. Los scripts del CDN llevan SRI (R26). |
| IV. Monolito ordenado | Las vistas siguen delgadas. Las plantillas no deciden permisos: lo hace `puede`, a través de una etiqueta. |
| V. Simplicidad | HTMX evita una API y un framework de JavaScript. No se añade `django-htmx`: solo hace falta leer una cabecera. Las dependencias del navegador se justifican en R25. |
| VI. Pruebas | Las mismas comprobaciones de permisos para las peticiones de HTMX, y pruebas de cada regla nueva. |
| VII. Agentes verificables | Cada paso termina con un resumen y revisión humana. |
| VIII. Git como bitácora | Un commit por paso como mínimo, con las pruebas en verde. |
| IX. Documentación | El README se actualiza en el último paso: stack, CDN, reglas de teléfonos y trabajo con la IA. |

## Decisiones del solicitante y cómo se aplican

| Indicación | Aplicación |
|------------|------------|
| Tabler, Tabler Icons e Inter desde CDN, con versión fija, SRI y `crossorigin` donde se pueda | Tal cual, desde jsDelivr. Google Fonts no admite SRI: entrega un archivo distinto a cada navegador (R26). |
| Modales con HTMX: 422 con errores; éxito con `HX-Trigger` | Tal cual (R27). Se añade `hx-preserve` para no perder la foto elegida (R28). |
| CSRF en `hx-headers` desde `base.html` | En la ventana que incluye `base.html`, no en `<body>`: ahí pondría un token distinto en cada página 404, y una prueba de seguridad exige que todas sean idénticas (R27). |
| Sin HTMX, las mismas URLs como páginas completas | Tal cual: una plantilla por pantalla, que cambia de marco (R27). |
| `app.css` con variables que sobrescriben las de Tabler; ningún color en plantillas | Tal cual; una prueba lo comprueba (R30). |
| Componentes en `templates/components/` | Tal cual (R31). |
| Menú, pestañas y acciones con el helper central | Tal cual, con un procesador de contexto y la etiqueta `{% accion %}` (R32). |
| Teléfonos con `phonenumbers` en un filtro | Tal cual: el filtro `telefono` (R34). |
| `/admin` con `base_site.html` y variables CSS | Tal cual, sin paquetes (R36). |
| 403, 404 y 500 en `templates/`, con 500 sobre una base sin menú | Tal cual. También 400 y el error de CSRF, que Django muestra sin sesión (R35). |
| No se modifican models, services, selectors, permisos ni tests | Se cumple, salvo lo que obliga la especificación: ver el apartado siguiente. |
| Orden de implementación | Tal cual, con un paso final de cierre: ver "Orden de implementación". |

## Excepciones a "no se modifican services ni tests"

La indicación choca en tres puntos con la especificación, o con otra indicación del mismo plan. Se aplica la
especificación, con el cambio más pequeño posible.

**1. Una llamada en `contactos/services.py`** (FR-121). El servicio limpia hoy cada teléfono sin pasar su clase. Debe
pasarla para comprobar que coincide. Si la regla estuviera solo en el formulario, otra vía de entrada se la saltaría.

**2. Pruebas existentes.** Se conservan los textos y el HTML actuales siempre que no estorben al diseño. Esta es la
lista completa de los ajustes:

| Prueba | Ajuste | Motivo |
|--------|--------|--------|
| `config/tests/test_plantillas.py`, Bootstrap local | Comprueba que todo recurso externo lleve versión fija y SRI, salvo la fuente | Exige que `base.html` no tenga `https://`, lo contrario de usar un CDN |
| `config/tests/test_acceso_global.py` | Añadir las rutas nuevas a su lista | La prueba está hecha para fallar hasta que se clasifiquen |
| `contactos/tests/test_editar.py`, intercambiar dos números | Números válidos para su clase | Guarda móviles como fijos (FR-121) |
| `contactos/tests/test_editar.py`, datos actuales | El teléfono se busca como `987 654 321` | El prefijo pasa a la lista (FR-120) |
| `contactos/tests/test_repetidos.py`, guardar en otro tipo | Busca "Proveedor guardado" | Texto del aviso (FR-095) |
| `contactos/tests/test_tableros.py`, botón de nuevo | Busca la dirección y el texto por separado | El icono va entre ambos (FR-089) |
| `contactos/tests/test_acceso_a_contactos.py`, tipo del eliminado | Busca la etiqueta | `<td>Cliente</td>` pasa a ser una etiqueta (FR-088) |
| `cuentas/tests/test_vista_usuarios.py`, listado | Busca las etiquetas de rol y estado | Igual que el anterior |
| `cuentas/tests/test_vista_estado_y_rol.py`, acciones visibles | Busca el enlace a la confirmación | Las acciones pasan de un botón directo a una ventana (FR-113) |

Las comprobaciones de permisos, sesiones, integridad y registro de auditoría no se tocan. Si al implementar hace falta
otro ajuste, se detiene el paso y se consulta.

**3. Más que vistas parciales.** La especificación pide pantallas que no existen: auditoría (FR-114 a FR-116), búsqueda
de usuarios (FR-110) y confirmación de acciones (FR-113). Son 5 rutas nuevas.

## Project Structure

### Documentation (this feature)

```text
specs/003-rediseno-visual/
├── spec.md
├── plan.md              # Este archivo
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rutas.md
│   └── ventanas.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Lo genera /speckit-tasks
```

### Source Code (repository root)

Solo lo que se crea (+), cambia (~) o elimina (−):

```text
config/
├── settings.py                      ~ middleware y procesador de contexto
├── urls.py                          ~ /auditoria/
├── middleware.py                    ~ + HtmxMiddleware
├── ventanas.py                      + responder como página o ventana; aviso de éxito
└── tests/                           + test_ventanas.py, test_identidad.py; ~ las dos de la tabla
contactos/
├── contexto.py                      ~ el menú completo, con iconos y sección activa
├── validadores.py                   ~ limpiar_telefono comprueba prefijo y clase
├── prefijos.py                      + lista de países con su prefijo
├── services.py                      ~ pasa la clase al validador (una llamada)
├── historial.py                     ~ detalle de un solo registro, para la auditoría
├── forms.py                         ~ prefijo en cada teléfono
├── views.py                         ~ responden con ventanas.py
├── templatetags/componentes.py      + etiquetas de color, avatar, {% accion %} y filtro telefono
├── templates/contactos/             ~ todas
└── tests/                           + prefijos, componentes, ventanas; ~ las de la tabla
cuentas/
├── selectores.py                    + búsqueda y filtro de usuarios
├── auditoria.py                     + lectura y filtros de las tres auditorías
├── forms.py                         ~ + buscador y filtros
├── views.py                         ~ buscar, confirmar y ventanas
├── views_auditoria.py               + listado y detalle
├── urls.py                          ~ rutas nuevas
├── templates/cuentas/               ~ todas; + confirmar, auditoria, auditoria_detalle
└── tests/                           + búsqueda, confirmación, auditoría, ventanas; ~ las de la tabla
templates/
├── base_minima.html                 + cabecera HTML y recursos, sin menú ni sesión
├── base_centrada.html               + tarjeta sin menú: inicio de sesión y errores sin sesión
├── base_ventana.html                + una ventana abierta como página
├── base.html                        ~ extiende la anterior: menú, avisos y ventana
├── 400, 403, 403_csrf, 404, 500     ~ mismo diseño
├── admin/base_site.html             ~ nombre, logo y colores
├── components/                      + los de R31
└── _campo.html, _paginacion.html    − pasan a components/
static/
├── css/app.css                      + identidad y componentes
├── css/admin.css                    + colores del panel técnico, a partir de app.css
├── js/app.js                        + ventana, avisos, foco, cambios sin guardar y vista previa
├── js/formsets.js, js/permisos.js   ~ funcionan también con contenido que llega después
├── img/logo.svg                     +
└── vendor/bootstrap/                − reemplazado por Tabler
```

**Structure Decision**: se mantienen las dos apps. La auditoría va en `cuentas`, que ya contiene dos de los tres
registros y puede leer de `contactos`. Lo común a ambas apps, como responder en ventana, va en `config`.

## Funciones principales

**`config/ventanas.py`**

- `mostrar(request, plantilla, contexto)`: página completa, o solo su contenido si la pide HTMX. Tras un envío con
  errores desde HTMX, responde 422.
- `exito(request, mensaje, destino, ...)`: sin HTMX, guarda el aviso y redirige, como hoy. Con HTMX, 204 y los eventos
  para cerrar la ventana, refrescar el listado y mostrar el aviso.

**`contactos/validadores.py`**: `limpiar_telefono(texto, pais="PE", tipo=None)`. Sin los argumentos nuevos se comporta
como hoy, así que la búsqueda no cambia.

**`contactos/templatetags/componentes.py`**: `{% accion "editar" contacto.tipo ruta %}` muestra el botón solo si `puede`
lo permite.

**`cuentas/selectores.py`**: `buscar_cuentas(texto, estado)`.

**`cuentas/auditoria.py`**: `registros(usuario, pestana, filtros)` y `detalle(usuario, pestana, registro_id)`. No
entregan nada a quien no es administrador, aunque la vista olvidara comprobarlo.

## Orden de implementación

Un commit por paso como mínimo, con todas las pruebas pasando.

1. **Base**: `base_minima.html`, `base.html`, `app.css`, menú y logo.
2. **Componentes**: plantillas, etiquetas, filtro de teléfonos y sus pruebas.
3. **Inicio de sesión, sin tableros y errores**. Retirar `static/vendor/bootstrap`.
4. **Contactos**: pestañas, listado, buscador, paginación y estados vacíos; también eliminados.
5. **Ventanas de contacto**: `ventanas.py`, `HtmxMiddleware` y `app.js`; ver, crear, editar, eliminar, restaurar e
   historial. Prefijos y clase del teléfono, en un commit aparte.
6. **Usuarios**: listado, búsqueda, filtro, formularios, contraseña y confirmaciones.
7. **Permisos**: matriz con interruptores.
8. **Auditoría**: listado, filtros y detalle.
9. **Panel `/admin`**: nombre, logo y colores.
10. **Cierre**: recorrido en Edge de escritorio y celular, medición de contraste, README y notas en la 001.

Entre los pasos 1 y 8, las pantallas aún no rediseñadas se ven con la base nueva y siguen funcionando: Tabler conserva
las clases de Bootstrap que ya usan. Hasta el paso 8, "Auditoría" sigue abriendo el panel técnico.

## Pruebas

| Qué se comprueba | Cómo |
|------------------|------|
| HTMX no abre ninguna puerta | Las matrices de permisos y rutas de la 002, repetidas con la cabecera `HX-Request`: los mismos 403 y 404 |
| Nada no permitido a la vista (SC-017) | Con cada una de las 8 combinaciones, el HTML no contiene la dirección ni el texto de lo denegado |
| Errores sin cerrar la ventana (SC-018) | Cada formulario enviado por HTMX con errores responde 422 con lo escrito y sin contraseñas |
| Éxito | 204 con los eventos esperados; sin HTMX, el mismo envío redirige como siempre |
| Sesión perdida | Una petición de HTMX sin sesión recibe `HX-Redirect` a `/entrar/`, no el formulario de entrada dentro de la ventana |
| CSRF | Un envío de HTMX sin token, rechazado; con el token de la cabecera, aceptado |
| Teléfonos (SC-025) | Prefijo, número y clase, en el formulario y en el servicio, con países que distinguen la clase y países que no |
| Búsqueda de usuarios | Por nombre y correo, sin tildes ni mayúsculas, con estado; el texto no aparece en ninguna dirección |
| Auditoría | Cada filtro y su combinación, límites del día en hora de Lima, paginación, detalle y 403 para quien no es administrador |
| Identidad (SC-016) | Ninguna plantilla contiene colores ni comprobaciones de rol; todo recurso externo lleva versión fija y SRI, salvo la fuente |
| Navegador (SC-019 a SC-021) | Recorrido en Edge: teclado, foco, Escape, foto conservada, 360 px, contraste y uso sin JavaScript |

## Complexity Tracking

Sin excepciones a la constitución que justificar.
