# Feature Specification: Permisos por tipo de contacto

**Feature Branch**: `002-permisos-por-tipo`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Sistema de permisos por tipo de contacto. Los contactos son de tipo Cliente o Proveedor. Cada usuario debe acceder solo a los tipos y acciones que le asigne un administrador. Hoy cualquier usuario con sesión ve y modifica todo. Hay 8 permisos independientes: ver, agregar, editar y eliminar, para Cliente y para Proveedor. El tipo se define al crear el contacto, según el tablero, y no se puede cambiar. Los administradores gestionan usuarios, permisos y auditoría en una pantalla propia."

Esta especificación amplía la [001](../001-gestor-contactos/spec.md). Lo que no se menciona aquí sigue igual. La
numeración de requisitos y criterios continúa la de la 001, para que cada código sea único en el proyecto.

## Clarifications

### Session 2026-12-12

- P: ¿Qué pasa si el DNI ya existe en un contacto del otro tipo? → R: se guarda sin advertencia ni confirmación.
  La advertencia de la 001 se retiró.
- P: ¿Se indica quién tiene un DNI repetido en el mismo tipo? → R: no; solo se dice que ya existe.
- P: ¿Qué pasa en la matriz al marcar una acción? → R: se marca también *ver* de ese tipo.
- P: ¿Con qué permisos quedan las cuentas de usuario que ya existen? → R: sin ninguno, como una cuenta nueva.

## Permisos

| Acción | Usuario | Administrador |
|--------|---------|---------------|
| Ver contactos de un tipo | Con el permiso *ver* de ese tipo | Sí |
| Agregar contactos de un tipo | Con *ver* y *agregar* de ese tipo | Sí |
| Editar contactos de un tipo | Con *ver* y *editar* de ese tipo | Sí |
| Eliminar contactos de un tipo | Con *ver* y *eliminar* de ese tipo | Sí |
| Modificar el DNI de un contacto ya creado | No | Sí |
| Cambiar el tipo de un contacto ya creado | No | No |
| Ver contactos eliminados y restaurarlos | No | Sí |
| Ver la auditoría y las fotos anteriores | No | Sí |
| Gestionar usuarios y permisos | No | Sí |

Un **tablero** es la pantalla de los contactos de un solo tipo, con su listado, su búsqueda y sus acciones. Hay dos:
Clientes y Proveedores.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Cada usuario accede solo a lo asignado (Priority: P1)

Como usuario, entro al sistema y encuentro solo los tableros que me asignaron, con las acciones que puedo hacer en
cada uno. Lo demás no existe para mí, aunque conozca su dirección.

**Why this priority**: es el problema por resolver: hoy cualquier usuario con sesión ve y modifica todo.

**Independent Test**: con contactos de ambos tipos y una cuenta que solo tiene permiso de ver clientes, recorrer el
listado, la búsqueda, las fichas y las fotos, y enviar a mano peticiones sobre un proveedor. Repetir con una cuenta
que solo ve proveedores.

**Acceptance Scenarios**:

1. **Dado** que solo tengo permiso de ver clientes, **Cuando** inicio sesión, **Entonces** llego al tablero Clientes
   y no aparece el de Proveedores.
2. **Dado** que solo tengo permiso de ver clientes, **Cuando** busco el nombre, el DNI, el teléfono o el correo de
   un proveedor, **Entonces** no hay resultados, y ni el conteo ni la paginación revelan que existe.
3. **Dado** que solo tengo permiso de ver clientes, **Cuando** abro la dirección de la ficha o de la foto de un
   proveedor, o envío a mano una petición para editarlo o eliminarlo, **Entonces** recibo la misma respuesta 404
   que con un contacto inexistente y nada cambia.
4. **Dado** que puedo ver clientes pero no agregar, editar ni eliminar, **Cuando** abro el tablero y una ficha,
   **Entonces** esas acciones no aparecen.
5. **Dado** que puedo ver clientes pero no tengo permiso para una acción, **Cuando** envío a mano su petición,
   **Entonces** recibo un rechazo 403 y nada cambia.
