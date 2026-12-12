# Feature Specification: Gestor de contactos

**Feature Branch**: `001-gestor-contactos`

**Created**: 2026-12-11

**Status**: Draft

**Input**: User description: "Construir un gestor de contactos web para una pequeña empresa que hoy guarda los datos de sus clientes y proveedores en hojas de cálculo. Problemas actuales: se pierden datos, hay contactos duplicados y cualquiera puede ver todo. El sistema debe permitir que solo personas autorizadas gestionen los contactos, sin duplicados y sin perder información."

## Clarifications

### Session 2026-12-11

- P: ¿Cuál es el mínimo de medios de contacto? → R: al menos un teléfono y al menos un correo.
- P: ¿La foto es obligatoria al crear un contacto? → R: sí.
- P: ¿Quién puede eliminar contactos? → R: solo el administrador.
- P: ¿La búsqueda distingue tildes? → R: no, las ignora.
- P: ¿Qué documentos de identidad se aceptan? → R: cliente, DNI o carné de extranjería; proveedor, DNI,
  carné de extranjería o RUC.
- P: ¿Quién puede modificar el documento de un contacto ya creado? → R: solo el administrador.
- P: ¿Cómo se nombra a un proveedor con RUC? → R: con la razón social, además de los nombres y apellidos de
  la persona de contacto.
- P: ¿Puede repetirse el documento de identidad? → R: sí, pero el formulario muestra una advertencia.
  Reemplaza la regla inicial, que prohibía dos contactos no eliminados con el mismo DNI.
- P: ¿Quién puede crear un contacto con un documento repetido? → R: cualquier usuario.
- P: ¿Hay advertencia si un RUC contiene el DNI de otro contacto? → R: sí.
- P: ¿Se marca un teléfono o un correo como principal? → R: no; basta con que haya al menos uno de cada uno.

### Session 2026-12-12

- P: ¿Se pueden corregir el correo y el nombre de una cuenta ya creada? → R: sí, solo un administrador.
- P: ¿Se cierran las sesiones al corregirlos? → R: sí, todas las de esa cuenta.
- P: ¿Se ven las fotos anteriores en el historial? → R: sí, solo las ve un administrador.
- P: ¿Se pueden borrar fotos de forma definitiva? → R: sí, un administrador, y solo las ya reemplazadas.
- P: ¿Se acepta el pasaporte como documento de identidad? → R: sí, para cualquier tipo de contacto.
- P: ¿Cuándo puede repetirse un documento? → R: solo si el otro contacto es de otro tipo, es decir, uno es
  cliente y el otro proveedor. Reemplaza la regla anterior, que permitía repetirlo siempre tras confirmar.
- P: ¿Cuándo advierte un RUC que contiene un DNI? → R: solo si los dos contactos son proveedores.

## Roles

| Acción | Usuario | Administrador |
|--------|---------|---------------|
| Crear, ver, editar y buscar contactos | Sí | Sí |
| Modificar el documento de identidad de un contacto ya creado | No | Sí |
| Eliminar contactos | No | Sí |
| Ver la auditoría y restaurar contactos | No | Sí |
| Gestionar cuentas de usuario | No | Sí |

No hay registro público: solo un administrador crea cuentas.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Inicio de sesión persistente (Priority: P1)

Como persona registrada, inicio sesión con correo y contraseña. La sesión se mantiene al recargar la
página o volver al día siguiente, hasta que la cierro. Termina antes si un administrador bloquea o
desactiva mi cuenta, o cambia mi contraseña, mi correo o mi nombre.

**Why this priority**: hoy cualquiera puede ver todos los datos. Sin control de acceso, ninguna otra
función se puede usar de forma segura.

**Independent Test**: con una cuenta de prueba, iniciar sesión, cerrar y reabrir el navegador, volver
al día siguiente y cerrar sesión. Luego intentar abrir páginas internas sin sesión.

**Acceptance Scenarios**:

1. **Dado** una cuenta activa, **Cuando** ingreso el correo y la contraseña correctos, **Entonces**
   accedo al listado de contactos.
2. **Dado** que inicié sesión, **Cuando** recargo la página o reabro el navegador al día siguiente,
   **Entonces** sigo dentro sin volver a ingresar mis datos.
3. **Dado** que inicié sesión, **Cuando** cierro sesión, **Entonces** las páginas internas me piden
   iniciar sesión otra vez, incluso al usar el botón "atrás" y recargar.
4. **Dado** que no tengo sesión, **Cuando** abro la dirección de una página interna o de una foto,
   **Entonces** no veo su contenido y se me pide iniciar sesión.
5. **Dado** un correo inexistente o una contraseña incorrecta, **Cuando** intento entrar, **Entonces**
   veo el mismo mensaje genérico en ambos casos.
6. **Dado** una cuenta activa con 4 intentos fallidos consecutivos, **Cuando** falla el quinto,
   **Entonces** la cuenta queda bloqueada y sus sesiones abiertas se cierran.
