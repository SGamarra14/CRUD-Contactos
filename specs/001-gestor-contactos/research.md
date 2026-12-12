# Research: Gestor de contactos

Decisiones técnicas del plan. Lo marcado como **comprobado** se verificó el 2026-12-11 con Django 5.2.20 y
phonenumbers 9.0.45.

## R1. Stack

- **Decisión**: Django 5.2 LTS, PostgreSQL 16+, plantillas de Django y Bootstrap 5 local.
- **Por qué**: Django trae sesiones, CSRF, hash de contraseñas, formularios y admin, que cubren casi todo lo
  pedido. La versión LTS recibe correcciones de seguridad por más tiempo que las intermedias.
- **Descartado**: Django 6.x (más reciente, pero no LTS); SQLite en desarrollo (no impone las mismas
  restricciones ni tiene `unaccent`); una SPA con API (dos aplicaciones para un problema que no lo pide).

Dependencias, todas aprobadas en el plan:

| Paquete | Para qué |
|---------|----------|
| django-environ | Leer el entorno y `DATABASE_URL` |
| psycopg[binary] | Conectar con PostgreSQL; la variante binaria evita compilar en Windows |
| Pillow | Comprobar el contenido real de las fotos |
| phonenumbers | Planes de numeración de todos los países |
| argon2-cffi | Permitir que Django use Argon2 |

## R2. Documento de identidad

- **Decisión**: campos `tipo_documento` y `numero_documento`, más `razon_social` obligatoria solo con RUC.
- **Por qué**: FR-011, FR-050 y FR-052 aceptan cuatro documentos. Reemplaza el campo `dni` del planteamiento
  inicial.
- **Dígito verificador del RUC**: se multiplican los 10 primeros dígitos por 5, 4, 3, 2, 7, 6, 5, 4, 3, 2; con
  la suma `s`, el dígito es `(11 - s % 11) % 10`. Se valida en el servidor; la base de datos comprueba longitud
  y prefijo.
- **Descartado**: una tabla de documentos por contacto, porque cada contacto tiene uno solo.

## R3. Documento repetido

- **Decisión**: dos restricciones únicas parciales, una para clientes y otra para proveedores, que incluyen a los
  contactos de tipo ambos (FR-057). El servicio comprueba antes lo mismo para explicar quién tiene el documento.
- **Entre un cliente y un proveedor** (FR-012), el servicio exige confirmación. La casilla lleva como valor el
  documento confirmado (por ejemplo, `dni:12345678`), y el servidor comprueba que coincida con el enviado. Así,
  confirmar un documento y luego cambiarlo no vale como confirmación del nuevo.
- **DNI y RUC 10 (FR-053)**, solo entre proveedores: de un DNI se calcula su único RUC posible (`10` + DNI + verificador), y de un RUC
  10 se extrae el DNI. La búsqueda compara valores exactos y puede usar el índice.
- **Concurrencia**: la comprobación toma primero un turno con `pg_advisory_xact_lock`, que PostgreSQL libera al
  terminar la transacción. Quien guarda a la vez espera unos milisegundos y ya ve el contacto del otro.
- **Descartado**: una sola restricción que incluya `tipo` (permitiría un cliente y un "ambos" con el mismo
  documento); depender solo de las restricciones (el segundo guardado simultáneo mostraría un error, y no cubren
  la advertencia entre tipos).
- **Historia**: hasta el 2026-12-12 el documento podía repetirse siempre tras confirmar, sin restricción única.

## R4. Advertencia al llenar el formulario

- **Decisión**: `documento.js`, sin librerías, envía el tipo de contacto y el tipo y número de documento por POST con CSRF cuando cambian. La vista
  devuelve un fragmento de HTML que se inserta bajo el campo.
- **Por qué**: avisa antes de guardar, sin poner el documento en la URL. Si el script falla, el servidor
  muestra la advertencia al guardar.
- **Descartado**: HTMX (una dependencia para un solo uso); respuesta JSON (obligaría a construir HTML en
  JavaScript); comprobar solo al guardar (obliga a elegir la foto otra vez).

## R5. Teléfonos

- **Decisión**: `phonenumbers.parse(texto, "PE")`, luego `is_valid_number`, y guardar en E.164 con el país de
  `region_code_for_number`.
- **Comprobado**: `987 654 321`, `+51987654321` y `0051987654321` dan `+51987654321`; `123456789` y
  `+34 12345678` se rechazan; `01 4567890` da `+5114567890`.