6. **Dado** que tengo un permiso de acción sobre un tipo, **Cuando** la realizo, **Entonces** se completa y queda en
   la auditoría a mi nombre.
7. **Dado** que no tengo ningún permiso de ver, **Cuando** inicio sesión, **Entonces** entro y veo un mensaje que
   indica que no tengo tableros asignados y que debo contactar al administrador.
8. **Dado** que tengo una página abierta, **Cuando** un administrador me quita el permiso que esa página usa,
   **Entonces** mi siguiente petición ya aplica el cambio sin cerrar mi sesión.
9. **Dado** que soy administrador, **Cuando** entro, **Entonces** veo ambos tableros con todas las acciones.

---

### User Story 2 - Asignar permisos a un usuario (Priority: P1)

Como administrador, decido qué puede hacer cada usuario marcando casillas en una matriz: una fila por tipo de
contacto y una columna por acción.

**Why this priority**: sin ella nadie, salvo los administradores, puede usar el sistema, porque todo usuario nuevo
empieza sin permisos.

**Independent Test**: asignar y quitar permisos a una cuenta, comprobar el resultado con la sesión de esa cuenta y
revisar que cada cambio quedó registrado.

**Acceptance Scenarios**:

1. **Dado** una cuenta nueva con rol de usuario, **Cuando** abro su matriz, **Entonces** no hay ninguna casilla
   marcada.
2. **Dado** la matriz de un usuario, **Cuando** marco *ver* y *agregar* en Cliente y guardo, **Entonces** esa persona
   puede ver y agregar clientes, y nada más.
3. **Dado** la matriz de un usuario sin casillas marcadas, **Cuando** marco *agregar*, *editar* o *eliminar* de un
   tipo, **Entonces** se marca también *ver* de ese tipo, y el otro tipo no cambia.
4. **Dado** que cambié los permisos de un usuario, **Cuando** abro el registro de cambios de permisos, **Entonces**
   veo quién hizo el cambio, a qué usuario, cuándo, desde qué IP, y los permisos antes y después.
5. **Dado** una cuenta de administrador, **Cuando** la abro, **Entonces** se indica que tiene todos los permisos y no
   hay una matriz que editar.
6. **Dado** un tipo con *ver* y otras acciones marcadas, **Cuando** desmarco *ver*, **Entonces** se desmarcan también
   las acciones de ese tipo.
7. **Dado** una petición enviada a mano con una acción sin su *ver*, **Cuando** llega al servidor, **Entonces** no se
   guarda ningún cambio y un mensaje indica en qué tipo falta *ver*.
8. **Dado** un usuario sin rol de administrador, **Cuando** abre la dirección de la matriz o envía a mano una
   petición para darse permisos, **Entonces** se rechaza y nada cambia.
9. **Dado** una cuenta de usuario creada antes de esta función, **Cuando** la función se activa, **Entonces** queda
   sin permisos hasta que un administrador se los asigne.

---

### User Story 3 - Tipo fijo según el tablero (Priority: P2)

Como usuario con permiso de agregar, creo un contacto desde un tablero y el contacto queda con el tipo de ese
tablero para siempre.

**Why this priority**: si el tipo pudiera cambiarse, quien edita clientes podría convertirlos en proveedores, y los
permisos por tipo no protegerían nada. Es P2 porque se apoya en los tableros de la historia 1.

**Independent Test**: crear un contacto desde cada tablero, editarlo y comprobar que no se ofrece el tipo; después,
enviar a mano una edición con otro tipo.

**Acceptance Scenarios**:

1. **Dado** que estoy en el tablero Proveedores con permiso de agregar, **Cuando** creo un contacto, **Entonces**
   queda como proveedor sin que yo elija el tipo.
2. **Dado** que solo puedo agregar clientes, **Cuando** envío a mano una petición para crear un proveedor,
   **Entonces** se rechaza y no se crea nada.