7. **Dado** una cuenta con 4 intentos fallidos consecutivos, **Cuando** entro correctamente,
   **Entonces** el contador vuelve a cero.
8. **Dado** una cuenta bloqueada, **Cuando** ingreso la contraseña correcta, **Entonces** no entro y
   veo "cuenta bloqueada, contacta al administrador". **Cuando** ingreso una incorrecta, **Entonces**
   veo solo el mensaje genérico.
9. **Dado** que tengo la sesión abierta, **Cuando** un administrador bloquea o desactiva mi cuenta, o
   cambia mi contraseña, **Entonces** mi siguiente acción me lleva al inicio de sesión.

---

### User Story 2 - Gestión de contactos (Priority: P1)

Como usuario, creo, veo y edito contactos. Como administrador, además corrijo su documento de identidad
y los elimino. Cada contacto tiene nombres, apellidos, documento de identidad, tipo (cliente, proveedor o
ambos), uno o más teléfonos, uno o más correos y una foto. Los proveedores con RUC tienen además razón
social.

**Why this priority**: es el propósito del sistema; reemplaza las hojas de cálculo y advierte de posibles
duplicados.

**Independent Test**: como usuario, crear un contacto con foto y varios teléfonos y correos, editarlo e
registrar otro de distinto tipo con el mismo documento tras ver la advertencia. Comprobar que solo un administrador puede cambiar el documento o eliminar
el contacto.

**Acceptance Scenarios**:

1. **Dado** un formulario con datos válidos, una foto, dos teléfonos y dos correos, **Cuando** guardo,
   **Entonces** el contacto aparece en el listado y su detalle muestra todo lo ingresado.
2. **Dado** un cliente no eliminado con DNI 12345678, **Cuando** escribo ese DNI en el formulario de un
   proveedor, **Entonces** veo, antes de guardar, una advertencia que indica quién lo tiene registrado.
3. **Dado** esa advertencia, **Cuando** confirmo que quiero continuar y guardo, **Entonces** el contacto se
   guarda; **Cuando** guardo sin confirmar, **Entonces** no se guarda y la advertencia sigue visible.
4. **Dado** un formulario con varios errores, **Cuando** guardo, **Entonces** no se guarda nada, cada
   error aparece en español junto a su campo y los datos de texto ingresados se conservan.
5. **Dado** el teléfono `987 654 321` ya ingresado, **Cuando** agrego `+51987654321` al mismo contacto,
   **Entonces** se rechaza por repetido.
6. **Dado** un número que no existe en el plan de numeración de su país, **Cuando** guardo, **Entonces**
   se rechaza aunque tenga una cantidad de dígitos verosímil.
7. **Dado** los correos `Ana@Empresa.pe` y `ana@empresa.pe` en un mismo contacto, **Cuando** guardo,
   **Entonces** se rechaza por repetido.
8. **Dado** un archivo de texto renombrado a `foto.jpg`, **Cuando** lo subo como foto, **Entonces** se
   rechaza e indica los formatos permitidos.
9. **Dado** un contacto con tres teléfonos, **Cuando** edito sus datos y uno de los teléfonos es
   inválido, **Entonces** el contacto y todos sus teléfonos quedan como estaban.
10. **Dado** que soy administrador, **Cuando** elimino un contacto y confirmo, **Entonces** deja de
    aparecer en listados y búsquedas, y su documento ya no genera advertencias.
11. **Dado** un usuario sin rol de administrador, **Cuando** intenta eliminar un contacto, incluso
    enviando la petición a mano, **Entonces** el servidor lo rechaza y el contacto no cambia.
12. **Dado** un formulario sin teléfono, sin correo o sin foto, **Cuando** creo el contacto, **Entonces**
    no se crea y se indica qué falta.
13. **Dado** un contacto con un solo teléfono o un solo correo, **Cuando** intento quitarlo sin agregar
    otro, **Entonces** el cambio se rechaza.
14. **Dado** un contacto con foto, **Cuando** lo edito sin elegir otra, **Entonces** conserva la actual.
15. **Dado** un contacto de tipo cliente o ambos, **Cuando** intento registrarlo con RUC, **Entonces** se
    rechaza y se indica que debe usar DNI, carné de extranjería o pasaporte.
16. **Dado** un contacto de tipo proveedor, **Cuando** lo registro con DNI, carné de extranjería,
    pasaporte o RUC válidos, **Entonces** se crea.
17. **Dado** un proveedor, **Cuando** ingreso el RUC `20123456780`, cuyo dígito verificador es incorrecto,
    **Entonces** se rechaza.
18. **Dado** un usuario sin rol de administrador, **Cuando** edita un contacto, **Entonces** ve el
    documento sin poder cambiarlo; y si envía a mano otro tipo o número de documento, el servidor rechaza
    la edición completa y nada cambia.
