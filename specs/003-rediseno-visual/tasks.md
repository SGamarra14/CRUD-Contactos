# Tasks: Rediseño visual corporativo

**Input**: Design documents from `specs/003-rediseno-visual/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: obligatorias (principio VI). Cada tarea incluye sus pruebas y solo termina cuando pasa toda la suite; por eso
no hay tareas de prueba separadas, salvo las que cruzan varias partes.

**Organization**: las tareas se agrupan por historia de usuario, en el orden de implementación del plan. La numeración
continúa la de la 002, que termina en T078.

**Estado al 2026-12-12**: terminadas T079 a T096 (base, US1, US2 y US3). T097 a T105 no se hicieron por falta de tiempo, salvo
la actualización del README para lo entregado, que es parte de T103.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: puede hacerse en paralelo (archivos distintos y sin depender de tareas pendientes)
- **[Story]**: historia a la que pertenece (US1 a US5)
- Las reglas de cada campo no se repiten aquí: se citan como `Entidad.campo` de [data-model.md](data-model.md)
- "rutas.md" y "ventanas.md" son los de `contracts/` en esta carpeta
- **Ajuste previsto**: cambio en una prueba existente que ya figura en el apartado "Excepciones" de plan.md. Si hace falta
  otro, la tarea se detiene y se consulta

## Forma de trabajo por tarea

La misma de la [001](../001-gestor-contactos/tasks.md): implementar con sus pruebas, ejecutar toda la suite, commits
atómicos en español y resumen. Lo que solo ocurre en el navegador se comprueba en Edge antes de cerrar la tarea. En cada
**Checkpoint** una persona revisa los cambios, y solo entonces se suben a GitHub.

---

## Phase 1: Setup (Shared Infrastructure)

Sin tareas: el proyecto ya existe y no se añaden paquetes ni migraciones. Las librerías del navegador entran con T079.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: la base, el menú y los componentes que usan todas las pantallas

**⚠️ CRITICAL**: ninguna historia puede empezar antes de terminar esta fase

- [X] T079 Crear `templates/base_minima.html` con los recursos y huellas de research.md R26 y la fuente Inter, `static/css/app.css` con la paleta de R30 sobre las variables de Tabler, y `static/img/logo.svg`; hacer que `templates/base.html` la extienda; probar en `config/tests/test_identidad.py` que todo recurso externo lleva versión fija, `integrity` y `crossorigin`, salvo la fuente; ajuste previsto en `config/tests/test_plantillas.py` (FR-086, FR-090)
- [X] T080 Ampliar `contactos/contexto.py` para entregar el menú: secciones permitidas con icono y sección activa, y enlace al panel técnico para administradores (research.md R32); construir con él el menú lateral de `templates/base.html`, con avatar, nombre, rol y cerrar sesión al pie, plegado en un botón en pantallas pequeñas y visible sin JavaScript; "Auditoría" sigue abriendo `/admin/` hasta T098; probar en `contactos/tests/test_menu.py` las secciones sin permisos, con cada tipo y como administrador, la sección activa y la página sin sesión (FR-089, FR-091, FR-092, FR-093)
- [X] T081 Crear `contactos/templatetags/componentes.py` con las etiquetas de tipo, estado, rol y acción, el avatar, `{% accion %}` sobre `puede` y `es_admin`, y el filtro `telefono`, con sus plantillas en `templates/components/` (research.md R31, R32 y R34); probar en `contactos/tests/test_componentes.py` el color de cada valor de la tabla "Etiquetas de color" de spec.md, las iniciales con y sin nombre, el nombre accesible de un botón de solo icono, que `{% accion %}` no escribe nada si `puede` lo niega, y el formato de números de varios países (FR-088, FR-089, FR-090)
- [X] T082 Definir en `templates/base.html` la cabecera común por bloques y crear en `templates/components/` `campo.html`, `empty_state.html`, `toast.html` y `paginacion.html`, que reemplazan a `templates/_campo.html` y `templates/_paginacion.html`; mostrar los mensajes de Django como avisos, los de error sin cierre automático; enlazar cada campo con su ayuda y sus errores para los lectores de pantalla; la paginación conserva los filtros de la dirección; probarlos en `config/tests/test_identidad.py` (FR-087, FR-090, FR-094, FR-095)

**Checkpoint**: todas las pantallas actuales se ven dentro de la base nueva y siguen funcionando.

---

## Phase 3: User Story 1 - Entrar y orientarse (Priority: P1) 🎯 MVP

**Goal**: entrada, menú, mensaje sin tableros y errores con la identidad nueva

**Independent Test**: entrar con una cuenta sin permisos, una que solo ve clientes y un administrador; recorrer el menú
con ratón, con teclado y a 360 px; provocar un 403 y un 404

- [X] T083 [P] [US1] Rediseñar `cuentas/templates/cuentas/entrar.html` sobre `base_minima.html` como tarjeta centrada, con los errores dentro y el correo conservado, sin cambiar los mensajes ni la vista; comprobar que `cuentas/tests/test_vistas.py` pasa sin ajustes (FR-100)
- [X] T084 [P] [US1] Rediseñar `contactos/templates/contactos/sin_tableros.html` y `templates/403.html` y `404.html` con el menú, y `templates/400.html`, `403_csrf.html` y `500.html` sobre `base_minima.html` (research.md R35); retirar `static/vendor/bootstrap/`; probar en `config/tests/test_identidad.py` que cada una tiene un botón para volver y que la 500 se muestra sin contexto ni base de datos; `contactos/tests/test_acceso_por_tipo.py`, que exige 404 idénticos, pasa sin ajustes (FR-101, FR-102)

**Checkpoint**: primera historia completa, revisada en Edge en escritorio y a 360 px. Revisión humana y push.

---

## Phase 4: User Story 2 - Trabajar con contactos sin salir del tablero (Priority: P1)

**Goal**: buscar, ver, crear, editar y eliminar contactos en ventanas, con teléfonos comprobados

**Independent Test**: con los cuatro permisos de Cliente, crear un contacto con errores a propósito, corregirlo, verlo,
editarlo y eliminarlo; repetir con una cuenta que solo puede ver

- [X] T085 [US2] Rediseñar `contactos/templates/contactos/tablero.html` y `eliminados.html`: pestañas según el menú, buscador con icono, tabla con avatar, nombre y DNI, primer teléfono y primer correo con "+N", acciones con `{% accion %}`, conteo en la cabecera y estado vacío distinto para "no hay" y "ninguno coincide"; recortar los nombres largos con CSS; probar en `contactos/tests/test_tableros.py` las pestañas, el "+N" y ambos estados vacíos, y en `contactos/tests/test_rendimiento.py` que abrir el tablero con 5 000 contactos tarda menos de 1 segundo; ajustes previstos en `test_tableros.py` y `test_acceso_a_contactos.py` (FR-103, FR-104, FR-108, SC-022)
- [X] T086 [US2] Crear `config/ventanas.py` con `mostrar` y `terminar`, `HtmxMiddleware` en `config/middleware.py` (registrado en `config/settings.py`), y los marcos `templates/components/modal.html` y `templates/base_ventana.html`; incluir en `templates/base.html` la ventana vacía con `hx-headers` y la configuración de HTMX, fuera de las páginas de error; probar en `config/tests/test_ventanas.py` cada caso de ventanas.md: página o ventana, 422, 204 con eventos en ASCII, `HX-Redirect` sin sesión, `Vary`, y CSRF con y sin la cabecera (FR-097, FR-099)
- [X] T087 [US2] Completar `static/js/app.js`: abrir y cerrar la ventana, foco devuelto por su dirección o al título, aviso de error si falla la red o el servidor, confirmación al cerrar con cambios sin guardar y avisos insertados como texto (research.md R27 y R29); convertir `contactos/templates/contactos/ficha.html` en la primera ventana, con `contactos/views.py` usando `mostrar`: foto grande, iniciales si no carga, enlaces `tel:` y `mailto:`, tipo y fechas; probar en `contactos/tests/test_ventanas_de_contacto.py` la ficha como página y como ventana, y en Edge el foco, Escape y los avisos (FR-095, FR-096, FR-098, FR-105)
- [X] T088 [US2] Pasar crear y editar a ventanas en `contactos/views.py` y `contactos/templates/contactos/formulario.html`, `_filas.html` y `_fila.html`: cuatro secciones, sin el tipo al editar, foto con vista previa dentro de `hx-preserve` (research.md R28), botón desactivado al enviar y aviso "Cliente guardado"; adaptar `static/js/formsets.js` a contenido que llega después; probar en `contactos/tests/test_ventanas_de_contacto.py` el 422 con todos los errores y lo escrito, el 204, el contacto eliminado mientras se editaba y el mismo envío sin HTMX; comprobar en Edge que se conservan la foto y las filas añadidas; ajuste previsto en `test_repetidos.py` (FR-097, FR-106, SC-018)
- [X] T089 [US2] Crear `contactos/prefijos.py` con la lista de países de research.md R34 y añadir el campo `pais` a `TelefonoForm` en `contactos/forms.py`; comprobar prefijo y clase en `limpiar_telefono` de `contactos/validadores.py` y pasar la clase desde `contactos/services.py`, según data-model.md `Telefono.numero`, `Telefono.pais` y `Telefono.tipo`; mostrar al editar el país guardado y el número nacional; probar en `contactos/tests/test_prefijos.py`, en el formulario y en el servicio: Perú por defecto, un número que no existe con el prefijo, uno pegado con otro prefijo, `+1` compartido, clase contraria en Perú y España, países que no la distinguen, `0800`, y la edición de un teléfono antiguo con la clase equivocada; ajustes previstos en `test_editar.py` (FR-120, FR-121, SC-025)
- [X] T090 [US2] Crear `templates/components/confirmacion.html` y usarlo en ventanas para `contactos/templates/contactos/eliminar.html` y `restaurar.html`, con el nombre del contacto; rediseñar como páginas `historial.html`, `_foto_del_historial.html` y `borrar_foto.html`; ajustar `contactos/views.py`; probar en `contactos/tests/test_ventanas_de_contacto.py` confirmar, cancelar y un contacto que ya no está disponible (FR-107, FR-108)
- [X] T091 [US2] Probar en `contactos/tests/test_nada_no_permitido.py`, con cada una de las 8 combinaciones de tipo y acción denegada, que ni el menú, ni las pestañas, ni la tabla, ni la ficha contienen la dirección o el texto de esa acción, como página y como ventana (FR-092, FR-103, SC-017)

**Checkpoint**: el trabajo diario con contactos está completo. Revisión humana y push.

---

## Phase 5: User Story 3 - Gestionar usuarios (Priority: P2)

**Goal**: encontrar una cuenta y cambiar sus datos, permisos, contraseña o estado desde una sola tabla

**Independent Test**: crear una cuenta, darle permisos, filtrarla por estado, cambiarle la contraseña, bloquearla y
desbloquearla sin salir de Usuarios

- [X] T092 [US3] Crear `buscar_cuentas` en `cuentas/selectores.py` (research.md R37), el formulario de búsqueda en `cuentas/forms.py` y la ruta `/usuarios/buscar/` de rutas.md en `cuentas/views.py` y `cuentas/urls.py`; rediseñar `cuentas/templates/cuentas/usuarios.html` con avatar, etiquetas, permisos, último acceso, filtro por estado y estado vacío; probar en `cuentas/tests/test_buscar_usuarios.py` nombre y correo sin tildes ni mayúsculas, cada estado, ambos a la vez, que el texto no está en ninguna dirección y que las consultas no aumentan con las cuentas; ajustes previstos en `test_vista_usuarios.py` y `config/tests/test_acceso_global.py` (FR-109, FR-110)
- [X] T093 [US3] Pasar a ventanas el alta y la edición en `cuentas/views.py` y `cuentas/templates/cuentas/usuario_formulario.html`, y rediseñar `usuario.html`; tras el alta de un usuario, ir a sus permisos (como página hasta T096; después, en la misma ventana); mostrar los requisitos de la contraseña; si se edita la cuenta propia, llevar toda la página a `/entrar/`; probar en `cuentas/tests/test_ventanas_de_usuario.py` el 422 sin contraseñas, el 204 y el `HX-Redirect` (FR-111, SC-018)
- [X] T094 [US3] Pasar a ventana el cambio de contraseña en `cuentas/views.py` y `cuentas/templates/cuentas/contrasena.html`, con los requisitos a la vista antes de escribir; probar en `cuentas/tests/test_ventanas_de_usuario.py` el 422 de cada requisito sin devolver la contraseña, el 204 y la cuenta propia (FR-097, FR-111)
- [X] T095 [US3] Crear la confirmación `/usuarios/<id>/confirmar/<operacion>/` de rutas.md en `cuentas/views.py`, `cuentas/urls.py` y `cuentas/templates/cuentas/confirmar.html`, con la consecuencia de cada operación; añadir a `usuarios.html` el menú de acciones según estado y rol, y enlazarlas también desde `usuario.html`; probar en `cuentas/tests/test_confirmar.py` el texto de cada una, que solo GET la muestra y no cambia nada, el rechazo del último administrador activo con su motivo, quitarse el propio rol, y el 403 y el 404; ajustes previstos en `test_vista_estado_y_rol.py` y `config/tests/test_acceso_global.py` (FR-109, FR-113)
- [X] T096 [US3] Pasar a ventana la matriz de permisos en `cuentas/views.py` y `cuentas/templates/cuentas/permisos.html`, con interruptores con nombre accesible; adaptar `static/js/permisos.js` a contenido que llega después; probar en `cuentas/tests/test_ventanas_de_usuario.py` el 422 de una acción sin *ver* conservando lo marcado, el 204 y la cuenta de administrador sin matriz, y en Edge el ajuste automático (FR-111, FR-112)

**Checkpoint**: la gestión de usuarios está completa en una sola pantalla. Revisión humana y push.

---

## Phase 6: User Story 4 - Consultar la auditoría (Priority: P2)

**Goal**: encontrar quién cambió qué y cuándo, y comparar el antes y el después

**Independent Test**: con cambios de dos personas en días distintos, encontrar una edición concreta con los filtros y
abrir su detalle

- [ ] T097 [US4] Crear `cuentas/auditoria.py` con `registros` y `detalle`, que dan a las tres auditorías la forma común de data-model.md, y permitir en `contactos/historial.py` el detalle de un solo registro; probar en `cuentas/tests/test_consultar_auditoria.py` cada filtro y todos juntos, los límites del día en hora de Lima, el orden, cambios hechos por consola o automáticos, registros antiguos de contactos, que nunca aparece una contraseña y que quien no es administrador no recibe nada (FR-114, FR-115)
- [ ] T098 [US4] Crear el listado: formulario de filtros en `cuentas/forms.py`, `cuentas/views_auditoria.py`, las rutas `/auditoria/` y `/auditoria/<pestana>/` de rutas.md en `cuentas/urls.py` y `cuentas/templates/cuentas/auditoria.html`, con tres pestañas; llevar ahí la sección "Auditoría" del menú en `contactos/contexto.py`; probar en `cuentas/tests/test_vista_auditoria.py` el contenido de cada pestaña, los filtros conservados al paginar, una fecha inválida o un rango al revés, que las consultas no aumentan con los registros, y el 403 y el 404; ajuste previsto en `config/tests/test_acceso_global.py` (FR-092, FR-114, FR-115, SC-023)
- [ ] T099 [US4] Crear el detalle `/auditoria/<pestana>/<id>/` en `cuentas/views_auditoria.py` y `cuentas/templates/cuentas/auditoria_detalle.html`, como ventana o página: antes y después lado a lado, uno debajo del otro en pantallas pequeñas, y los cambios marcados con fondo, icono y texto para lectores de pantalla; probar en `cuentas/tests/test_vista_auditoria.py` los tres tipos, la foto cambiada y la borrada, el 403 y el 404; ajuste previsto en `config/tests/test_acceso_global.py` (FR-116)

**Checkpoint**: la auditoría se consulta sin el panel técnico. Revisión humana y push.

---

## Phase 7: User Story 5 - Reconocer el panel técnico (Priority: P3)

**Goal**: el panel `/admin/` muestra la identidad del sistema, sin rediseñarse

**Independent Test**: entrar al panel con una cuenta de administrador y con una que no lo es

- [ ] T100 [US5] Ajustar `templates/admin/base_site.html` con el nombre, el logo, la fuente y sin modo oscuro, y crear `static/css/admin.css`, que asigna las variables de `app.css` a las del admin de Django (research.md R36); probar en `config/tests/test_identidad.py` que el panel carga ambos archivos y que `admin.css` no define colores propios; `cuentas/tests/test_sitio_admin.py` pasa sin ajustes (FR-117, FR-118)

**Checkpoint**: todas las historias completas. Revisión humana y push.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: comprobar lo que cruza todo el sistema y cerrar la documentación

- [ ] T101 [P] Probar en `config/tests/test_acceso_htmx.py` que toda ruta registrada, pedida con `HX-Request`, responde el mismo 403 o 404 que sin ella a una cuenta sin permisos, una con todos y un administrador, y que sin sesión responde `HX-Redirect` (FR-099, FR-119)
- [ ] T102 [P] Completar `config/tests/test_identidad.py`: ninguna plantilla contiene códigos de color, atributos `style` ni comprobaciones de rol o permisos, y toda pantalla con sesión usa la cabecera común (FR-086, FR-087, FR-094, SC-016)
- [ ] T103 [P] Actualizar `README.md` (stack y CDN, pantallas, reglas de teléfonos, seguridad de las ventanas, trabajo con la IA) y marcar con "→ 003" lo que cambia en `specs/001-gestor-contactos/contracts/rutas.md`, `specs/002-permisos-por-tipo/research.md` (R23) y `specs/002-permisos-por-tipo/contracts/rutas.md` (principio IX)
- [ ] T104 Recorrer en Edge, sobre una base temporal, los 18 pasos de `specs/003-rediseno-visual/quickstart.md` y sus tres repeticiones: solo teclado, a 360 px y sin JavaScript; medir el contraste de cada pantalla; buscar un cambio concreto entre 1 000 registros de auditoría; corregir lo que falle (FR-090, FR-091, SC-019, SC-020, SC-021, SC-023)
- [ ] T105 Comparar las pruebas que existían antes de T079 con las actuales y comprobar que solo cambió lo que enumera `specs/003-rediseno-visual/plan.md`, "Excepciones" (FR-119, SC-024)

**Checkpoint**: entrega final. Revisión humana y push.

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Foundational ─┬→ US1 ─┬→ US2 (T086 y T087) ─┬→ US3 ─┐
              │       │                      └→ US4 ─┼→ Polish
              └→ US5 ─┴──────────────────────────────┘
```