3. **Dado** un contacto existente, **Cuando** lo edito, **Entonces** el formulario muestra su tipo, pero no permite
   cambiarlo.
4. **Dado** un contacto existente, **Cuando** cualquier persona, incluido un administrador, envía a mano una edición
   con otro tipo, **Entonces** se rechaza la edición completa y el contacto no cambia.
5. **Dado** un cliente no eliminado, **Cuando** registro a la misma persona desde el tablero Proveedores,
   **Entonces** se crea un segundo contacto independiente con el mismo DNI, sin advertencia ni confirmación.
6. **Dado** un cliente no eliminado, **Cuando** registro otro cliente con su DNI, **Entonces** se rechaza y veo que
   ya existe un cliente con ese DNI, sin indicar cuál.
7. **Dado** un cliente eliminado cuyo DNI ya tiene otro cliente no eliminado, **Cuando** un administrador intenta
   restaurarlo, **Entonces** no se restaura y un mensaje explica el motivo.

---

### User Story 4 - Gestionar usuarios en una pantalla propia (Priority: P2)

Como administrador, gestiono las cuentas desde una pantalla con el mismo diseño que el resto del sistema.

**Why this priority**: reúne en un solo lugar las cuentas y sus permisos. Es P2 porque las cuentas ya se pueden
administrar hoy, aunque en una pantalla con otro diseño.

**Independent Test**: como administrador, crear una cuenta, asignarle permisos, corregir sus datos, bloquearla,
desbloquearla, desactivarla, reactivarla y cambiarle la contraseña sin salir de esta pantalla. Repetir las
peticiones con una cuenta sin ese rol y comprobar que se rechazan.

**Acceptance Scenarios**:

1. **Dado** que soy administrador, **Cuando** abro la gestión de usuarios, **Entonces** veo las cuentas con su nombre,
   correo, rol, estado y permisos.
2. **Dado** que creo una cuenta con rol de usuario, **Cuando** se guarda, **Entonces** queda sin permisos y llego a
   su matriz para asignarlos.
3. **Dado** una cuenta, **Cuando** la bloqueo, desbloqueo, desactivo o reactivo, cambio su contraseña, su rol, su
   correo o su nombre, **Entonces** se aplican las mismas reglas, cierres de sesión y registros de la 001.
4. **Dado** que soy el último administrador activo, **Cuando** intento quitarme el rol, bloquearme o desactivarme,
   **Entonces** se rechaza y se explica el motivo.
5. **Dado** un usuario con permisos, **Cuando** lo convierto en administrador y después le quito ese rol,
   **Entonces** queda sin permisos hasta que alguien se los asigne.
6. **Dado** un usuario sin rol de administrador, **Cuando** abre la dirección de la gestión de usuarios,
   **Entonces** se rechaza, y su menú no muestra esa opción.

---

### Edge Cases

- **Permiso retirado mientras se llena un formulario**: al guardar se rechaza y no se guarda nada. La respuesta es
  404 si ya no puede ver el tipo y 403 si solo perdió la acción.
- **Dos administradores cambian a la vez los permisos del mismo usuario**: vale el último guardado, y el registro
  muestra ambos cambios con los permisos que había justo antes de cada uno.
- **Guardar la matriz sin cambios**: no genera un registro.
- **La pantalla no puede ajustar las casillas**, por ejemplo, si falla su código: el servidor rechaza una acción sin
  *ver* y conserva lo marcado para corregirlo.
- **Historial o fotos anteriores de un contacto**: un usuario que puede ver el contacto recibe 403; uno que no puede
  verlo recibe 404, para no revelar que existe.
- **Contacto eliminado**: quien lo eliminó deja de verlo, como cualquier otro usuario. Solo un administrador lo ve y
  lo restaura.
- **Contacto creado con el tipo equivocado**: se elimina y se crea otra vez en el tablero correcto.
- **Cuenta bloqueada o inactiva**: conserva sus permisos y los recupera al volver a estar activa.
- **Búsqueda hecha en un tablero**: no se aplica al otro.
- **Sin sesión**: se pide iniciar sesión antes de comprobar cualquier permiso, exista o no el contacto.