19. **Dado** que soy administrador, **Cuando** corrijo el documento de un contacto por otro válido,
    **Entonces** se guarda y el historial muestra el anterior y el nuevo.
20. **Dado** un proveedor con RUC, **Cuando** intento cambiar su tipo a cliente o ambos sin cambiar el
    documento, **Entonces** se rechaza y se explica el motivo.
21. **Dado** un proveedor con RUC, **Cuando** lo guardo sin razón social, **Entonces** se rechaza;
    **Cuando** ingreso "Servicios 3 Hermanos S.A.C.", **Entonces** se acepta.
22. **Dado** que soy administrador, **Cuando** cambio el documento de un cliente por el de un proveedor no
    eliminado, **Entonces** veo la misma advertencia y debo confirmar para guardar.
23. **Dado** un proveedor con DNI 12345678, **Cuando** escribo el RUC `10123456781` para otro proveedor,
    **Entonces** veo la advertencia, porque ese RUC contiene el mismo DNI. Si quien tiene el DNI es solo
    cliente, no hay advertencia.
24. **Dado** un cliente no eliminado con DNI 12345678, **Cuando** registro otro contacto de tipo cliente o
    ambos con ese DNI, **Entonces** veo quién lo tiene y no puedo guardarlo, tampoco confirmando.
25. **Dado** un cliente y un proveedor con el mismo documento, **Cuando** intento cambiar el tipo de uno de
    ellos al del otro o a ambos, **Entonces** se rechaza y nada cambia.

---

### User Story 3 - Búsqueda (Priority: P1)

Como usuario, busco contactos por nombres, apellidos, razón social, documento, teléfono o correo, con
coincidencia parcial y sin distinguir mayúsculas ni tildes. El listado está paginado.

**Why this priority**: con cientos o miles de contactos, encontrarlos rápido es la tarea más frecuente.
También ayuda a notar que un contacto ya existe antes de crearlo.

**Independent Test**: con un conjunto de contactos de prueba, buscar por fragmentos de cada campo y
recorrer las páginas de resultados.

**Acceptance Scenarios**:

1. **Dado** un contacto "Rosa Quispe", **Cuando** busco `quis` o `QUIS`, **Entonces** aparece.
2. **Dado** un contacto con DNI 12345678, **Cuando** busco `3456`, **Entonces** aparece.
3. **Dado** un contacto con teléfono `+51987654321`, **Cuando** busco `987 654`, **Entonces** aparece.
4. **Dado** un contacto con dos correos, **Cuando** busco un fragmento que está en ambos, **Entonces**
   aparece una sola vez.
5. **Dado** más resultados de los que caben en una página, **Cuando** avanzo de página, **Entonces** la
   búsqueda se conserva y no se repiten ni se omiten contactos.
6. **Dado** un contacto eliminado, **Cuando** busco cualquiera de sus datos, **Entonces** no aparece.
7. **Dado** un texto sin coincidencias, **Cuando** busco, **Entonces** veo un mensaje que lo indica.
8. **Dado** que busco por documento, teléfono o correo, **Cuando** veo los resultados, **Entonces** el texto
   buscado no forma parte de la dirección de la página.
9. **Dado** los contactos "José Pérez" y "Jose Perez", **Cuando** busco `perez` o `Pérez`, **Entonces**
   aparecen ambos en los dos casos.

---

### User Story 4 - Administración de cuentas (Priority: P2)

Como administrador, creo cuentas, desbloqueo cuentas bloqueadas, desactivo y reactivo cuentas, y cambio
contraseñas.

**Why this priority**: permite que el control de acceso se mantenga sin ayuda técnica. Es P2 porque el
sistema ya puede usarse con las cuentas creadas durante la instalación.

**Independent Test**: como administrador, crear una cuenta, entrar con ella, bloquearla, desbloquearla,
desactivarla y reactivarla. Repetir las acciones con un usuario sin ese rol y comprobar que se rechazan.

**Acceptance Scenarios**:

1. **Dado** que soy administrador, **Cuando** creo una cuenta con correo, rol y contraseña válidos,
   **Entonces** esa persona puede iniciar sesión.
2. **Dado** una cuenta bloqueada, **Cuando** la desbloqueo, **Entonces** queda activa y su contador de
   intentos vuelve a cero.
3. **Dado** una cuenta activa, **Cuando** la desactivo, **Entonces** no puede iniciar sesión; **Cuando**
   la reactivo, **Entonces** puede volver a entrar.
4. **Dado** que cambio la contraseña de una cuenta, **Cuando** se guarda, **Entonces** sus sesiones se
   cierran, la contraseña anterior deja de servir y queda registrado quién la cambió y cuándo.
5. **Dado** que queda un solo administrador activo, **Cuando** se intenta bloquearlo, desactivarlo o
   quitarle el rol, **Entonces** la acción se rechaza y se explica el motivo.