- **Casos especiales**, también comprobados:
  - `987654321 anexo 12` se considera válido, pero E.164 descarta el anexo. Se rechaza con un mensaje, para no
    perder el dato en silencio.
  - `+800…` es válido, pero no pertenece a ningún país (región `001`). Se rechaza.
- **Al editar**: el servicio compara el conjunto de números anterior con el nuevo; borra, crea o actualiza lo
  que cambió. Así, intercambiar dos números no choca con la restricción única.
- **Descartado**: expresiones regulares propias, porque FR-015 pide validar el plan de cada país.

## R6. Búsqueda

- **Decisión**: `unaccent__icontains` sobre nombre completo (`nombres` + espacio + `apellidos`), razón social y
  correo; `contains` sobre documento y teléfono. Teléfonos y correos se consultan con `Exists`.
- **Por qué**: ignora tildes en el texto guardado y en el buscado. El nombre completo permite buscar
  `rosa quispe`; los nombres se repiten al final para encontrar también `quispe rosa`, el orden del listado.
  `Exists` evita contactos repetidos en los resultados.
- **Teléfonos**: se quitan espacios, guiones, puntos y paréntesis del texto antes de comparar. Si el
  texto es un número completo, se busca además en el formato en que se guarda: `01 456 7890` está como
  `+5114567890` y no coincidiría como fragmento.
- **Extensión**: la migración la crea con `UnaccentExtension`. El usuario de la base de datos necesita permiso
  para crear extensiones en ella; el dueño de la base lo tiene.
- **Índices**: un índice normal no sirve para buscar texto en medio de un campo. Por eso no se crean índices
  sobre `nombres` y `apellidos` para buscar, sino uno para ordenar el listado y otro para el documento. Con
  5 000 contactos, recorrer la tabla basta: en el equipo de desarrollo, buscar por cada campo y mostrar el listado
  tarda menos de 0,1 segundos (`contactos/tests/test_rendimiento.py`; SC-006 admite 1 segundo).
- **Si la cantidad creciera mucho**: índices `pg_trgm`. Hoy no se necesitan.
- **Descartado**: búsqueda de texto completo de PostgreSQL (encuentra palabras, no fragmentos).

## R7. Texto buscado fuera de la URL

- **Decisión**: la búsqueda se envía por POST, se guarda en la sesión y se redirige al listado
  (`/contactos/?pagina=2`).
- **Por qué**: FR-030. La redirección evita el aviso de reenvío al recargar o volver atrás.
- **Costo aceptado**: no se puede compartir el enlace de una búsqueda, y las pestañas de una misma sesión
  comparten la última.
- **Admin**: sus listados no tienen buscador, porque usa `?q=`. Las cuentas se filtran por estado y rol.
- **Descartado**: `?q=` (expone datos); repetir el texto en un formulario por cada página (aviso de reenvío).

## R8. Autenticación y bloqueo

- **Decisión**: el formulario llama a `autenticar`, que bloquea la fila de la cuenta (`select_for_update`),
  comprueba la contraseña y actualiza el contador en la misma transacción.
- **Por qué**: dos intentos simultáneos no pueden contar como uno. El servicio **devuelve** el resultado en vez
  de lanzar una excepción dentro de la transacción, que desharía el contador.
- **Correo inexistente**: se calcula un hash igualmente, para que el tiempo de respuesta no revele si existe.
- **Admin**: su página de inicio de sesión no pasaría por este servicio. Un `SitioAdmin` propio la reemplaza por
  una redirección a la nuestra y responde 403 a quien tiene sesión sin ser administrador.
- **Descartado**: django-axes (dependencia nueva para una regla sencilla).

## R9. Sesiones

- **Decisión**: sesiones en base de datos, `SESSION_COOKIE_AGE` de 30 días por defecto y
  `SESSION_SAVE_EVERY_REQUEST=True`.
- **Por qué**: el plazo se renueva con cada uso, así que solo caduca tras 30 días sin usar el sistema. Sin esa
  opción, caducaría aunque se use a diario. Cuesta una escritura por petición, aceptable a esta escala.
- **Cierre por el administrador**: Django deja de aceptar la sesión si cambia la contraseña o `is_active` es
  falso. Además se borran las sesiones; si no, las antiguas volverían a servir al reactivar la cuenta.
