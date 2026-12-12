# Tasks: Gestor de contactos

**Input**: Design documents from `specs/001-gestor-contactos/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: obligatorias (principio VI). Cada tarea incluye sus pruebas y solo termina cuando pasan; por eso no hay
tareas de prueba separadas, salvo las que cruzan varias partes.

**Organization**: las tareas se agrupan por historia de usuario.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: puede hacerse en paralelo (archivos distintos y sin depender de tareas pendientes)
- **[Story]**: historia a la que pertenece (US1 a US5)
- Las reglas de cada campo no se repiten aquí: se citan como `Entidad.campo` de [data-model.md](data-model.md)

## Forma de trabajo por tarea

1. Implementar la tarea y sus pruebas, y ejecutar toda la suite.
2. Hacer uno o más commits atómicos en español, con formato Conventional Commits.
3. Resumir qué cambió y por qué.
4. Anotar en el README las propuestas del agente que se corrijan o descarten.
5. En cada **Checkpoint**, una persona revisa los cambios; solo entonces se suben a
   `https://github.com/SGamarra14/CRUD-Contactos.git`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: proyecto que arranca, con configuración segura desde el primer commit

- [X] T001 Crear `.gitignore` (`.env`, `.venv/`, `media/`, `__pycache__/`, `staticfiles/`), configurar el remoto `origin` y versionar `.claude/`, `.specify/`, `specs/` y `.env.example` en commits separados por tema; comprobar antes que ningún archivo contiene secretos
- [X] T002 Crear `requirements.txt` con las seis dependencias de research.md R1 en versiones fijadas e instalarlas en `.venv`
- [X] T003 [P] Crear `docker-compose.yml` solo con PostgreSQL 16: variables `POSTGRES_*`, puerto publicado únicamente en `127.0.0.1`, volumen y comprobación de salud
- [X] T004 Crear `manage.py`, `config/settings.py`, `config/urls.py`, `config/wsgi.py` y las apps vacías `cuentas/` y `contactos/`; leer la configuración del entorno, usar español y `America/Lima`, y no arrancar con `DEBUG=False` y la `SECRET_KEY` de ejemplo; no ejecutar `migrate` hasta T008; pruebas en `config/tests/test_settings.py` (FR-049)
- [X] T005 [P] Crear el formateador de logs sin mensajes de excepción en `config/registro.py` y activarlo en `config/settings.py` (research.md R13); pruebas en `config/tests/test_registro.py` (FR-030)
- [X] T006 [P] Añadir Bootstrap 5 con su licencia en `static/vendor/bootstrap/` y crear `templates/base.html`, `templates/403.html`, `templates/404.html` y `templates/500.html` en español (FR-049)
- [X] T007 [P] Crear `README.md` con las secciones que exige el principio IX y registrar ya en "Cómo trabajé con la IA" las correcciones hechas durante la especificación y el plan

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: cuentas y protección general, necesarias para todas las historias

**⚠️ CRITICAL**: ninguna historia puede empezar antes de terminar esta fase

- [X] T008 Crear `Usuario` con su manager en `cuentas/models.py`, declarar `AUTH_USER_MODEL` y generar la primera migración en `cuentas/migrations/`; aplicar las reglas de data-model.md `Usuario.email`, `Usuario.password`, `Usuario.is_staff`, `Usuario.estado`, `Usuario.is_active`, `Usuario.intentos_fallidos`, `Usuario.bloqueado_at`, `Usuario.password_cambiado_at` y `Usuario.password_cambiado_por`; probar cada restricción contra la base de datos en `cuentas/tests/test_modelos.py` (FR-032, FR-033)
- [X] T009 Crear `AuditoriaCuenta` en `cuentas/models.py` y su migración con el trigger que rechaza `UPDATE` y `DELETE` (research.md R11); aplicar las reglas de data-model.md `AuditoriaCuenta.cuenta`, `AuditoriaCuenta.actor`, `AuditoriaCuenta.origen`, `AuditoriaCuenta.accion`, `AuditoriaCuenta.ip` y `AuditoriaCuenta.created_at`; pruebas en `cuentas/tests/test_auditoria.py` (FR-040, FR-046)
- [X] T010 Configurar Argon2 y los validadores de contraseña en `config/settings.py`, e implementar `crear_cuenta` con su registro de auditoría en `cuentas/services.py`; pruebas en `cuentas/tests/test_crear_cuenta.py` (FR-037, FR-038, FR-039)
- [X] T011 Crear el comando `crear_usuario_prueba` en `cuentas/management/commands/crear_usuario_prueba.py` según contracts/comandos.md; pruebas en `cuentas/tests/test_comandos.py` (SC-005)
- [X] T012 Configurar en `config/settings.py` `LoginRequiredMiddleware`, sesiones (research.md R9), cookies seguras fuera de desarrollo y cabeceras de seguridad, y crear en `config/ip.py` la función que obtiene la IP (research.md R14); pruebas en `config/tests/test_seguridad.py` (FR-002, FR-003)