6. **Dado** un usuario sin rol de administrador, **Cuando** envía a mano la petición de una acción de
   administración, **Entonces** el servidor la rechaza y nada cambia.
7. **Dado** una contraseña de menos de 10 caracteres o común, **Cuando** la asigno, **Entonces** se
   rechaza y se explica el motivo.
8. **Dado** un administrador bloqueado y nadie más que pueda desbloquearlo, **Cuando** el responsable
   del servidor sigue el procedimiento de recuperación por consola, **Entonces** recupera el acceso.
9. **Dado** una cuenta con el correo mal escrito, **Cuando** lo corrijo, **Entonces** sus sesiones se cierran,
   esa persona entra con el correo nuevo y la auditoría muestra el anterior y el nuevo.

---

### User Story 5 - Auditoría y restauración (Priority: P3)

Como administrador, veo el historial de cambios de cada contacto (quién, cuándo, desde qué IP, y cómo
estaba antes y después) y restauro contactos eliminados.

**Why this priority**: resuelve la pérdida de datos actual. Las pantallas son P3, pero **el registro de
cada cambio se guarda desde la historia 2**; si no, los primeros cambios quedarían sin historial.

**Independent Test**: crear, editar y eliminar un contacto; revisar su historial como administrador,
restaurarlo y comprobar que un usuario sin ese rol no puede hacer ninguna de las dos cosas.

**Acceptance Scenarios**:

1. **Dado** un contacto editado, **Cuando** abro su historial, **Entonces** veo quién lo cambió, la
   fecha y hora de Lima, la IP, la acción y el estado completo antes y después, con teléfonos y correos.
2. **Dado** un contacto eliminado cuyo documento no tiene otro contacto, **Cuando** lo restauro, **Entonces** vuelve al
   listado con todos sus datos y la restauración queda en el historial.
3. **Dado** un contacto eliminado cuyo documento ya usa otro contacto no eliminado, **Cuando** intento
   restaurarlo, **Entonces** veo quién lo tiene. Si es del mismo tipo, no se puede restaurar; si es de otro
   tipo, se restaura solo si confirmo.
4. **Dado** que el registro de auditoría no puede guardarse, **Cuando** alguien modifica un contacto,
   **Entonces** el cambio no se aplica y se informa que no se pudo guardar.
5. **Dado** un usuario sin rol de administrador, **Cuando** intenta ver la auditoría o restaurar un
   contacto, **Entonces** el servidor lo rechaza.
6. **Dado** cualquier rol, **Cuando** se intenta editar o borrar un registro de auditoría desde el
   sistema, **Entonces** no existe forma de hacerlo.

### Edge Cases

- **Duplicado simultáneo**: dos personas crean a la vez un contacto con el mismo documento. Se
  guarda uno; la otra persona ve el impedimento o la advertencia, según el tipo de contacto.
- **No se puede consultar el documento** mientras se llena el formulario, por ejemplo, por un corte de
  conexión: el servidor hace la misma comprobación al guardar.
- **Edición simultánea**: dos personas editan el mismo contacto. Prevalece el último guardado y el
  historial conserva ambos cambios.
- **Contacto eliminado durante la edición**: al guardar se informa que ya no está disponible y no se
  modifica.
- **Foto y errores de validación**: el navegador no permite conservar un archivo elegido. Si el
  formulario vuelve con errores, se avisa que hay que seleccionar la foto otra vez.
- **Foto de exactamente 2 MB**: se acepta; un byte más se rechaza.
- **Archivo dañado** con apariencia de imagen: se rechaza como foto no válida.
- **Espacios sobrantes** en nombres, documento, teléfonos o correos: se quitan al inicio y al final antes de
  validar. Un nombre formado solo por espacios, guiones o apóstrofos se rechaza.
- **Varios contactos eliminados con el mismo documento**: pueden coexistir. Al restaurar uno, los demás del
  mismo tipo no pueden restaurarse mientras ese siga vigente.
- **Cliente registrado que empieza a vender, o al revés**: basta cambiar su tipo a ambos. Si se prefieren dos
  fichas, una de cliente y otra de proveedor, pueden compartir el documento.
- **Error al escribir el documento al crear**: un usuario sin rol de administrador no puede corregirlo
  después; debe pedirlo a un administrador.
- **Proveedor con RUC que pasa a ser también cliente**: un administrador debe cambiar antes, o en la misma
  edición, el RUC por un DNI, carné de extranjería o pasaporte. La razón social se quita de la ficha y queda en el
  historial.
- **Cuenta inactiva con intentos fallidos**: sigue inactiva y no pasa a bloqueada; así, desbloquear
  nunca reactiva por error una cuenta dada de baja.
- **Cuenta inactiva con contraseña correcta**: ve el mensaje genérico.
- **Último administrador que falla 5 veces**: se bloquea como cualquier cuenta y se recupera por
  consola (ver FR-042 y FR-043).
- **Dos administradores se desactivan entre sí a la vez**: solo una acción se aplica; siempre queda un
  administrador activo.