- **Cómo se borran**: Django no guarda a quién pertenece cada sesión, así que se recorren las vigentes y se
  decodifican. Con decenas de cuentas el costo es mínimo.
- **Descartado**: un modelo de sesión propio con clave al usuario (más código para el mismo resultado aquí).

## R10. Administración de cuentas con el admin de Django

- **Decisión**: usar el admin, pero todas las operaciones llaman a `cuentas/services.py`.
- **Ajustes necesarios**:
  - `/admin/password_change/` es un "cambiar mi contraseña", que FR-036 excluye. Se deshabilita. Comprobado.
  - Cuando alguien cambia su propia contraseña desde el listado de cuentas, el admin mantiene su sesión abierta
    (`update_session_auth_hash`, comprobado). FR-041 pide cerrarla: se cierra y se vuelve al inicio de sesión.
  - `is_staff` por sí solo no da permisos sobre los modelos. Los `ModelAdmin` conceden acceso a toda cuenta con
    `is_staff`; `is_superuser`, grupos y permisos no se usan ni se muestran.
  - No se puede borrar cuentas; se desactivan. El correo y el nombre se pueden corregir (FR-054); como la
    auditoría muestra el correo actual de la cuenta, al editar guarda también los valores anteriores.
- **Último administrador**: antes de bloquear, desactivar o quitar el rol, el servicio bloquea las filas de los
  administradores activos y los cuenta. Dos peticiones cruzadas se ejecutan una después de la otra.
- **Descartado**: pantallas propias (repetirían lo que ya trae el framework).

## R11. Auditoría de solo inserción

- **Decisión**: dos tablas, `AuditoriaContacto` y `AuditoriaCuenta`, con un trigger de PostgreSQL que rechaza
  `UPDATE` y `DELETE`. El admin las muestra solo en lectura.
- **Por qué**: el trigger cubre cualquier camino, incluida la consola de Django, con una sola regla. `LogEntry`,
  el historial del admin, no guarda la IP ni es inmutable.
- **Descartado**: sobrescribir `save()` y `delete()` (no cubre `QuerySet.update()`); un usuario de base de datos
  sin permisos de edición (complica la instalación).

## R12. Fotos

- **Decisión**: comprobar el tamaño; abrir con Pillow aceptando solo JPEG, PNG y WebP; `verify()`; volver a
  abrir y `load()` para detectar archivos cortados. El nombre es un UUID con la extensión del formato detectado.
- **Extensión original**: se ignora. El formulario usa `FileField` con validador propio, porque el `ImageField`
  de formularios rechaza por extensión.
- **Imágenes desproporcionadas**: se rechazan si Pillow advierte de un número excesivo de píxeles; un archivo
  pequeño podría agotar la memoria.
- **Si falla la transacción**: el archivo ya escrito se borra, porque la base de datos no puede deshacerlo.
- **Al reemplazar**: la foto anterior se conserva y su nombre queda en la auditoría. El historial la muestra.
- **Borrado definitivo**: solo de fotos reemplazadas. Primero se guarda el registro y al final se borra el archivo:
  si falla el registro, no se borra nada; si falla el borrado, la transacción deshace el registro.
- **Entrega**: una vista con sesión responde con el tipo guardado y `Cache-Control: private, no-store`. Las
  fotos de contactos eliminados solo las recibe un administrador.

## R13. Logs sin datos personales

- **Decisión**: un formateador que, ante una excepción, escribe el tipo y las líneas de código, pero no su
  mensaje.
- **Por qué**: cuando PostgreSQL rechaza una fila, su mensaje de error incluye los valores, entre ellos el
  documento. Sin esto, acabarían en el log.
- **Además**: el código propio registra identificadores internos, nunca documentos, teléfonos ni correos.

## R14. IP

- **Decisión**: usar `REMOTE_ADDR`.
- **Por qué**: la cabecera `X-Forwarded-For` la puede falsificar cualquiera. Si se despliega detrás de un proxy,
  habrá que configurarla de forma expresa; el despliegue no forma parte de este alcance.

## R15. Entorno local

- **Decisión**: `docker-compose.yml` solo para PostgreSQL. Como alternativa, una instalación propia de
  PostgreSQL 16+.
- **Puerto**: el contenedor usa el 5433, porque una instalación propia suele ocupar el 5432. Así pueden convivir.
- **Estado del equipo de desarrollo el 2026-12-11**: Python 3.13, PostgreSQL 16 en el puerto 5432 y Docker Desktop.