**Checkpoint**: `migrate` y `crear_usuario_prueba` funcionan contra PostgreSQL. Revisión humana y push.

---

## Phase 3: User Story 1 - Inicio de sesión persistente (Priority: P1) 🎯 MVP

**Goal**: solo entran cuentas activas, la sesión persiste y los intentos fallidos bloquean la cuenta

**Independent Test**: con el usuario de prueba, entrar, reabrir el navegador, cerrar sesión y abrir páginas internas
sin sesión

- [X] T013 [US1] Implementar `cerrar_sesiones` en `cuentas/services.py` (research.md R9); probar en `cuentas/tests/test_cerrar_sesiones.py` que solo afecta a esa cuenta y que una sesión borrada no revive al reactivarla (FR-041)
- [X] T014 [US1] Implementar `autenticar` en `cuentas/services.py`, con el contador, el bloqueo automático, el cierre de sesiones y la auditoría en una transacción (research.md R8); probar en `cuentas/tests/test_autenticar.py` el quinto intento, el reinicio del contador, la cuenta inactiva, la bloqueada, el correo inexistente, el último administrador y dos intentos simultáneos (FR-001, FR-004, FR-005, FR-006, FR-007)
- [X] T015 [US1] Crear el formulario y las vistas de entrar y salir en `cuentas/forms.py`, `cuentas/views.py`, `cuentas/urls.py` y `cuentas/templates/cuentas/entrar.html`, más un listado provisional vacío en `contactos/views.py` como destino; probar en `cuentas/tests/test_vistas.py` los mensajes de contracts/rutas.md, que `next` no lleve a otro sitio y que salir solo acepte POST (FR-001, FR-004, FR-005)
- [X] T016 [US1] Probar en `cuentas/tests/test_sesion.py` la duración y renovación de la sesión, el acceso sin sesión, y que bloquear, desactivar o cambiar la contraseña lleve al inicio de sesión en la siguiente petición (FR-002, FR-003, FR-041, SC-008)

**Checkpoint**: la historia 1 funciona completa. Revisión humana y push.

---

## Phase 4: User Story 2 - Gestión de contactos (Priority: P1)

**Goal**: crear, ver, editar y eliminar contactos completos, con advertencia de repetidos y auditoría de cada cambio

**Independent Test**: como usuario, crear un contacto con foto, varios teléfonos y correos, editarlo y registrar otro
con el mismo documento tras la advertencia; solo un administrador puede cambiar el documento o eliminar

### Validadores

- [X] T017 [US2] Implementar en `contactos/validadores.py` la validación de nombres y de documentos: formatos, dígito verificador del RUC, documento permitido por tipo de contacto, razón social y equivalencia entre DNI y RUC que empieza con 10 (research.md R2, R3); pruebas en `contactos/tests/test_validar_documentos.py` (FR-010, FR-011, FR-013, FR-050, FR-052, FR-053)
- [X] T018 [US2] Implementar en `contactos/validadores.py` la normalización de teléfonos y correos, con el rechazo de anexos y de números sin país (research.md R5); pruebas en `contactos/tests/test_validar_medios.py` (FR-014, FR-015, FR-016, FR-018)
- [X] T019 [US2] Implementar en `contactos/validadores.py` la validación de fotos por contenido (research.md R12); probar en `contactos/tests/test_validar_foto.py` la extensión falsa, la imagen dañada, 2 MB exactos y un byte más (FR-021)