- **Administrador que cambia su propia contraseña**: puede hacerlo desde la administración de cuentas;
  también se cierran sus sesiones.

## Requirements *(mandatory)*

Todas las reglas se aplican en el servidor, aunque la pantalla también las compruebe.

### Functional Requirements

#### Acceso y sesión

- **FR-001**: El sistema DEBE permitir iniciar sesión con correo y contraseña solo a cuentas activas.
  *Por qué*: solo las personas autorizadas y vigentes deben ver los datos.
- **FR-002**: El sistema DEBE mantener la sesión al recargar o reabrir el navegador, hasta que la
  persona la cierre o se aplique FR-041. *Por qué*: el personal usa el sistema a diario y no debe
  volver a identificarse sin motivo.
- **FR-003**: El sistema DEBE exigir sesión para toda página y archivo, incluidas las fotos, salvo el
  inicio de sesión. *Por qué*: hoy cualquiera puede ver todo.
- **FR-004**: Si el inicio de sesión falla, el sistema DEBE mostrar un mensaje genérico que no revele
  si el correo existe. *Por qué*: evita que un extraño averigüe quién tiene cuenta.
- **FR-005**: El sistema DEBE mostrar "cuenta bloqueada, contacta al administrador" solo si la
  contraseña ingresada es correcta. *Por qué*: orienta a la persona legítima sin dar pistas a otros.
- **FR-006**: Tras 5 intentos fallidos consecutivos, una cuenta activa DEBE pasar a bloqueada. *Por
  qué*: frena a quien intenta adivinar contraseñas.
- **FR-007**: Un inicio de sesión correcto DEBE reiniciar el contador de intentos. *Por qué*: los
  errores ocasionales de semanas distintas no deben acumularse hasta bloquear.
- **FR-008**: El sistema DEBE comprobar los permisos en el servidor en cada petición. *Por qué*:
  ocultar un botón no impide construir la petición a mano.

#### Contactos

- **FR-009**: El sistema DEBE permitir crear, ver, editar y eliminar contactos con nombres, apellidos,
  documento de identidad, razón social (solo con RUC), tipo, teléfonos, correos y foto. *Por qué*: son los
  datos necesarios para identificar y contactar a clientes y proveedores.
- **FR-010**: Nombres y apellidos DEBEN ser obligatorios, de hasta 100 caracteres cada uno, y aceptar
  solo letras (con tildes y ñ), espacios, apóstrofo y guion. *Por qué*: admite nombres reales como
  "Núñez", "D'Angelo" o "Ana-María" y detecta datos puestos en el campo equivocado.
- **FR-011**: Todo contacto DEBE tener un solo documento de identidad, con su tipo y número. El DNI tiene
  exactamente 8 dígitos; el carné de extranjería, exactamente 9 dígitos; el pasaporte, entre
  5 y 12 letras y números, guardados en mayúsculas; el RUC, 11 dígitos con prefijo (10, 15, 16, 17 o 20) y
  dígito verificador válidos. *Por qué*: identifica a cada contacto, y validar el formato detecta errores al
  escribirlo. El formato del pasaporte es amplio porque cada país usa el suyo.
- **FR-050**: Los documentos aceptados DEBEN depender del tipo de contacto, al crearlo y al editarlo. *Por
  qué*: un proveedor puede facturar como empresa; a los clientes se los registra como personas.

  | Tipo de contacto | DNI | Carné de extranjería | Pasaporte | RUC |
  |------------------|-----|----------------------|-----------|-----|
  | Cliente | Sí | Sí | Sí | No |
  | Proveedor | Sí | Sí | Sí | Sí |
  | Ambos | Sí | Sí | Sí | No |

- **FR-051**: Solo un administrador DEBE poder modificar el tipo o el número de documento de un contacto ya
  creado. Cualquier usuario lo ingresa al crear el contacto. *Por qué*: el documento identifica al contacto;
  cambiarlo sin control permitiría suplantarlo.
- **FR-052**: Todo contacto con RUC DEBE tener razón social, de hasta 200 caracteres, además de los nombres y
  apellidos de la persona de contacto. La razón social admite letras, números y signos, y NO DEBE existir si
  el documento no es RUC. *Por qué*: indica qué empresa es y con quién hablar; nombres reales como "Servicios
  3 Hermanos S.A.C." llevan números y signos.
- **FR-057**: Dos contactos no eliminados del mismo tipo NO DEBEN tener el mismo documento. "Ambos" cuenta como
  cliente y como proveedor, así que su documento no se repite en ningún otro contacto. La regla se aplica al
  crear, al cambiar el documento o el tipo y al restaurar, y ninguna confirmación la omite. El formulario DEBE
  indicar, mientras se llena, quién tiene el documento, con acceso a su ficha. *Por qué*: serían dos fichas de
  la misma persona o empresa en el mismo papel, justo los duplicados que se quieren evitar.