## Requirements *(mandatory)*

Todas las reglas se aplican en el servidor, aunque la pantalla también las compruebe.

### Functional Requirements

#### Permisos

- **FR-058**: El sistema DEBE manejar 8 permisos independientes: ver, agregar, editar y eliminar, para Cliente y
  para Proveedor. *Por qué*: cada persona trabaja con un grupo de contactos y con tareas distintas.
- **FR-059**: Los permisos DEBEN asignarse a cada usuario por separado, y solo un administrador DEBE poder
  hacerlo. *Por qué*: la empresa decide el acceso persona por persona, y nadie debe darse permisos a sí mismo.
- **FR-060**: Los administradores DEBEN tener siempre los 8 permisos, sin que se les asignen. *Por qué*: responden
  por todo el sistema, y una matriz vacía por error no debe dejarlos sin acceso.
- **FR-061**: Toda cuenta nueva con rol de usuario DEBE empezar sin ningún permiso. *Por qué*: un olvido debe dejar a
  alguien sin acceso, no con acceso de más.
- **FR-062**: Agregar, editar o eliminar un tipo DEBE requerir también el permiso de ver ese tipo. El sistema NO DEBE
  guardar una asignación que no lo cumpla. *Por qué*: no tiene sentido modificar lo que no se puede ver, y esas
  combinaciones darían resultados confusos.
- **FR-063**: Un cambio de permisos DEBE aplicarse desde la siguiente petición del usuario, sin cerrar su sesión.
  *Por qué*: retirar un acceso debe surtir efecto de inmediato, sin interrumpir el resto de su trabajo.
- **FR-064**: Al convertir a un usuario en administrador, sus permisos asignados DEBEN retirarse; si deja de serlo,
  DEBE quedar sin permisos hasta que se los asignen. *Por qué*: nadie debe recuperar un acceso antiguo sin que
  alguien lo decida.
- **FR-065**: Al activar esta función, las cuentas existentes con rol de usuario DEBEN quedar sin ningún permiso,
  como una cuenta nueva. *Por qué*: todo acceso debe venir de una decisión de un administrador, también el de quienes
  ya usaban el sistema.

#### Reglas de acceso

- **FR-066**: Sin permiso de ver un tipo, sus contactos NO DEBEN aparecer en listados, búsquedas, conteos,
  paginación, fichas, fotos, mensajes ni avisos. *Por qué*: un solo dato filtrado, aunque sea un número, ya revela
  información que no corresponde a esa persona.
- **FR-067**: Sin permiso de ver un tipo, toda petición sobre su tablero o sus contactos DEBE responder 404, igual que
  si no existieran, sea cual sea la acción. *Por qué*: un rechazo distinto confirmaría que el contacto existe.
- **FR-068**: Con permiso de ver un tipo, pero sin permiso para una acción, esa acción NO DEBE aparecer en la
  interfaz; si la petición se envía de todos modos, DEBE rechazarse con 403 sin modificar nada. *Por qué*: la
  pantalla orienta, pero solo el servidor impide la acción.
- **FR-069**: Los contactos DEBEN mostrarse en dos tableros, Clientes y Proveedores, cada uno con su propio listado,
  búsqueda, conteo y paginación. Cada persona DEBE ver solo los tableros que tiene permiso de ver. *Por qué*:
  separar los tipos hace evidente dónde se trabaja y evita mezclar resultados.
- **FR-070**: Tras iniciar sesión, la persona DEBE llegar al primer tablero que puede ver, en el orden Clientes y
  Proveedores. *Por qué*: llega directo a su trabajo.
- **FR-071**: Una persona sin ningún permiso de ver DEBE poder iniciar sesión y ver un mensaje que indique que no
  tiene tableros asignados. *Por qué*: así sabe que su cuenta funciona y a quién pedir acceso.