### Modelos

- [X] T020 [US2] Crear `Contacto`, `Telefono` y `Correo` en `contactos/models.py`, los managers `objects` y `todos`, y la migración con `UnaccentExtension`; probar cada restricción en `contactos/tests/test_modelos.py` (FR-009, FR-017, FR-022). Reglas en data-model.md:
  - `Contacto.nombres`, `Contacto.apellidos`, `Contacto.tipo`, `Contacto.tipo_documento`, `Contacto.numero_documento` y `Contacto.razon_social`
  - `Contacto.foto`, `Contacto.foto_mime` y `Contacto.foto_bytes`
  - `Contacto.created_by`, `Contacto.updated_by`, `Contacto.created_at`, `Contacto.updated_at` y `Contacto.deleted_at`
  - `Telefono.contacto`, `Telefono.numero`, `Telefono.pais` y `Telefono.tipo`
  - `Correo.contacto` y `Correo.email`
- [X] T021 [US2] Crear `AuditoriaContacto` en `contactos/models.py` y su migración con el trigger de solo inserción; aplicar las reglas de data-model.md `AuditoriaContacto.contacto`, `AuditoriaContacto.usuario`, `AuditoriaContacto.accion`, `AuditoriaContacto.datos_antes`, `AuditoriaContacto.datos_despues`, `AuditoriaContacto.ip` y `AuditoriaContacto.created_at`; probar en `contactos/tests/test_auditoria.py` que `UPDATE` y `DELETE` fallan (FR-044, FR-046)

### Crear y ver

- [X] T022 [US2] Implementar `crear_contacto` y `estado_completo` en `contactos/services.py`, con todo en una transacción y borrado del archivo de la foto si falla; probar en `contactos/tests/test_crear.py` los mínimos de teléfono y correo, el todo o nada y que un fallo de auditoría deshace el cambio (FR-019, FR-020, FR-023, FR-044, FR-045)
- [X] T023 [US2] Crear `ContactoForm` y los formsets de teléfonos y correos en `contactos/forms.py`; probar en `contactos/tests/test_formularios.py` los errores junto a cada campo, los repetidos, los mínimos y los textos conservados (FR-016, FR-018, FR-019, FR-026)
- [X] T024 [US2] Crear las vistas de listado paginado, creación y ficha en `contactos/views.py` y `contactos/urls.py`, con sus plantillas en `contactos/templates/contactos/`, incluidos el aviso para volver a elegir la foto y los botones para añadir o quitar teléfonos y correos en `static/js/formsets.js`; pruebas en `contactos/tests/test_vistas_crear.py` (FR-009, FR-026, FR-029)
- [X] T025 [US2] Crear la vista que sirve la foto en `contactos/views.py`, con las cabeceras de research.md R12; probar en `contactos/tests/test_foto.py` el acceso con sesión, sin ella y el de un contacto eliminado (FR-003, FR-022)

### Documento repetido

- [X] T026 [US2] Implementar `buscar_repetidos` y exigir la confirmación en `contactos/services.py` y `contactos/forms.py`; probar en `contactos/tests/test_repetidos.py` con y sin confirmación, por petición directa, con una confirmación de otro documento y con DNI frente a RUC en ambos sentidos (FR-012, FR-053, SC-001)
- [X] T027 [US2] Crear la vista `comprobar-documento` en `contactos/views.py`, su fragmento en `contactos/templates/contactos/_repetidos.html` y `static/js/documento.js` (research.md R4); pruebas en `contactos/tests/test_comprobar_documento.py` (FR-012, FR-030)

### Editar y eliminar

- [X] T028 [US2] Implementar `editar_contacto` en `contactos/services.py` con su vista y plantilla; probar en `contactos/tests/test_editar.py` el 403 si un usuario normal envía otro documento, la confirmación al administrador, el cambio de tipo con RUC, el intercambio de números, la foto conservada o reemplazada y el contacto eliminado mientras se edita (FR-019, FR-020, FR-023, FR-050, FR-051, FR-052)
- [X] T029 [US2] Implementar `eliminar_contacto` en `contactos/services.py` con su vista de confirmación y plantilla; probar en `contactos/tests/test_eliminar.py` que solo un administrador puede, que la fila se conserva, que sale del listado y que deja de generar advertencias (FR-008, FR-024, FR-025)