- **FR-012**: Cualquier usuario DEBE poder registrar el documento de un contacto no eliminado de otro tipo: un
  cliente y un proveedor. En ese caso, el sistema DEBE mostrar una advertencia mientras se llena el
  formulario, con el nombre de ese contacto y acceso a su ficha. El servidor DEBE repetir la comprobación al
  guardar y no guardar sin la confirmación expresa de la persona. *Por qué*: quien compra y vende puede
  tener una ficha por cada papel; advertir y confirmar evita hacerlo por descuido.
- **FR-053**: Si un proveedor tiene un DNI y otro un RUC que empieza con 10 y contiene ese DNI, el sistema DEBE
  mostrar la advertencia de FR-012 y pedir la misma confirmación. "Ambos" cuenta como proveedor. Si el DNI es
  de alguien que solo es cliente, NO DEBE advertir. *Por qué*: pertenecen a la misma persona, que quedaría dos
  veces como proveedor; que un proveedor sea además cliente es normal.
- **FR-013**: El tipo DEBE ser obligatorio: cliente, proveedor o ambos. *Por qué*: una misma persona
  puede comprar y vender, y duplicarla para reflejarlo crearía dos fichas.
- **FR-014**: El sistema DEBE aceptar teléfonos de cualquier país. Si el número no empieza con "+", DEBE
  asumir Perú (+51). *Por qué*: hay contactos extranjeros, pero la mayoría son locales.
- **FR-015**: Los teléfonos DEBEN validarse según el plan de numeración de su país, no solo por la
  cantidad de dígitos. *Por qué*: un número con el largo correcto puede no existir.
- **FR-016**: Los teléfonos DEBEN guardarse en formato internacional E.164 y no repetirse en el mismo
  contacto. *Por qué*: un formato único permite detectar el mismo número escrito de dos formas.
- **FR-017**: Cada teléfono DEBE indicar si es móvil o fijo. *Por qué*: indica a cuál se puede escribir.
- **FR-018**: Los correos DEBEN tener formato válido, guardarse en minúsculas y no repetirse en el mismo
  contacto. *Por qué*: las mayúsculas no distinguen correos en la práctica y generarían duplicados.
- **FR-019**: Todo contacto DEBE tener siempre al menos un teléfono y al menos un correo, al crearlo y al
  editarlo. *Por qué*: si un medio falla, queda otro para contactar a la persona.
- **FR-020**: La foto DEBE ser obligatoria al crear un contacto. Después puede reemplazarse, pero no
  quitarse. *Por qué*: ayuda a reconocer a la persona y evita fichas incompletas.
- **FR-021**: La foto DEBE ser JPG, PNG o WebP, comprobado por el contenido real del archivo y no por su
  extensión, y pesar como máximo 2 MB. *Por qué*: impide subir archivos peligrosos disfrazados de
  imagen y limita el espacio usado.
- **FR-022**: El servidor DEBE generar el nombre de cada foto. *Por qué*: el nombre original puede
  contener datos personales, pisar otro archivo o usarse para un ataque.
- **FR-023**: Crear o editar un contacto con sus teléfonos y correos DEBE ser una sola operación: se
  guarda todo o nada. *Por qué*: evita fichas a medias.
- **FR-024**: Solo un administrador DEBE poder eliminar contactos, previa confirmación. *Por qué*:
  eliminar oculta información a todo el equipo.
- **FR-025**: La eliminación DEBE ser lógica: el contacto desaparece de listados y búsquedas y su
  documento deja de generar advertencias, pero sus datos se conservan. *Por qué*: un error no debe causar pérdida de datos.
- **FR-026**: Los errores de validación DEBEN mostrarse en español junto a cada campo, y el formulario
  DEBE conservar los datos de texto ingresados. *Por qué*: permite corregir sin volver a escribir todo.

#### Búsqueda y listado

- **FR-027**: El sistema DEBE buscar por nombres, apellidos, razón social, documento, teléfono y correo, con
  coincidencia parcial y sin distinguir mayúsculas ni tildes. *Por qué*: a menudo solo se recuerda una
  parte del dato, y mucha gente escribe sin tildes.
- **FR-028**: Al buscar teléfonos, el sistema DEBE ignorar espacios, guiones y paréntesis del texto
  buscado. *Por qué*: se guardan sin separadores, pero la gente los escribe con ellos.
- **FR-029**: El listado y los resultados DEBEN estar paginados, en un orden estable, y conservar la
  búsqueda al cambiar de página. *Por qué*: mostrar miles de contactos juntos es lento y poco útil.
- **FR-030**: Los datos personales (documento, teléfonos, correos), incluido el texto buscado y el documento que se
  consulta para la advertencia, NO DEBEN aparecer en direcciones web ni en registros técnicos. *Por qué*: esas direcciones quedan en
  historiales y se comparten sin querer.

#### Cuentas