- **FR-072**: El permiso de eliminar DEBE permitir solo la eliminación lógica, previa confirmación. Ver los
  contactos eliminados, restaurarlos, ver el historial y ver o borrar fotos anteriores DEBE seguir reservado a los
  administradores. *Por qué*: un error se puede deshacer, y la auditoría contiene datos que el usuario no tiene
  por qué ver.

#### Tipo de contacto

- **FR-073**: El tipo de un contacto nuevo DEBE ser el del tablero desde el que se crea, y el sistema DEBE comprobar
  que la persona puede agregar en ese tipo. *Por qué*: elimina un dato que se podía elegir mal y une el permiso con
  el lugar donde se trabaja.
- **FR-074**: El tipo de un contacto existente NO DEBE poder cambiarse por ningún medio, tampoco por un
  administrador. El formulario de edición no lo ofrece, y una petición que incluya un tipo distinto DEBE
  rechazarse completa. *Por qué*: cambiar el tipo movería el contacto a un tablero con otros permisos; rechazar la
  petición completa evita que alguien crea que el cambio se hizo.
- **FR-075**: Quien es cliente y proveedor DEBE registrarse como dos contactos independientes: editar o eliminar uno
  no afecta al otro. *Por qué*: cada uno tiene permisos distintos.

#### DNI

- **FR-076**: El DNI DEBE ser único entre los contactos no eliminados del mismo tipo, al crear, al cambiar el DNI y al
  restaurar. Un cliente y un proveedor sí pueden compartirlo. El mensaje de rechazo NO DEBE indicar qué contacto
  tiene el DNI. *Por qué*: dos fichas de la misma persona en el mismo tablero serían un duplicado.
- **FR-077**: Restaurar un contacto DEBE fallar con un mensaje claro si otro contacto no eliminado de su tipo ya
  tiene ese DNI. *Por qué*: restaurarlo crearía el duplicado que la regla evita.
- **FR-078**: Si el DNI ya pertenece a un contacto del otro tipo, el sistema DEBE guardar sin advertir ni pedir
  confirmación, a cualquier persona y también al restaurar. *Por qué*: un aviso revelaría que
  ese contacto existe a quien quizá no puede verlo (FR-066).

#### Gestión de usuarios

- **FR-079**: Los administradores DEBEN disponer de una pantalla propia del sistema, con el mismo diseño que el
  resto, para crear cuentas, corregir su correo y nombre, cambiar su rol y contraseña, bloquear, desbloquear,
  desactivar, reactivar y asignar permisos. *Por qué*: quien administra no debe aprender otra herramienta para una
  tarea diaria.
- **FR-080**: Los permisos DEBEN asignarse con una matriz de Cliente y Proveedor por ver, agregar, editar y eliminar,
  que se guarda completa o no se guarda. Al marcar una acción, la pantalla DEBE marcar también *ver* de ese tipo; al
  desmarcar *ver*, DEBE desmarcar las acciones de ese tipo. *Por qué*: ahorra un paso y evita un error frecuente;
  además, muestra de un vistazo todo lo que una persona puede hacer y evita asignaciones a medias.
- **FR-081**: Esa pantalla DEBE aplicar todas las reglas de cuentas de la 001 (FR-031 a FR-043 y FR-054), incluida la
  que impide quitar el rol, bloquear o desactivar al último administrador activo. *Por qué*: cambia el lugar donde
  se gestionan las cuentas, no las reglas.
- **FR-082**: Esa pantalla DEBE ser el único lugar del sistema donde se gestionan cuentas y permisos, salvo el
  procedimiento de recuperación por consola (FR-043). *Por qué*: dos caminos para lo mismo obligan a proteger y
  mantener ambos.

#### Auditoría

- **FR-083**: Todo cambio de permisos DEBE registrar quién lo hizo, a qué usuario, cuándo, desde qué IP, y los
  permisos antes y después. *Por qué*: permite saber quién dio acceso a quién y qué pudo ver cada persona en cada
  momento.
