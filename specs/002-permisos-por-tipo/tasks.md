# Tasks: Permisos por tipo de contacto

**Input**: Design documents from `specs/002-permisos-por-tipo/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: obligatorias (principio VI y SC-011). Cada tarea incluye sus pruebas y solo termina cuando pasa toda la suite;
por eso no hay tareas de prueba separadas, salvo las que cruzan varias partes.

**Organization**: las tareas se agrupan por historia de usuario. La numeración continúa la de la 001, que termina en T056.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: puede hacerse en paralelo (archivos distintos y sin depender de tareas pendientes)
- **[Story]**: historia a la que pertenece (US1 a US4)
- Las reglas de cada campo no se repiten aquí: se citan como `Entidad.campo` de [data-model.md](data-model.md)
- "contracts/rutas.md" y "research.md" son los de esta carpeta

## Forma de trabajo por tarea

La misma de la [001](../001-gestor-contactos/tasks.md): implementar con sus pruebas, ejecutar toda la suite, commits
atómicos en español y resumen. En cada **Checkpoint** una persona revisa los cambios, y solo entonces se suben a GitHub.

---

## Phase 1: Setup (Shared Infrastructure)

Sin tareas: el proyecto ya existe y esta función no añade dependencias ni configuración de entorno.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: los 8 permisos y la función que decide el acceso, que usan todas las historias

**⚠️ CRITICAL**: ninguna historia puede empezar antes de terminar esta fase

- [X] T057 Declarar los 8 permisos y vaciar `default_permissions` en `Contacto.Meta` de `contactos/models.py`, con la migración `contactos/migrations/0009_permisos_por_tipo.py` (data-model.md, "Permisos"; research.md R16); probar en `contactos/tests/test_modelos.py` que tras migrar existen exactamente esos 8 para `Contacto` y que una cuenta nueva no tiene ninguno (FR-058, FR-061, FR-065)
- [X] T058 Crear `contactos/permisos.py` sin importar modelos, con `es_admin`, `puede`, `tipos_visibles`, `acciones_de` y `tipos_sin_ver` (plan.md, "Funciones principales"; research.md R17 y R18), y añadir a `crear_usuario` de `cuentas/tests/utiles.py` un parámetro `permisos`; probar en `contactos/tests/test_permisos.py` las 8 combinaciones concedidas y denegadas, que una acción sin *ver* no concede nada, que un administrador puede todo y que una cuenta bloqueada o inactiva no puede nada, aunque sea administradora (FR-058, FR-060, FR-062)

**Checkpoint**: `puede` responde bien en todos los casos; nada cambia todavía en las pantallas.

---

## Phase 3: User Story 2 - Asignar permisos a un usuario (Priority: P1)

**Goal**: un administrador asigna permisos con una matriz, y cada cambio queda registrado

**Independent Test**: marcar y desmarcar casillas de una cuenta, comprobar lo guardado y revisar el registro

Va antes que la historia 1, también P1, para que nunca haya usuarios sin acceso y sin forma de dárselo.

- [X] T059 [US2] Crear `AuditoriaPermisos` en `cuentas/models.py`, con las migraciones `cuentas/migrations/0005_auditoriapermisos.py` y `0006_auditoriapermisos_solo_insercion.py`, que reutiliza la función del trigger existente (research.md R24); aplicar las reglas de data-model.md `AuditoriaPermisos.cuenta`, `AuditoriaPermisos.actor`, `AuditoriaPermisos.permisos_antes`, `AuditoriaPermisos.permisos_despues`, `AuditoriaPermisos.ip` y `AuditoriaPermisos.created_at`; registrarla en solo lectura en `cuentas/admin.py`; probar cada restricción y el trigger contra la base de datos en `cuentas/tests/test_auditoria.py`, y en `cuentas/tests/test_admin_auditoria.py` que solo la ve un administrador (FR-083, FR-084, FR-085)
- [X] T060 [US2] Implementar `asignar_permisos` en `cuentas/services.py`, que reserva la cuenta, lee los permisos de la tabla y no de la caché (research.md R22), y guarda el cambio y su registro en una transacción; probar en `cuentas/tests/test_asignar_permisos.py` el antes y el después, una acción sin *ver* (rechazada sin cambios, con el tipo en el mensaje), un código desconocido, guardar sin cambios (sin registro), una cuenta de administrador, un actor que no es administrador, un fallo del registro y dos administradores a la vez (FR-059, FR-062, FR-083, FR-084, SC-014)
- [X] T061 [US2] Retirar los permisos asignados en `cambiar_rol` de `cuentas/services.py` al dar el rol de administrador, con su registro en la misma transacción (research.md R24); probar en `cuentas/tests/test_estados.py` que al quitar el rol la cuenta queda sin permisos, y que bloquear, desactivar, reactivar o cambiar la contraseña no los modifica (FR-064)
- [X] T062 [US2] Crear la pantalla `/usuarios/<id>/permisos/` de contracts/rutas.md en `cuentas/forms.py`, `cuentas/views.py`, `cuentas/urls.py`, `cuentas/templates/cuentas/permisos.html` y `static/js/permisos.js` (marcar una acción marca *ver* de ese tipo; desmarcar *ver* desmarca sus acciones), con un enlace provisional desde `cuentas/admin.py`; probar en `cuentas/tests/test_vista_permisos.py` lo que muestra y guarda, el rechazo de una acción sin *ver* conservando lo marcado, la cuenta de administrador sin matriz, la cuenta inexistente y el 403 a un usuario normal por GET y POST; clasificar la ruta en `config/tests/test_acceso_global.py` (FR-059, FR-060, FR-080)

**Checkpoint**: se pueden asignar permisos y ver su registro, aunque todavía no limitan nada. Revisión humana y push.

---

## Phase 4: User Story 1 - Cada usuario accede solo a lo asignado (Priority: P1)

**Goal**: cada persona ve solo sus tableros y hace solo lo que tiene permitido; lo demás no existe para ella

**Independent Test**: con una cuenta que solo ve clientes y otra que solo ve proveedores, recorrer listado, búsqueda,
fichas y fotos, y enviar a mano peticiones sobre el otro tipo

- [X] T063 [US1] Crear `contactos/selectores.py` con `vigentes`, `accesibles`, `eliminados`, `buscar` y `recien_eliminado` (plan.md, "Funciones principales"; research.md R19); probar cada uno en `contactos/tests/test_selectores.py` con una cuenta sin permisos, una de cada tipo, una con ambos y un administrador; pasar `contactos/tests/test_buscar.py` y `contactos/tests/test_rendimiento.py` a `buscar`, con el mismo límite de 1 segundo (FR-066, SC-009)
- [X] T064 [US1] Exigir los permisos en `contactos/services.py`: `crear`, `editar` y `eliminar` con `puede`, y `restaurar`, borrar fotos y cambiar el DNI con `es_admin`; reservar el contacto a partir del selector, para que uno no visible sea inexistente; probar en `contactos/tests/test_permisos_en_servicios.py` la matriz de tipo × acción concedida y denegada sin pasar por las vistas, sin cambios ni registros al denegar, y dar permisos a las cuentas de las pruebas existentes de `contactos/tests/` (FR-066, FR-068, FR-072, SC-011)
- [X] T065 [US1] Crear los tableros: conversor de tipo y rutas `/contactos/`, `/contactos/<tipo>/` y `/contactos/<tipo>/buscar/` de contracts/rutas.md en `contactos/urls.py` y `contactos/views.py`, con una búsqueda por tablero en la sesión (research.md R20); crear `contactos/contexto.py` con los tableros del menú y `contactos/templates/contactos/sin_tableros.html`; ajustar `contactos/templates/contactos/tablero.html` (antes `listado.html`), `templates/base.html`, `templates/admin/base_site.html`, `config/settings.py` y `config/urls.py`, y retirar `buscar_contactos` de `contactos/services.py`; probar en `contactos/tests/test_tableros.py` el primer tablero visible, el mensaje sin tableros, el 404 del tablero no visible, los conteos y la paginación, que una búsqueda no pase al otro tablero y que el menú solo muestre lo visible (FR-066, FR-067, FR-069, FR-070, FR-071)
- [X] T066 [US1] Aplicar selectores y respuestas 404 y 403 a todas las rutas de un contacto en `contactos/views.py`, según "Orden de las comprobaciones" de contracts/rutas.md, sin importar `Contacto`; mostrar en `contactos/templates/contactos/ficha.html` y `tablero.html` solo las acciones de `acciones_de`, y en `eliminados.html` el tipo; probar en `contactos/tests/test_acceso_a_contactos.py` ficha, foto, editar, eliminar, historial, fotos anteriores y restaurar, el aviso de contacto eliminado durante la edición solo a quien ve ese tipo, y que `views.py` no tiene acceso al modelo (FR-066, FR-067, FR-068, FR-072)
- [X] T067 [US1] Probar en `contactos/tests/test_acceso_por_tipo.py`, por petición HTTP, la matriz de *ver*, *editar* y *eliminar* por tipo, concedida y denegada; que una cuenta de un solo tipo no obtiene ningún dato del otro por listado, conteo, paginación, búsqueda por cada dato, ficha, foto, historial ni petición manual, con la misma respuesta que un id inexistente; y que un permiso retirado deja de valer en la siguiente petición sin cerrar la sesión (FR-063, FR-066, FR-067, SC-009, SC-011, SC-013)

**Checkpoint**: los permisos limitan el acceso. Hasta terminar la historia 3, quien edita todavía puede cambiar el tipo.
Revisión humana y push.

---

## Phase 5: User Story 3 - Tipo fijo según el tablero (Priority: P2)

**Goal**: el tipo viene del tablero donde se crea el contacto y no cambia por ningún medio

**Independent Test**: crear un contacto desde cada tablero, editarlo y enviar a mano una edición con otro tipo

- [X] T068 [US3] Crear contactos desde el tablero: reemplazar `/contactos/nuevo/` por `/contactos/<tipo>/nuevo/` en `contactos/urls.py` y `contactos/views.py`; quitar `tipo` de `ContactoForm` en `contactos/forms.py`; en `contactos/services.py`, `crear_contacto` recibe el tipo aparte y `editar_contacto` deja de recibirlo; mostrar el tipo sin poder elegirlo en `contactos/templates/contactos/formulario.html`; añadir *agregar* a la matriz de `contactos/tests/test_acceso_por_tipo.py` y adaptar `test_vistas_crear.py`, `test_crear.py`, `test_editar.py`, `test_formularios.py`, `test_repetidos.py` y `test_restaurar.py`, conservando las pruebas de DNI en el mismo tipo, en el otro y al restaurar, y que editar o eliminar uno de los dos contactos con el mismo DNI no afecta al otro (FR-073, FR-075, FR-076, FR-077, FR-078, SC-011, SC-012)
- [X] T069 [US3] Rechazar completa en `contactos/forms.py` una petición de crear o editar que traiga un `tipo` distinto al del tablero o al del contacto, con el mensaje de contracts/rutas.md (research.md R21); probar en `contactos/tests/test_tipo_fijo.py` por POST, como usuario y como administrador, que no cambia ningún dato ni queda registro, y que enviar el mismo tipo sí guarda (FR-074, SC-010)
- [X] T070 [P] [US3] Crear el trigger `contacto_tipo_fijo` en `contactos/migrations/0010_tipo_fijo.py` (data-model.md, "Contacto"); probar en `contactos/tests/test_modelos.py` que `save()` y `update()` no pueden cambiar el tipo y que guardar sin tocarlo funciona (FR-074, SC-010)

**Checkpoint**: se cumplen SC-009 y SC-010 completos. Revisión humana y push.

---

## Phase 6: User Story 4 - Gestionar usuarios en una pantalla propia (Priority: P2)

**Goal**: cuentas y permisos se gestionan en un solo lugar, con el diseño del sistema

**Independent Test**: crear una cuenta, asignarle permisos, corregirla, bloquearla, desbloquearla, desactivarla,
reactivarla y cambiarle la contraseña sin salir de `/usuarios/`; repetir con una cuenta sin ese rol

Las pantallas llaman a los servicios que ya existen. Las rutas, rechazos y redirecciones son los de contracts/rutas.md,
"Usuarios".

- [X] T071 [US4] Crear el listado `/usuarios/` y la página de una cuenta `/usuarios/<id>/` en `cuentas/views.py`, `cuentas/urls.py`, `cuentas/templates/cuentas/usuarios.html` y `usuario.html`, con sus permisos, su estado y enlaces a sus auditorías; añadir "Usuarios" y "Auditoría" al menú de `templates/base.html` solo para administradores; probar en `cuentas/tests/test_vista_usuarios.py` el contenido, la paginación, el 404 y el 403 (FR-079, FR-085)
- [X] T072 [US4] Crear el alta y la edición de correo y nombre en `cuentas/forms.py`, `cuentas/views.py`, `cuentas/urls.py` y `cuentas/templates/cuentas/usuario_formulario.html`; tras el alta de un usuario, continuar en su matriz; si se edita la cuenta propia, llevar a `/entrar/`; probar en `cuentas/tests/test_vista_alta_y_edicion.py` los errores por campo, que la cuenta nueva no tiene permisos, el cierre de sesiones y la auditoría (FR-061, FR-079, FR-081)
- [X] T073 [US4] Crear las acciones por POST de estado y de rol en `cuentas/views.py`, `cuentas/urls.py` y `cuentas/templates/cuentas/usuario.html`, mostrando solo las que corresponden al estado de la cuenta; probar en `cuentas/tests/test_vista_estado_y_rol.py` cada una, el rechazo con el último administrador activo, un estado que no corresponde, quitarse el propio rol, que GET responde 405 y el 403 a un usuario normal (FR-064, FR-079, FR-081)
- [X] T074 [US4] Crear el cambio de contraseña en `cuentas/forms.py`, `cuentas/views.py`, `cuentas/urls.py` y `cuentas/templates/cuentas/contrasena.html`, con la contraseña protegida en los informes de error; probar en `cuentas/tests/test_vista_contrasena.py` la contraseña corta, la común, las dos distintas, el cierre de sesiones y la cuenta propia (FR-079, FR-081)
- [ ] T075 [US4] Retirar `CuentaAdmin`, `FiltroRol` y el enlace provisional de `cuentas/admin.py`, lo que ya no se use de `cuentas/forms.py` y `cuentas/templates/cuentas/cambiar_contrasena.html` (research.md R23); eliminar `cuentas/tests/test_admin_cuentas.py` y `test_admin_contrasena.py` tras comprobar que cada regla que probaban está cubierta en las pruebas nuevas; probar en `cuentas/tests/test_sitio_admin.py` que `/admin/cuentas/usuario/` ya no existe y que el admin solo ofrece las tres auditorías (FR-082, FR-085)

**Checkpoint**: la gestión de usuarios funciona completa fuera de `/admin/`. Revisión humana y push.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: comprobar lo que cruza todo el sistema y cerrar la documentación

- [ ] T076 [P] Completar `config/tests/test_acceso_global.py`: clasificar cada ruta registrada como de cualquier cuenta, según permiso o de administrador, y recorrerlas por GET y POST con una cuenta sin permisos, una con todos y un administrador; una ruta sin clasificar debe hacer fallar la prueba (FR-067, FR-068, SC-009)
- [ ] T077 [P] Actualizar `README.md` (roles y permisos, gestión de usuarios, reglas y su porqué, organización del código, trabajo con la IA) y marcar en `specs/001-gestor-contactos/spec.md` y `specs/001-gestor-contactos/contracts/rutas.md` lo que reemplaza la 002 (principio IX)
- [ ] T078 Recorrer en un navegador los 16 pasos de `specs/002-permisos-por-tipo/quickstart.md` sobre una base temporal, incluidas las casillas de la matriz y el tiempo de SC-015, y corregir lo que falle (FR-080, SC-015)

**Checkpoint**: entrega final. Revisión humana y push.

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Foundational → US2 ─┬→ US1 → US3 ─┬→ Polish
                    └→ US4 ───────┘
```