- **FR-031**: Solo un administrador DEBE poder crear cuentas; no existe registro público. *Por qué*: la
  empresa decide quién accede.
- **FR-032**: Cada cuenta DEBE tener un correo único, sin distinguir mayúsculas, y un rol: usuario o
  administrador. *Por qué*: el correo identifica a quien entra y a quien hizo cada cambio.
- **FR-033**: Cada cuenta DEBE estar en un solo estado: activo, bloqueado o inactivo. *Por qué*:
  distingue un bloqueo por seguridad de una baja.
- **FR-034**: Un administrador DEBE poder bloquear, desactivar y reactivar cuentas, y cambiar su rol.
  *Por qué*: las personas entran, salen y cambian de función.
- **FR-054**: Un administrador DEBE poder corregir el correo, los nombres y los apellidos de una cuenta. La
  auditoría DEBE guardar los valores anteriores y los nuevos. *Por qué*: un error al crearla no debe obligar a
  dar de baja la cuenta, y el registro debe permitir saber a quién pertenecía un correo.
- **FR-035**: Solo un administrador DEBE poder desbloquear una cuenta desde el sistema, y al hacerlo el
  contador vuelve a cero. *Por qué*: obliga a que una persona revise qué pasó.
- **FR-036**: Solo un administrador DEBE poder cambiar contraseñas. No existe "cambiar mi contraseña" ni
  recuperación por correo. *Por qué*: la empresa quiere control central del acceso.
- **FR-037**: El sistema DEBE registrar quién cambió cada contraseña y cuándo, sin guardar la contraseña
  en el registro. *Por qué*: permite rastrear accesos indebidos.
- **FR-038**: Las contraseñas DEBEN tener al menos 10 caracteres y no ser contraseñas comunes. *Por
  qué*: las cortas o conocidas son las primeras que se prueban en un ataque.
- **FR-039**: Las contraseñas NO DEBEN guardarse de forma que puedan leerse o recuperarse. *Por qué*: si
  se filtran los datos, las contraseñas no quedan expuestas.
- **FR-040**: Los cambios de estado, rol, contraseña, correo y nombre, y la creación de cuentas, DEBEN quedar en un
  registro de solo inserción con quién, cuándo, desde qué IP, la acción y la cuenta afectada. *Por qué*:
  la constitución (principio II) exige registrar todo cambio.
- **FR-041**: Bloquear o desactivar una cuenta, o cambiar su contraseña, correo o nombre, DEBE cerrar
  todas sus sesiones abiertas. *Por qué*: si el acceso se retira, debe terminar de inmediato; si cambian sus
  datos, la persona vuelve a identificarse con los nuevos.
- **FR-042**: El sistema DEBE impedir que un administrador bloquee, desactive o quite el rol al último
  administrador activo. El bloqueo automático de FR-006 sí se le aplica. *Por qué*: evita quedarse sin
  administración por error, sin dejar esa cuenta expuesta a intentos ilimitados.
- **FR-043**: DEBE existir un procedimiento desde la consola del servidor para recuperar el acceso de un
  administrador bloqueado, y su uso DEBE quedar registrado. *Por qué*: si se bloquea el único
  administrador, nadie puede desbloquearlo desde el sistema.

#### Auditoría y restauración

- **FR-044**: Crear, editar, eliminar y restaurar un contacto DEBE registrar el usuario, la fecha y hora,
  la IP, la acción y el estado completo antes y después, incluidos teléfonos y correos. *Por qué*:
  permite saber qué pasó y recuperar cualquier dato anterior.
- **FR-045**: El registro DEBE guardarse en la misma operación que el cambio. Si no puede guardarse, el
  cambio NO DEBE aplicarse. *Por qué*: un historial con huecos no es confiable.
- **FR-046**: La auditoría NO DEBE poder editarse ni borrarse desde el sistema. *Por qué*: quien comete
  un error o abuso no debe poder ocultarlo.
- **FR-047**: Solo los administradores DEBEN ver la auditoría y los contactos eliminados. *Por qué*:
  contiene datos personales, incluso los ya corregidos o eliminados.
- **FR-048**: Un administrador DEBE poder restaurar un contacto eliminado con todos sus datos. Si su
  documento ya pertenece a otro contacto no eliminado, DEBE aplicar FR-057, FR-012 y FR-053. *Por qué*: recupera errores y aplica la misma regla que al crear.
- **FR-055**: El historial DEBE mostrar la foto anterior y la nueva de cada cambio de foto. *Por qué*: conservar
  una foto que nadie puede ver desde el sistema no permite recuperarla.
- **FR-056**: Un administrador DEBE poder borrar de forma definitiva una foto ya reemplazada, previa confirmación.
  La foto actual no se puede borrar, tampoco la de un contacto eliminado. El borrado DEBE quedar en la
  auditoría, y el historial DEBE indicar que esa foto se borró. *Por qué*: puede haberse subido una imagen
  equivocada, o la persona puede pedir que se borre; la actual es obligatoria y hace falta para restaurar.