**Checkpoint**: las historias 1 y 2 funcionan. Revisión humana y push.

---

## Phase 5: User Story 3 - Búsqueda (Priority: P1)

**Goal**: encontrar contactos por cualquier fragmento, sin exponer el texto buscado

**Independent Test**: con contactos de prueba, buscar fragmentos de cada campo y recorrer las páginas

- [X] T030 [US3] Implementar `buscar_contactos` en `contactos/services.py` (research.md R6); probar en `contactos/tests/test_buscar.py` cada campo, el nombre completo, mayúsculas, tildes, ñ, teléfonos con separadores, comodines como `%`, la ausencia de repetidos y los eliminados (FR-027, FR-028)
- [X] T031 [US3] Crear la vista POST de búsqueda en `contactos/views.py`, guardar el texto en la sesión y añadir buscador, botón "Limpiar" y mensaje sin resultados en `contactos/templates/contactos/listado.html`; probar en `contactos/tests/test_vista_buscar.py` la paginación con búsqueda y que el texto no aparece en la URL (FR-029, FR-030)
- [X] T032 [US3] Probar en `contactos/tests/test_rendimiento.py` que la búsqueda por cada campo tarda menos de 1 segundo con 5 000 contactos; si no, evaluar `pg_trgm` y documentarlo en `specs/001-gestor-contactos/research.md` (SC-006)

**Checkpoint**: todas las historias P1 funcionan. Revisión humana y push.

---

## Phase 6: User Story 4 - Administración de cuentas (Priority: P2)

**Goal**: los administradores gestionan cuentas sin poder quedarse sin administración

**Independent Test**: crear una cuenta, entrar con ella, bloquearla, desbloquearla, desactivarla y reactivarla;
comprobar que un usuario normal no puede hacerlo

- [X] T033 [US4] Implementar `bloquear`, `desbloquear`, `desactivar`, `reactivar` y `cambiar_rol` en `cuentas/services.py`, según las transiciones de data-model.md; probar en `cuentas/tests/test_estados.py` cada transición, las prohibidas, el último administrador y dos desactivaciones cruzadas simultáneas (FR-008, FR-034, FR-035, FR-040, FR-041, FR-042)
- [X] T034 [US4] Implementar `cambiar_contrasena` en `cuentas/services.py`; probar en `cuentas/tests/test_contrasena.py` quién y cuándo, el cierre de sesiones y que la auditoría no contiene la contraseña (FR-036, FR-037, FR-041)
- [X] T035 [US4] Crear `SitioAdmin` en `cuentas/sitio_admin.py` y activarlo en `config/apps.py` y `config/settings.py`: sin inicio de sesión propio, sin "cambiar mi contraseña" y con 403 para quien no es administrador (research.md R8, R10); pruebas en `cuentas/tests/test_sitio_admin.py` (FR-008, FR-036)
- [X] T036 [US4] Crear el admin de cuentas en `cuentas/admin.py` y `cuentas/forms.py`: listado con filtros y sin buscador, alta, cambio de rol, cuatro acciones y ningún borrado, siempre mediante los servicios; pruebas en `cuentas/tests/test_admin_cuentas.py` (FR-031, FR-032, FR-034, FR-035, SC-003)
- [X] T037 [US4] Conectar el cambio de contraseña del admin con `cambiar_contrasena` en `cuentas/admin.py`; probar en `cuentas/tests/test_admin_contrasena.py` que cambiar la propia cierra la sesión actual (FR-036, FR-041)
- [X] T038 [US4] Mostrar `AuditoriaCuenta` en solo lectura en `cuentas/admin.py`; pruebas en `cuentas/tests/test_admin_auditoria.py` (FR-040, FR-046)
- [X] T039 [P] [US4] Crear el comando `desbloquear_admin` en `cuentas/management/commands/desbloquear_admin.py` según contracts/comandos.md; pruebas en `cuentas/tests/test_desbloquear_admin.py` (FR-043)
- [X] T048 [US4] Implementar `editar_cuenta` en `cuentas/services.py` y permitir corregir el correo y el nombre en `cuentas/admin.py`, con los valores anteriores y nuevos en `AuditoriaCuenta` (data-model.md); pruebas en `cuentas/tests/test_editar_cuenta.py` y `cuentas/tests/test_admin_cuentas.py` (FR-040, FR-054). Añadida el 2026-12-12 tras la revisión humana de la fase