- **FR-084**: Ese registro DEBE ser de solo inserción y guardarse en la misma operación que el cambio. Si no puede
  guardarse, el cambio NO DEBE aplicarse. *Por qué*: un registro que se puede alterar o que tiene huecos no sirve
  como prueba.
- **FR-085**: Solo los administradores DEBEN ver la auditoría de contactos y los registros de cambios de
  cuentas y de permisos. *Por qué*: contienen datos personales y revelan cómo está organizado el acceso.

### Requisitos de la 001 que cambian

| Requisito | Cambio |
|-----------|--------|
| Tabla de roles | La reemplaza la tabla de permisos de esta especificación. |
| FR-009 | Cada acción depende del permiso sobre el tipo del contacto. |
| FR-012 | Se mantiene; FR-078 añade el motivo de no avisar. |
| FR-013 | El tipo sigue siendo obligatorio, pero lo determina el tablero (FR-073). |
| FR-024 | Elimina quien tenga el permiso, no solo un administrador (FR-072). |
| FR-027 y FR-029 | La búsqueda y el listado son de un solo tipo (FR-069). |
| FR-040 | Se mantiene; los cambios de permisos tienen su propio registro (FR-083). |
| FR-048 | Al restaurar se aplica FR-077. |
| FR-057 | Se mantiene, salvo el cambio de tipo, que deja de existir (FR-074). |

### Key Entities

- **Permiso**: autorización de un usuario para una acción (ver, agregar, editar o eliminar) sobre un tipo de contacto
  (cliente o proveedor). Un usuario tiene entre 0 y 8; un administrador no los necesita.
- **Cuenta**: la de la 001, que ahora tiene permisos asignados.
- **Registro de cambios de permisos**: describe una asignación: cuenta afectada, quién la hizo, fecha y hora, IP, y los
  permisos antes y después. No se modifica. El registro de cambios de cuentas de la 001 sigue aparte.
- **Contacto**: el de la 001, con un tipo que no cambia después de crearlo.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-009**: Un usuario con permisos solo de Cliente obtiene 0 datos de proveedores por cualquier medio: listado,
  búsqueda, dirección directa, foto, aviso o petición manual. Lo mismo a la inversa.
- **SC-010**: Ninguna petición, ni siquiera construida a mano, cambia el tipo de un contacto existente.
- **SC-011**: Cada una de las 8 combinaciones de tipo y acción tiene al menos una prueba con el permiso concedido y
  otra con el permiso denegado: 16 como mínimo.
- **SC-012**: Hay pruebas de DNI repetido en el mismo tipo (rechazado), DNI repetido en distinto tipo (permitido) y
  restauración con conflicto de DNI (rechazada).
- **SC-013**: El 100 % de los permisos retirados deja de funcionar en la siguiente petición del usuario, sin que
  vuelva a iniciar sesión.
- **SC-014**: El 100 % de los cambios de permisos aparece en el registro con los permisos antes y después.
- **SC-015**: Un administrador crea una cuenta y le asigna permisos en menos de 2 minutos, sin salir de la gestión de
  usuarios.

## Assumptions

**Alcance**

- Fuera de alcance: grupos o plantillas de permisos, permisos sobre contactos o campos concretos, permisos con
  vencimiento y nuevos tipos de contacto.
- No hay administradores parciales: quien gestiona usuarios tiene todos los permisos.

**Permisos**

- El permiso de editar no incluye cambiar el DNI, que sigue reservado a los administradores (FR-051).
- Cambiar los permisos no cierra las sesiones del usuario, a diferencia de cambiar su contraseña o sus datos.
- El usuario no recibe un aviso cuando cambian sus permisos.
- Al activar la función, los usuarios actuales no ven contactos hasta que un administrador les asigne permisos.
  Conviene asignarlos el mismo día.

**Contactos existentes**

- Los contactos conservan el tipo que ya tienen. El historial sigue mostrando los cambios de tipo hechos antes de
  esta función.

**Gestión de usuarios**

- Las cuentas no se borran; se desactivan, como hoy.
- El administrador sigue entregando la contraseña a cada persona por un medio externo al sistema.