- **US1** y **US5** solo dependen de la base.
- **US2** crea las ventanas (T086 y T087), que necesitan US3 y US4. No usa nada de US1, pero va después por su orden en el
  plan.
- **US3** y **US4** no dependen entre sí, aunque comparten `cuentas/forms.py` y `cuentas/urls.py`.

### Within Each User Story

- Las tareas que comparten archivo van en orden: T085 a T091 en `contactos/`, T092 a T096 y T097 a T099 en `cuentas/`.
- En US2, T089 va después de T088, en un commit aparte: cambia una regla, no la apariencia.

### Parallel Opportunities

- **US1**: T083 y T084, en plantillas distintas.
- **Historias**: US5 (T100) puede hacerse en cualquier momento después de T079.
- **Polish**: T101, T102 y T103 a la vez.

## Parallel Example: después de T082

```text
US1: T083, inicio de sesión en cuentas/templates/cuentas/entrar.html
US1: T084, sin tableros y páginas de error en templates/
US5: T100, panel técnico en templates/admin/base_site.html
```

## Implementation Strategy

### MVP First

El MVP son las fases 2 a 4 (T079 a T091): US1 y US2. US1 por sí sola ya unifica el aspecto, pero el valor diario está en
trabajar con los contactos sin salir del tablero.

### Incremental Delivery

1. Base y US1: todo el sistema se ve igual, sin cambiar cómo funciona.
2. US2: contactos en ventanas y teléfonos comprobados.
3. US3: usuarios en una sola pantalla.
4. US4: auditoría con filtros.
5. US5: panel técnico con la misma identidad.
6. Polish: comprobaciones globales, README y recorrido en navegador.

## Notes

- Si una tarea contradice la constitución o la especificación, el agente se detiene y lo señala.
- El historial de Git no se reescribe: los errores se corrigen con commits nuevos.
- T105 no es un trámite: es lo que demuestra que el rediseño no cambió el comportamiento.