#### Presentación

- **FR-049**: La interfaz y los mensajes DEBEN estar en español (Perú), y las fechas mostrarse en hora
  de Lima. *Por qué*: es el idioma y la zona horaria de quienes usan el sistema.

### Key Entities

- **Cuenta**: persona que accede al sistema. Tiene nombre, correo único, contraseña protegida, rol,
  estado y contador de intentos fallidos. Puede tener varias sesiones abiertas.
- **Contacto**: cliente, proveedor o ambos. Tiene nombres, apellidos, documento de identidad (tipo
  y número), razón social si tiene RUC, tipo, foto y una marca que indica si fue eliminado.
- **Teléfono**: pertenece a un contacto. Tiene número internacional y clase (móvil o fijo).
- **Correo**: pertenece a un contacto. Tiene una dirección.
- **Registro de auditoría de contacto**: describe un cambio: contacto, usuario, fecha y hora, IP, acción,
  estado anterior y estado posterior. No se modifica.
- **Registro de cambios de cuenta**: describe una acción sobre una cuenta: cuenta afectada, quién la
  hizo, fecha y hora, IP y acción. Nunca contiene contraseñas. No se modifica.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El 100 % de los intentos de guardar un documento que ya tiene otro contacto no eliminado se
  rechaza si es del mismo tipo, y exige confirmación si es de otro, aunque la petición se envíe sin pasar por
  la pantalla o dos personas guarden en el mismo instante.
- **SC-002**: El 100 % de las páginas, salvo el inicio de sesión, y el 100 % de las fotos son
  inaccesibles sin sesión.
- **SC-003**: El 100 % de las acciones de administración se rechazan cuando las solicita un usuario sin
  ese rol, aunque construya la petición a mano.
- **SC-004**: El 100 % de los cambios de contactos tiene su registro de auditoría con el estado anterior
  y posterior.
- **SC-005**: Una persona nueva puede levantar el proyecto y entrar con el usuario de prueba siguiendo
  solo el README.
- **SC-006**: La búsqueda muestra resultados en menos de 1 segundo con 5 000 contactos.
- **SC-007**: El 100 % de los contactos eliminados puede restaurarse con todos sus datos.
- **SC-008**: Al bloquear, desactivar o cambiar la contraseña de una cuenta, ninguna de sus sesiones
  anteriores permite realizar una acción más.

## Assumptions

**Alcance**

- Fuera de alcance: registro público, recuperación de contraseña por correo, importación desde hojas de
  cálculo, API pública y varias empresas en un mismo sistema.
- Los únicos documentos aceptados son DNI, carné de extranjería, pasaporte y RUC.
- No se registra el país que emitió el pasaporte, así que dos pasaportes de países distintos con el mismo número
  cuentan como el mismo documento.
- El primer administrador se crea durante la instalación, según el README.

**Sesión y cuentas**

- La sesión no caduca por inactividad de horas o días. Si la tecnología exige un límite, será de al
  menos 30 días sin uso y se documentará en el plan.
- Una persona puede tener sesiones en varios dispositivos. "Cerrar sesión" cierra solo la actual.
- El administrador entrega la contraseña a cada persona por un medio externo al sistema.
- Reactivar una cuenta la deja activa y con el contador en cero.
- Los recursos visuales de la página de inicio de sesión, como estilos o logotipo, se consideran parte de
  ella y no contienen datos de la empresa.

**Contactos y búsqueda**

- El mismo teléfono o correo puede estar en contactos distintos, por ejemplo, la central de una empresa.
  Esos casos no generan advertencia.
- "Ambos" significa cliente y proveedor a la vez, así que cumple la regla más estricta: no admite RUC.
- El sistema valida el formato de los documentos, pero no consulta a RENIEC, Migraciones ni SUNAT.
- Editar un contacto sin cambiar su documento ni su tipo no vuelve a mostrar la advertencia.
- Cualquier usuario puede corregir la razón social; solo el tipo y el número de documento están reservados al
  administrador.
- La persona que registra el teléfono indica si es móvil o fijo; el sistema no lo deduce.
- La búsqueda también trata la ñ como n: `nunez` encuentra "Núñez". Los datos se guardan y muestran tal
  como se escribieron.
- El listado muestra 20 contactos por página, ordenados por apellidos y nombres.
- Al reemplazar una foto, la anterior se conserva, porque forma parte del historial del contacto, hasta que un
  administrador la borre (FR-056).
- La foto de un contacto eliminado solo la ven los administradores.

**Riesgo conocido**

- El aviso de FR-005 confirma que una contraseña es correcta aunque la cuenta esté bloqueada. Quien siga
  probando contraseñas tras el bloqueo podría descubrirla y usarla cuando se desbloquee la cuenta. Al
  desbloquear una cuenta por intentos ajenos, conviene cambiar también su contraseña.