- **US2** solo depende de la base.
- **US1** usa la asignación de US2 para que los usuarios recuperen el acceso; sus pruebas no la necesitan.
- **US3** necesita los tableros de US1 (T065).
- **US4** continúa en la pantalla de US2 (T062) y no depende de US1 ni de US3.

### Within Each User Story

- Modelos antes que servicios, y servicios antes que vistas y plantillas.
- Las tareas que comparten archivo van en orden: T063 a T069 en `contactos/`, y T059 a T062 y T071 a T075 en `cuentas/`.

### Parallel Opportunities

- **Historias**: US4 puede avanzar a la vez que US1 y US3; solo coinciden en `templates/base.html` (T065 y T071).
- **US3**: T070 junto con T069.
- **Polish**: T076 y T077 a la vez.

## Parallel Example: después de T062

```text
US1: T063, selectores en contactos/selectores.py
US4: T071, listado de usuarios en cuentas/views.py
```

En US3, después de T068:

```text
T069: rechazo de otro tipo en contactos/forms.py
T070: trigger en contactos/migrations/0010_tipo_fijo.py
```

## Implementation Strategy

### MVP First

El MVP son las fases 2 a 5 (T057 a T070): US2, US1 y US3. US1 por sí sola ya limita el acceso, pero mientras se pueda
cambiar el tipo, quien edita clientes podría pasarlos a proveedores y los permisos no protegerían del todo.

### Incremental Delivery

1. Base y US2: se asignan permisos, sin efecto todavía. Es el momento de dárselos a los usuarios actuales.
2. US1: los permisos limitan el acceso.
3. US3: el tipo queda fijo.
4. US4: la gestión de cuentas sale de `/admin/`.
5. Polish: comprobación global, README y recorrido en navegador.

## Notes

- Si una tarea contradice la constitución o la especificación, el agente se detiene y lo señala.
- El historial de Git no se reescribe: los errores se corrigen con commits nuevos.
- FR-076, FR-077 y FR-078 ya se cumplen desde T054 a T056 de la 001: T068 solo adapta y conserva sus pruebas.