**Checkpoint**: la administración de cuentas funciona. Revisión humana y push.

---

## Phase 7: User Story 5 - Auditoría y restauración (Priority: P3)

**Goal**: consultar el historial de cada contacto y recuperar los eliminados

**Independent Test**: crear, editar y eliminar un contacto; ver su historial y restaurarlo como administrador, y
comprobar que un usuario normal no puede

- [X] T040 [US5] Crear la vista de historial en `contactos/views.py` y `contactos/templates/contactos/historial.html`, con el estado antes y después y la hora de Lima; pruebas en `contactos/tests/test_historial.py` (FR-044, FR-047, FR-049)
- [X] T041 [US5] Implementar `restaurar_contacto` en `contactos/services.py`, y las vistas y plantillas de eliminados y restauración; probar en `contactos/tests/test_restaurar.py` los datos completos, el documento repetido con y sin confirmación, y los permisos (FR-047, FR-048, SC-007)
- [X] T042 [P] [US5] Mostrar `AuditoriaContacto` en solo lectura en `contactos/admin.py`; pruebas en `contactos/tests/test_admin_auditoria.py` (FR-046, FR-047)
- [X] T049 [US5] Mostrar en el historial la foto anterior y la nueva de cada cambio, con una vista protegida en `contactos/views.py`; pruebas en `contactos/tests/test_fotos_historial.py` (FR-055). Añadida el 2026-12-12 tras la revisión humana de la fase
- [X] T050 [US5] Implementar `borrar_foto_anterior` en `contactos/services.py`, con su registro en `AuditoriaContacto` (data-model.md), vista y confirmación; pruebas en `contactos/tests/test_borrar_foto.py` (FR-056). Añadida el 2026-12-12 tras la revisión humana de la fase

**Checkpoint**: las cinco historias funcionan. Revisión humana y push.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: comprobar lo que cruza todo el sistema y cerrar la documentación

- [X] T043 Probar en `config/tests/test_acceso_global.py` que toda ruta registrada, salvo `/entrar/`, exige sesión, y que las de administrador responden 403 a un usuario normal; la prueba recorre las rutas del proyecto para detectar las que se agreguen después (FR-003, FR-008, SC-002, SC-003)
- [X] T044 [P] Probar en `config/tests/test_privacidad.py` que un error real de PostgreSQL no escribe documentos, teléfonos ni correos en el log (FR-030)
- [X] T045 [P] Probar en `contactos/tests/test_auditoria_completa.py` que crear, editar, eliminar y restaurar dejan exactamente un registro cada uno, con el estado anterior y posterior (FR-044, FR-045, SC-004)
- [X] T046 Completar `README.md`: puesta en marcha, reglas de negocio y su porqué, decisiones principales, trabajo con la IA y mejoras pendientes (principio IX)
- [X] T047 Ejecutar desde una copia limpia del repositorio los pasos de `README.md` y las 14 validaciones de `specs/001-gestor-contactos/quickstart.md`, y corregir lo que falle (SC-005)

**Checkpoint**: entrega final. Revisión humana y push.

---

## Phase 9: Cambios pedidos tras la entrega (2026-12-12)

**Goal**: aceptar solo el DNI, sin repetirlo entre contactos del mismo tipo. T054 reemplaza lo que T051 y T053
añadieron sobre otros documentos

