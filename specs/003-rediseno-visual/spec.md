# Feature Specification: Rediseño visual corporativo

**Feature Branch**: `003-rediseno-visual`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Rediseño visual corporativo y profesional de todas las interfaces del sistema, idéntico para usuarios y administradores. Sin cambios en reglas de negocio, permisos ni comportamiento. Sidebar fijo, tarjetas blancas, etiquetas de color, iconos, toasts y modales; pantallas propias de auditoría con filtros; panel técnico solo para superusuarios. Todas las pruebas existentes siguen pasando sin modificarse."

Esta especificación cambia cómo se ve y se recorre el sistema de la [001](../001-gestor-contactos/spec.md) y la
[002](../002-permisos-por-tipo/spec.md). Sus reglas siguen vigentes, salvo las que indica
[Requisitos que cambian](#requisitos-que-cambian). La numeración de requisitos y criterios continúa la de ambas.

> **Entrega parcial al 2026-12-12.** Están implementadas las historias 1 y 2. Las de usuarios, auditoría y panel técnico
> (3 a 5) quedaron pendientes por falta de tiempo: ver [tasks.md](tasks.md).

## Clarifications

### Session 2026-12-12

- P: ¿Quién entra al panel técnico? → R: los administradores, como hoy; solo cambia su apariencia.
- P: ¿Se pueden ajustar las pruebas existentes? → R: solo las comprobaciones de textos o HTML exactos; las de reglas,
  permisos y comportamiento no se tocan, y cada ajuste queda en una lista.
- P: ¿Dónde se consultan los cambios de cuentas? → R: en una tercera pestaña de Auditoría, "Cuentas".
- P: ¿Se marca un teléfono o un correo como principal? → R: no; se mantiene la decisión de la 001.
- P: ¿Cómo se escribe el país de un teléfono? → R: con una lista de prefijos, con Perú elegido al inicio. El sistema
  comprueba que el número corresponda al prefijo y a la clase (móvil o fijo).

## Requisitos que cambian

El rediseño no cambia reglas, salvo las de los teléfonos, a pedido expreso:

| Requisito | Antes | Ahora |
|-----------|-------|-------|
| FR-014 | Sin "+", el número se toma como peruano | El prefijo se elige de una lista, con Perú al inicio (FR-120) |
| FR-017 | La persona indica si es móvil o fijo y el sistema no lo comprueba | El sistema comprueba que coincida (FR-121) |

## Etiquetas de color

Cada etiqueta lleva siempre su texto: el color ayuda, pero nunca es la única señal.

| Grupo | Etiquetas |
|-------|-----------|
| Tipo de contacto | Cliente: azul. Proveedor: violeta |
| Estado de cuenta | Activo: verde. Bloqueado: rojo. Inactivo: gris |
| Rol | Administrador: azul marino. Un usuario normal no lleva etiqueta |
| Acción de auditoría | Crear: verde. Editar: azul. Eliminar: rojo. Restaurar: turquesa. Permisos: violeta. Las demás: gris |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Entrar y orientarse (Priority: P1)

Como persona con cuenta, entro a un sistema de aspecto profesional, reconozco dónde estoy y llego a cualquier sección
que tengo permitida desde el mismo menú, en la computadora o en el celular.

**Why this priority**: la estructura común es la base de las demás pantallas, y por sí sola ya unifica el sistema.

**Independent Test**: entrar con una cuenta sin permisos, una que solo ve clientes y un administrador; recorrer el menú
con ratón, con teclado y en una pantalla de celular; provocar un error 403 y un 404.

**Acceptance Scenarios**:

1. **Dado** que no tengo sesión, **Cuando** abro el sistema, **Entonces** veo una tarjeta centrada con el nombre del
   sistema, el correo, la contraseña y un botón.
2. **Dado** que escribo una contraseña incorrecta, **Cuando** envío el formulario, **Entonces** el mensaje genérico
   aparece dentro de la tarjeta y mi correo sigue escrito.
3. **Dado** que solo puedo ver clientes, **Cuando** entro, **Entonces** el menú muestra Clientes resaltado, y no aparecen
   Proveedores, Usuarios ni Auditoría.
4. **Dado** que soy administrador, **Cuando** entro, **Entonces** veo las mismas pantallas y componentes, con las cuatro
   secciones en el menú.
5. **Dado** que no tengo ningún tablero asignado, **Cuando** entro, **Entonces** un mensaje con un icono lo explica y me
   indica contactar al administrador.
6. **Dado** que uso un celular, **Cuando** abro cualquier pantalla, **Entonces** el menú está plegado, se despliega con un
   botón y no hace falta desplazarse hacia los lados para leer el contenido principal.
7. **Dado** que abro algo que no existe o que no tengo permitido, **Cuando** el sistema lo rechaza, **Entonces** veo una
   página con el mismo diseño, un mensaje claro y un botón para volver.

---

### User Story 2 - Trabajar con contactos sin salir del tablero (Priority: P1)

Como persona con permisos sobre un tipo, busco, veo, creo, edito y elimino contactos desde su tablero, en ventanas que
se abren encima del listado.

**Why this priority**: es la tarea diaria de todas las personas que usan el sistema.

**Independent Test**: con una cuenta que tiene los cuatro permisos de Cliente, crear un contacto con errores a propósito,
corregirlo, verlo, editarlo y eliminarlo. Repetir con una cuenta que solo puede ver.

**Acceptance Scenarios**:

1. **Dado** que puedo ver ambos tipos, **Cuando** abro los contactos, **Entonces** hay una pestaña para cada uno; si
   solo puedo ver uno, solo aparece esa.
2. **Dado** un contacto con tres teléfonos y un correo, **Cuando** lo veo en la tabla, **Entonces** aparecen su avatar, su
   nombre en negrita con el DNI debajo, el primer teléfono con "+2" y el correo.
3. **Dado** que solo tengo permiso de ver, **Cuando** abro el tablero o un contacto, **Entonces** no aparece ninguna
   acción de agregar, editar o eliminar.
4. **Dado** un contacto, **Cuando** lo abro, **Entonces** una ventana muestra su foto, sus datos, todos sus teléfonos y
   correos como enlaces para llamar o escribir, la etiqueta de tipo y las fechas de creación y modificación.
5. **Dado** que guardo un contacto con un DNI inválido y un teléfono que no existe, **Cuando** el servidor lo rechaza,
   **Entonces** la ventana sigue abierta, cada error está junto a su campo y conservo todo lo escrito, las filas
   añadidas y la foto elegida.
6. **Dado** que corrijo los errores, **Cuando** guardo, **Entonces** la ventana se cierra, el tablero muestra el cambio y
   aparece un aviso breve.
7. **Dado** que agrego un teléfono, **Cuando** aparece la fila, **Entonces** la lista de prefijos tiene elegido
   Perú (+51) y puedo cambiarlo por el de otro país.
8. **Dado** el prefijo de Perú y el número `987 654 321`, **Cuando** lo marco como fijo y guardo, **Entonces** se rechaza
   y el error, junto al teléfono, dice que ese número es móvil.
9. **Dado** el prefijo de España y un número que solo existe en Perú, **Cuando** guardo, **Entonces** se rechaza y el error
   dice que no es un número válido para ese prefijo.
10. **Dado** que voy a eliminar un contacto, **Cuando** pulso la acción, **Entonces** una ventana muestra su nombre y pide
   confirmar; si cancelo, nada cambia.
11. **Dado** un tablero sin contactos o una búsqueda sin resultados, **Cuando** lo abro, **Entonces** un mensaje con un
   icono explica cuál de los dos casos es.

---

### User Story 3 - Gestionar usuarios (Priority: P2)

Como administrador, encuentro una cuenta y cambio sus datos, permisos, contraseña o estado desde una sola tabla.

**Why this priority**: es una tarea frecuente, pero de pocas personas.

**Independent Test**: como administrador, crear una cuenta, darle permisos, filtrarla por estado, cambiarle la contraseña,
bloquearla y desbloquearla sin salir de Usuarios.

**Acceptance Scenarios**:

1. **Dado** que abro Usuarios, **Cuando** miro la tabla, **Entonces** cada cuenta muestra avatar, nombre, correo, rol,
   estado, último acceso y un menú con las acciones que corresponden a su estado.
2. **Dado** que busco parte de un nombre o un correo y filtro por Bloqueado, **Cuando** aplico ambos, **Entonces** solo
   aparecen las cuentas que cumplen los dos, y el texto buscado no figura en la dirección.
3. **Dado** que abro los permisos de una cuenta, **Cuando** activo *agregar* en Cliente, **Entonces** se activa también
   *ver*; al desactivar *ver*, se desactivan las demás de ese tipo.
4. **Dado** que voy a bloquear una cuenta, **Cuando** pulso la acción, **Entonces** una ventana explica que se cerrarán
   sus sesiones abiertas y pide confirmar.
5. **Dado** que intento desactivar al último administrador activo, **Cuando** confirmo, **Entonces** se rechaza y veo el
   motivo.
6. **Dado** que cambio una contraseña, **Cuando** se abre la ventana, **Entonces** veo los requisitos antes de
   escribirla.

---

### User Story 4 - Consultar la auditoría (Priority: P2)

Como administrador, averiguo quién cambió qué y cuándo, filtrando los registros y comparando el antes y el después.

**Why this priority**: se usa pocas veces, pero cuando hace falta debe responder rápido.

**Independent Test**: con cambios hechos por dos personas en días distintos, encontrar una edición concreta con los filtros
y abrir su detalle.

**Acceptance Scenarios**:

1. **Dado** que abro Auditoría, **Cuando** miro la tabla, **Entonces** cada registro muestra fecha y hora de Lima, quién
   lo hizo, la acción como etiqueta, lo afectado y la IP.
2. **Dado** que elijo un rango de fechas, una persona y una acción, **Cuando** aplico los filtros, **Entonces** solo
   aparecen los registros que cumplen todo, y se conservan al cambiar de página.
3. **Dado** un registro de edición, **Cuando** abro su detalle, **Entonces** una ventana muestra el antes y el después
   lado a lado, con los campos que cambiaron resaltados.
4. **Dado** que no soy administrador, **Cuando** abro la dirección de la auditoría, **Entonces** recibo un 403.

---

### User Story 5 - Reconocer el panel técnico (Priority: P3)

Como persona que mantiene el sistema, entro al panel técnico y reconozco que pertenece al mismo sistema.

**Why this priority**: no interviene en el trabajo diario.

**Independent Test**: entrar al panel con una cuenta autorizada y con una que no lo está.

**Acceptance Scenarios**:

1. **Dado** que tengo acceso al panel técnico, **Cuando** entro, **Entonces** veo el nombre, el logo y los colores del
   sistema.
2. **Dado** que no tengo acceso, **Cuando** abro su dirección, **Entonces** recibo la página 403 del sistema.

### Edge Cases

- **Cierre por accidente**: si un formulario tiene cambios sin guardar, cerrarlo con Escape, con la X o pulsando fuera pide
  confirmar antes de descartarlos.
- **Se pierde la sesión o el permiso con una ventana abierta**: al enviar, la persona llega al inicio de sesión o ve el
  rechazo con un mensaje claro; la ventana nunca queda en blanco ni simula que guardó.
- **Se pierde la conexión al guardar**: la ventana sigue abierta con lo escrito y avisa que no se pudo guardar.
- **Doble clic en guardar**: el contacto se crea una sola vez.
- **Contacto eliminado por otra persona mientras se editaba**: se cierra la ventana y se avisa, como hoy.
- **Dirección abierta directamente**, desde un favorito o un enlace compartido: muestra el mismo contenido en una página
  completa, con los mismos permisos.
- **Sin acceso a los estilos o iconos**, que se descargan de internet: las páginas pierden el diseño, pero siguen
  funcionando.
- **Navegador sin JavaScript o con un fallo en él**: ver, crear, editar y eliminar siguen funcionando en páginas
  completas.
- **Número pegado con su prefijo** (`+51 987 654 321`): se acepta si coincide con el prefijo elegido; si no, el error
  indica ambos prefijos.
- **Prefijo compartido por varios países** (`+1`, de Estados Unidos y Canadá): se acepta cualquiera de ellos, y se guarda
  el país al que pertenece el número.
- **País cuya numeración no distingue móvil de fijo** (Estados Unidos, México), o número de servicio (`0800`): se acepta
  la clase que indique la persona.
- **Teléfono guardado antes con la clase equivocada**: se sigue viendo y buscando, pero hay que corregirlo para guardar
  la siguiente edición del contacto.
- **Nombres muy largos** (200 caracteres entre nombres y apellidos): se recortan en la tabla sin romperla y se leen
  completos al abrir el contacto.
- **Persona sin nombre registrado**: el avatar usa la inicial del correo.
- **Foto que no se puede cargar**: se muestran las iniciales.
- **Registros de auditoría antiguos**, con datos que ya no se usan: el detalle los muestra igual que el historial de hoy.
- **Error 500**: su página se muestra aunque la base de datos no responda, por lo que no incluye el menú.

## Requirements *(mandatory)*

### Functional Requirements

#### Identidad visual

- **FR-086**: Todas las pantallas DEBEN compartir los mismos colores, tipografía, espaciados, bordes, sombras y
  componentes: fondo claro, contenido en tarjetas blancas, azul marino como color principal y un solo color de acento
  para la acción principal. La apariencia DEBE ser la misma para usuarios y administradores. *Por qué*: lo aprendido
  en una pantalla sirve en todas.
- **FR-087**: Cada vista y cada ventana DEBE tener como máximo un botón principal relleno; las demás acciones van como
  botones de contorno, enlaces o iconos. En una confirmación destructiva, el principal es rojo. *Por qué*: deja claro
  cuál es el siguiente paso y cuál no se debe pulsar sin pensar.
- **FR-088**: Las etiquetas DEBEN usar siempre el color de la tabla "Etiquetas de color" y llevar texto. *Por qué*: un
  mismo color con dos significados confunde, y no todas las personas distinguen los colores.
- **FR-089**: La navegación, las acciones y los estados vacíos DEBEN llevar icono. Un botón que solo tiene icono DEBE
  tener un nombre accesible y mostrarlo al pasar el puntero o recibir el foco. *Por qué*: los iconos agilizan reconocer
  una acción, pero no siempre se entienden solos.
- **FR-090**: El sistema DEBE ser accesible: contraste de al menos 4.5:1 en textos, foco visible, etiqueta en cada campo,
  texto alternativo en las fotos y uso completo con teclado. *Por qué*: cualquier persona del equipo debe poder
  trabajar con él.
- **FR-091**: Toda pantalla DEBE poder usarse desde 360 píxeles de ancho, sin perder información ni acciones. *Por
  qué*: parte del trabajo se hace desde el celular.

#### Estructura común

- **FR-092**: Toda pantalla con sesión DEBE tener un menú lateral fijo con el nombre del sistema y las secciones
  permitidas: Clientes y Proveedores según el permiso de ver; Usuarios y Auditoría solo para administradores. La sección
  activa se resalta y lo no permitido no aparece. En pantallas pequeñas DEBE plegarse en un botón. *Por qué*: una sola
  forma de moverse, sin mostrar lo que la persona no puede usar.
- **FR-093**: Al pie del menú DEBEN aparecer el avatar con iniciales, el nombre, el rol y el botón de cerrar sesión.
  *Por qué*: en un equipo compartido, cada persona debe ver con qué cuenta trabaja.
- **FR-094**: Cada vista DEBE tener una cabecera con título, subtítulo con el conteo o una descripción, y su acción
  principal a la derecha. *Por qué*: orienta sin tener que leer el resto.
- **FR-095**: Tras cada acción DEBE aparecer un aviso breve que diga qué se hizo, como "Cliente guardado". Los avisos
  de éxito desaparecen solos; los de error permanecen hasta cerrarlos. Ambos DEBEN anunciarse a los lectores de
  pantalla. *Por qué*: confirma el resultado sin interrumpir, y un error no debe pasar inadvertido.

#### Ventanas

- **FR-096**: Las ventanas DEBEN mantener el foco dentro mientras están abiertas, cerrarse con Escape y devolver el foco
  al elemento que las abrió. *Por qué*: sin eso, quien usa teclado o lector de pantalla se pierde.
- **FR-097**: Un formulario en ventana que el servidor rechaza DEBE seguir abierto, con cada error junto a su campo y sin
  perder lo escrito, las filas añadidas ni la foto elegida. Las contraseñas son la excepción: se vuelven a escribir.
  *Por qué*: repetir el trabajo por un error de un campo es lo que más frustra; una contraseña nunca debe volver
  desde el servidor.
- **FR-098**: Cerrar un formulario con cambios sin guardar DEBE pedir confirmación. *Por qué*: Escape o un clic fuera de
  la ventana no deben borrar el trabajo de alguien.
- **FR-099**: Cada ventana DEBE tener su propia dirección, que abierta directamente muestra el mismo contenido en una
  página completa y con las mismas comprobaciones de permisos. *Por qué*: los enlaces compartidos siguen sirviendo, y
  el sistema funciona aunque falle el JavaScript.

#### Acceso y errores

- **FR-100**: El inicio de sesión DEBE ser una tarjeta centrada con el nombre del sistema, el correo, la contraseña y un
  botón, con los errores dentro y los mismos mensajes de FR-004 y FR-005. *Por qué*: cambia la apariencia, no lo que se
  revela a un extraño.
- **FR-101**: Sin tableros asignados, la persona DEBE ver un mensaje con icono que indique contactar al administrador.
  *Por qué*: sabe que su cuenta funciona y a quién acudir (FR-071).
- **FR-102**: Las páginas de error 403, 404 y 500 DEBEN tener el mismo diseño, un mensaje claro y un botón para volver. El
  404 DEBE ser igual para lo inexistente y para lo que no se puede ver (FR-067). *Por qué*: un error también es parte
  del sistema, y no debe revelar nada.

#### Contactos

- **FR-103**: La vista de contactos DEBE tener una pestaña por cada tipo permitido, cada una con buscador, tabla,
  paginación y estado vacío propios. El estado vacío DEBE distinguir "no hay contactos" de "ninguno coincide". *Por
  qué*: mantiene separados los tableros de la 002 y aclara qué hacer a continuación.
- **FR-104**: Cada fila DEBE mostrar el avatar con iniciales, el nombre en negrita con el DNI debajo, el primer teléfono
  con formato legible y el primer correo, con "+N" si hay más, y las acciones permitidas como iconos. *Por qué*: permite
  reconocer y contactar a alguien sin abrir su ficha. Ninguno se presenta como principal.
- **FR-105**: Ver un contacto DEBE mostrar en una ventana la foto grande, los datos, todos los teléfonos como enlaces
  para llamar y todos los correos como enlaces para escribir, la etiqueta de tipo y las fechas de creación y
  modificación. *Por qué*: reúne todo en un lugar y ahorra copiar datos a mano.
- **FR-106**: Crear y editar un contacto DEBE hacerse en una ventana con las secciones Datos personales, Teléfonos,
  Correos y Foto. Las filas se agregan y quitan sin recargar, y la foto elegida se ve antes de guardar. Al editar, el
  tipo no aparece como dato del formulario. *Por qué*: un formulario por partes se llena con menos errores, y lo que no
  se puede cambiar no debe parecer editable.
- **FR-107**: Eliminar un contacto DEBE pedir confirmación en una ventana que muestre su nombre. *Por qué*: evita
  eliminar a la persona equivocada.
- **FR-108**: Los contactos eliminados, la restauración, el historial de un contacto y el borrado de fotos anteriores
  DEBEN conservarse con el nuevo diseño y con los mismos permisos. *Por qué*: la descripción no los menciona, pero
  quitarlos cambiaría el comportamiento.
- **FR-120**: Al crear y editar un contacto, cada teléfono DEBE tener una lista desplegable con el nombre y el prefijo de
  cada país, con Perú (+51) elegido en las filas nuevas. Al editar, DEBE mostrar el país guardado. El número DEBE existir
  en el plan telefónico del prefijo elegido. *Por qué*: nadie tiene que saberse el prefijo, y un número extranjero no se
  confunde con uno local.
- **FR-121**: El sistema DEBE rechazar un teléfono marcado como móvil si su número es de un fijo, y al revés, cuando el
  plan telefónico del país los distingue. El error DEBE decir cuál es la clase correcta. *Por qué*: si la clase está mal,
  se escribe a un número que no recibe mensajes.

#### Usuarios

- **FR-109**: La tabla de usuarios DEBE mostrar avatar, nombre, correo, rol, estado, último acceso y un menú con las
  acciones que corresponden: editar, permisos, cambiar contraseña, bloquear o desbloquear, desactivar o reactivar, y
  dar o quitar el rol de administrador. *Por qué*: todo se resuelve desde un mismo lugar.
- **FR-110**: La tabla DEBE poder filtrarse por estado y buscarse por nombre o correo, sin distinguir mayúsculas ni tildes.
  El texto buscado NO DEBE aparecer en la dirección ni en los registros técnicos. *Por qué*: con muchas cuentas, recorrer
  páginas es lento; el correo es un dato personal (FR-030).
- **FR-111**: Crear y editar una cuenta, cambiar su contraseña y asignar sus permisos DEBE hacerse en ventanas, con las
  reglas de la 001 y la 002. Al cambiar o crear una contraseña, los requisitos DEBEN estar a la vista. *Por qué*: evita
  descubrir los requisitos a base de errores.
- **FR-112**: La matriz de permisos DEBE usar interruptores y comportarse como indica FR-080. El servidor la valida
  igualmente. *Por qué*: un interruptor comunica mejor que algo queda activo o inactivo.
- **FR-113**: Bloquear, desbloquear, desactivar, reactivar y cambiar el rol DEBEN pedir confirmación en una ventana que
  explique la consecuencia, como "se cerrarán sus sesiones abiertas". *Por qué*: hoy se aplican con un clic, y un error
  deja a alguien sin acceso.

#### Auditoría

- **FR-114**: La auditoría DEBE consultarse en una pantalla propia, solo para administradores y solo de lectura, con las
  pestañas Contactos, Permisos y Cuentas. La última reúne altas, ediciones, bloqueos, roles y cambios de contraseña, sin
  mostrar nunca la contraseña. *Por qué*: quien administra no debe aprender otra herramienta para responder quién hizo un
  cambio.
- **FR-115**: Cada pestaña DEBE mostrar fecha, persona que hizo el cambio, acción, objeto afectado e IP, con paginación y
  filtros por rango de fechas, persona y acción. Permisos no lleva el filtro por acción, porque solo tiene una. *Por
  qué*: son las tres preguntas habituales: cuándo, quién y qué.
- **FR-116**: El detalle de un registro DEBE abrirse en una ventana con el antes y el después lado a lado, y resaltar los
  campos que cambiaron con algo más que el color. En una pantalla pequeña, uno debajo del otro. *Por qué*: lo importante
  es la diferencia, no el registro completo.

#### Panel técnico

- **FR-117**: El panel técnico DEBE mostrar el nombre, el logo y los colores del sistema, sin rediseñar sus pantallas. *Por
  qué*: se usa poco, y rehacerlo no aporta al trabajo diario.
- **FR-118**: El panel técnico DEBE seguir siendo accesible solo para administradores y solo de lectura. *Por qué*: no
  hace falta un tercer nivel de acceso para consultar lo mismo que ya pueden ver.

#### Lo que no cambia

- **FR-119**: Ninguna regla de negocio, permiso, validación ni registro de auditoría de la 001 y la 002 DEBE cambiar,
  salvo los de "Requisitos que cambian". *Por qué*: el objetivo es la apariencia, y mezclar ambas cosas
  impediría saber qué causó un problema.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-016**: El 100 % de las pantallas con sesión usa el mismo menú, cabecera, colores y componentes; ninguna conserva el
  diseño anterior, salvo el interior del panel técnico.
- **SC-017**: Una persona sin un permiso encuentra 0 elementos relacionados con él: ni sección, ni pestaña, ni botón, ni
  icono. Se comprueba con las 8 combinaciones de tipo y acción.
- **SC-018**: El 100 % de los formularios en ventana conserva lo escrito tras un rechazo del servidor, incluida la foto y
  salvo las contraseñas.
- **SC-019**: Crear, editar y eliminar un contacto, y dar permisos a una cuenta, se completa solo con el teclado.
- **SC-020**: Ningún texto tiene un contraste menor de 4.5:1.
- **SC-021**: A 360 píxeles de ancho, ninguna pantalla obliga a desplazarse hacia los lados, salvo dentro de una tabla.
- **SC-022**: Con 5 000 contactos, abrir un tablero o buscar en él sigue tardando menos de 1 segundo (SC-006).
- **SC-023**: Un administrador encuentra quién hizo un cambio concreto, entre 1 000 registros, en menos de 1 minuto.
- **SC-024**: Las pruebas existentes siguen pasando. Solo se ajustan las comprobaciones de textos o HTML exactos y los
  datos de las que contradigan FR-120 o FR-121. El 100 % de los ajustes figura en una lista revisable, con su motivo.
- **SC-025**: El 100 % de los teléfonos que se guardan existe en el plan de su prefijo y coincide con su clase, cuando el
  país la distingue.

## Assumptions

**Alcance**

- El filtro y el buscador de usuarios, los filtros de auditoría y la confirmación de las acciones de cuenta son
  funciones nuevas. Se incluyen porque la descripción las pide, aunque hable de no cambiar el comportamiento.
- Fuera de alcance: modo oscuro, personalizar colores, otros idiomas, exportar la auditoría y rediseñar el panel técnico.
- El sistema no tiene logo: se usará uno sencillo, hecho con un icono y el nombre "Gestor de contactos".

**Contactos**

- La tabla muestra el primer teléfono y el primer correo registrados. Ninguno se marca como principal, ni en la pantalla
  ni en los datos.
- El sistema comprueba la clase del teléfono, pero no la elige: la sigue indicando la persona.
- La tabla usa iniciales y no fotos. Las fotos se guardan en su tamaño original, de hasta 2 MB, y cargar 20 por página
  haría lento el tablero, sobre todo en el celular. La foto se ve al abrir el contacto.

**Usuarios y auditoría**

- "Último acceso" es la fecha del último inicio de sesión correcto, que el sistema ya guarda.
- El panel técnico se abre desde el pie del menú, solo para administradores.
- El listado de usuarios conserva la columna de permisos que ya tiene.
- El filtro por usuario de la auditoría se refiere a quien hizo el cambio.
- El historial de cada contacto se conserva: la auditoría responde qué pasó en el sistema, y el historial, qué pasó con
  un contacto.