- [X] T051 [US2] Aceptar el pasaporte en `contactos/validadores.py`, `contactos/models.py` (data-model.md, `Contacto.tipo_documento` y `Contacto.numero_documento`) y la búsqueda; pruebas en `contactos/tests/test_validar_documentos.py`, `test_modelos.py`, `test_buscar.py` y `test_vistas_crear.py` (FR-011, FR-050)
- [X] T052 [US2] Rechazar un documento que ya tiene otro contacto del mismo tipo, en `contactos/services.py` y con dos restricciones únicas en `contactos/models.py` (data-model.md, `Contacto`), también al editar, restaurar y llenar el formulario; pruebas en `contactos/tests/test_repetidos.py`, `test_modelos.py`, `test_editar.py`, `test_restaurar.py` y `test_comprobar_documento.py` (FR-012, FR-057, SC-001)
- [X] T053 [US2] Limitar a proveedores la advertencia entre un DNI y el RUC que lo contiene, en `contactos/services.py`; pruebas en `contactos/tests/test_repetidos.py`, `test_editar.py` y `test_comprobar_documento.py` (FR-053)
- [X] T054 [US2] Aceptar solo el DNI, único por tipo de contacto: reemplazar `tipo_documento`, `numero_documento` y `razon_social` por `dni` (data-model.md, `Contacto.dni`) en modelos, servicios, formularios, pantallas y búsqueda, con una migración que conserva los datos y un historial que lee los registros anteriores; pruebas en `contactos/tests/` (FR-011, FR-012, FR-057)
- [X] T055 [US2] Eliminar el tipo "cliente y proveedor" en `contactos/validadores.py`, `contactos/models.py` (data-model.md, `Contacto.tipo`) y `contactos/services.py`, con una sola restricción única y una migración que se detiene si algún contacto lo usa; pruebas en `contactos/tests/` (FR-013, FR-057)
- [X] T056 [US2] Retirar la advertencia que indica quién tiene un DNI repetido, con su consulta, su confirmación y `static/js/dni.js`, en `contactos/services.py`, `contactos/forms.py`, `contactos/views.py` y las plantillas; el rechazo en el mismo tipo no nombra a nadie; pruebas en `contactos/tests/test_repetidos.py`, `test_editar.py` y `test_restaurar.py` (FR-012, FR-057)

**Checkpoint**: los cambios funcionan y la documentación los refleja. Revisión humana y push.

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup → Foundational → US1 → US2 ─┬→ US3 ─┐
                         │        └→ US5 ─┼→ Polish
                         └→ US4 ──────────┘
```

- **US1** solo depende de la base.
- **US2** necesita el inicio de sesión de US1.
- **US3** y **US5** necesitan los contactos y la auditoría de US2, pero no dependen entre sí.
- **US4** necesita US1 y no depende de los contactos.

### Within Each User Story

- Validadores y modelos antes que servicios; servicios antes que formularios y vistas.
- Las tareas que comparten archivo (`services.py`, `views.py`, `validadores.py`, `admin.py`) van en orden.

### Parallel Opportunities

- **Setup**: T003 desde el inicio; T005, T006 y T007 después de T004.
- **Historias**: US4 puede avanzar a la vez que US2, y US3 a la vez que US5.
- **US4**: T039 después de T033, junto con el admin.
- **US5**: T042 junto con T040 o T041.
- **Polish**: T044 y T045 a la vez.

## Parallel Example: después de T004

```text
T005: formateador de logs en config/registro.py
T006: Bootstrap y plantillas base en static/ y templates/
T007: README.md inicial
```

## Implementation Strategy

### MVP First

El primer incremento demostrable es **US1**: Setup, Foundational e inicio de sesión (T001 a T016). El primero
**útil para la empresa** incluye las tres historias P1 (T001 a T032), porque sin contactos ni búsqueda no reemplaza
las hojas de cálculo.

### Incremental Delivery

1. Setup y Foundational: base lista.
2. US1: acceso controlado.
3. US2 y US3: reemplazan las hojas de cálculo.
4. US4: administración de cuentas sin ayuda técnica.
5. US5: historial visible y restauración.
6. Polish: comprobaciones globales y README.

## Notes

- Si una tarea contradice la constitución o la especificación, el agente se detiene y lo señala.
- El historial de Git no se reescribe: los errores se corrigen con commits nuevos.
