# Data Model: Gestor de contactos

Cada tabla indica qué impone la base de datos (**BD**) y qué comprueba solo el servidor (**Servidor**). Las
expresiones regulares usan `[0-9]` para aceptar únicamente dígitos comunes.

```text
Usuario 1 ──── * AuditoriaCuenta
Usuario 1 ──── * Contacto (created_by, updated_by)
Usuario 1 ──── * AuditoriaContacto * ──── 1 Contacto
Contacto 1 ──── 1..* Telefono
Contacto 1 ──── 1..* Correo
```

## Usuario (`cuentas`)

Extiende `AbstractUser`, sin `username`. `AUTH_USER_MODEL = "cuentas.Usuario"` desde la primera migración.

| Campo | Tipo | Reglas |
|-------|------|--------|
| email | EmailField | Único; siempre en minúsculas. Es el `USERNAME_FIELD` |
| first_name, last_name | De `AbstractUser` | |
| password | De `AbstractUser` | Argon2; mínimo 10 caracteres y no común (Servidor) |
| is_staff | Boolean | `True` = administrador |
| estado | CharField | `activo`, `bloqueado`, `inactivo`; por defecto `activo` |
| is_active | Boolean | Siempre igual a `estado == "activo"` |
| intentos_fallidos | PositiveSmallInteger | Por defecto 0 |
| bloqueado_at | DateTime, nulo | |
| password_cambiado_at | DateTime | |
| password_cambiado_por | FK a Usuario, nulo, PROTECT | Nulo si se creó por consola |

**BD**

- `UNIQUE (email)` y `CHECK (email = lower(email))`: juntos impiden duplicados que solo difieran en mayúsculas.
- `CHECK` de valores de `estado`.
- `CHECK`: `is_active` es verdadero si y solo si `estado` es `activo`.
- `CHECK`: `bloqueado_at` tiene valor si y solo si `estado` es `bloqueado`.

### Transiciones de estado

| Desde | Acción | Hacia | Efectos |
|-------|--------|-------|---------|
| activo | Quinto intento fallido consecutivo | bloqueado | Cierra sesiones; se aplica también al último administrador |
| activo | Bloquear (administrador) | bloqueado | Cierra sesiones; prohibido con el último administrador activo |
| bloqueado | Desbloquear (administrador o consola) | activo | Contador a 0 |
| activo, bloqueado | Desactivar | inactivo | Cierra sesiones; prohibido con el último administrador activo |
| inactivo | Reactivar | activo | Contador a 0 |

Cualquier otra transición se rechaza. Los intentos fallidos sobre una cuenta bloqueada o inactiva no cambian su
estado ni su contador.

## AuditoriaCuenta (`cuentas`)

| Campo | Tipo | Reglas |
|-------|------|--------|
| cuenta | FK a Usuario, PROTECT | Cuenta afectada |
| actor | FK a Usuario, nulo, PROTECT | Quien hizo la acción |
| origen | CharField | `web`, `consola`, `sistema` (bloqueo automático) |
| accion | CharField | `crear`, `editar`, `bloquear`, `desbloquear`, `desactivar`, `reactivar`, `dar_admin`, `quitar_admin`, `cambiar_contrasena` |
| datos_antes, datos_despues | JSON, nulos | Correo, nombres y apellidos; solo con la acción `editar` |
| ip | GenericIPAddress, nulo | |
| created_at | DateTime | Automático |

**BD**

- `CHECK` de valores de `origen` y `accion`.
- `CHECK`: `datos_antes` y `datos_despues` tienen valor si y solo si `accion` es `editar`.
- `CHECK`: `actor` es obligatorio si `origen` es `web`.
- `CHECK`: `ip` es obligatoria salvo que `origen` sea `consola`.
- Trigger que rechaza `UPDATE` y `DELETE`.

Nunca contiene contraseñas, ni siquiera cifradas.

## Contacto (`contactos`)

| Campo | Tipo | Reglas |
|-------|------|--------|
| nombres, apellidos | CharField(100) | Obligatorios; letras, espacios, apóstrofo y guion, con al menos una letra (Servidor) |
| tipo | CharField | `cliente`, `proveedor`, `ambos` |
| tipo_documento | CharField | `dni`, `ce`, `pasaporte`, `ruc` |
| numero_documento | CharField(12) | Texto, para conservar los ceros iniciales |
| razon_social | CharField(200) | Vacía salvo con RUC |
| foto | ImageField | Obligatoria; nombre UUID generado por el servidor |
| foto_mime | CharField | `image/jpeg`, `image/png`, `image/webp` |
| foto_bytes | PositiveInteger | Entre 1 y 2 097 152 |
| created_by, updated_by | FK a Usuario, PROTECT | |
| created_at, updated_at | DateTime | Automáticos |
| deleted_at | DateTime, nulo | Con valor = eliminado |

**BD**

- `CHECK`: `nombres`, `apellidos` y `foto` no están vacíos.
- `CHECK` de valores de `tipo` y `foto_mime`, y rango de `foto_bytes`.
- `CHECK` de formato del documento:

  | tipo_documento | numero_documento |
  |----------------|------------------|
  | `dni` | 8 dígitos: `^[0-9]{8}$` |
  | `ce` | 9 dígitos: `^[0-9]{9}$` |
  | `pasaporte` | 5 a 12 letras mayúsculas y números: `^[A-Z0-9]{5,12}$` |
  | `ruc` | Prefijo 10, 15, 16, 17 o 20, seguido de 9 dígitos |

- `CHECK`: `ruc` solo si `tipo` es `proveedor`.
- `CHECK`: `razon_social` tiene texto si y solo si `tipo_documento` es `ruc`.
- Dos `UNIQUE (tipo_documento, numero_documento)` parciales, solo entre contactos no eliminados (FR-057):

  | Restricción | Se aplica a |
  |-------------|-------------|
  | `contacto_documento_unico_cliente` | `cliente` y `ambos` |
  | `contacto_documento_unico_proveedor` | `proveedor` y `ambos` |

  La migración que las crea falla si ya hay repetidos del mismo tipo: hay que corregirlos antes.
- Índice `(tipo_documento, numero_documento)` para buscar el documento en cualquier tipo de contacto.
- Índice `(apellidos, nombres, id)` para el orden del listado.

**Servidor**

- Dígito verificador del RUC.
- Documento repetido en otro tipo: exige confirmación al crear, al cambiar el documento o el tipo y al restaurar.
- Solo un administrador cambia `tipo_documento` o `numero_documento`, elimina y restaura.
- Al menos un teléfono y un correo. Un `CHECK` no puede mirar otras tablas, así que lo garantiza el servicio
  dentro de la transacción.
- Al cambiar de RUC a otro documento, `razon_social` se vacía; el valor anterior queda en la auditoría.

**Managers**

- `objects`, por defecto: solo contactos no eliminados.
- `todos`: incluye los eliminados; se usa en el historial y la restauración.

## Telefono (`contactos`)

| Campo | Tipo | Reglas |
|-------|------|--------|
| contacto | FK a Contacto, CASCADE | |
| numero | CharField(16) | E.164 |
| pais | CharField(2) | Código ISO, obtenido del número |
| tipo | CharField | `movil`, `fijo`; lo indica la persona |

**BD**: `UNIQUE (contacto, numero)`; `CHECK` de número `^\+[1-9][0-9]{6,14}$`, de país `^[A-Z]{2}$` y de `tipo`.

**Servidor**: número válido en el plan de su país, sin anexo.

## Correo (`contactos`)

| Campo | Tipo | Reglas |
|-------|------|--------|
| contacto | FK a Contacto, CASCADE | |
| email | EmailField | En minúsculas |

**BD**: `UNIQUE (contacto, lower(email))` y `CHECK (email = lower(email))`.

`CASCADE` no llega a ejecutarse desde el sistema, porque los contactos nunca se borran físicamente. Al quitar un
teléfono o correo de una ficha sí se borra su fila, y el valor queda en la auditoría.

## AuditoriaContacto (`contactos`)

| Campo | Tipo | Reglas |
|-------|------|--------|
| contacto | FK a Contacto, PROTECT | |
| usuario | FK a Usuario, PROTECT | |
| accion | CharField | `crear`, `editar`, `eliminar`, `restaurar`, `borrar_foto` |
| datos_antes | JSONField, nulo | Nulo solo al crear |
| datos_despues | JSONField | |
| foto_borrada | CharField | Ruta del archivo; solo con la acción `borrar_foto` |
| ip | GenericIPAddress | |
| created_at | DateTime | Automático |

**BD**

- `CHECK` de valores de `accion`.
- `CHECK`: `datos_antes` es nulo si y solo si `accion` es `crear`.
- `CHECK`: `foto_borrada` tiene valor si y solo si `accion` es `borrar_foto`.
- Índice `(contacto, created_at)` para el historial.
- Trigger que rechaza `UPDATE` y `DELETE`.

### Contenido de `datos_antes` y `datos_despues`

```json
{
  "nombres": "Rosa",
  "apellidos": "Quispe",
  "tipo": "proveedor",
  "tipo_documento": "ruc",
  "numero_documento": "20123456786",
  "razon_social": "Servicios 3 Hermanos S.A.C.",
  "foto": "contactos/0b0e6c1e-5d0a-4c53-9f0e-2f6f0c7a9d11.jpg",
  "foto_mime": "image/jpeg",
  "foto_bytes": 184320,
  "deleted_at": null,
  "telefonos": [{"numero": "+51987654321", "pais": "PE", "tipo": "movil"}],
  "correos": ["rosa@example.com"]
}
```

## Transacciones y bloqueos

| Operación | Dentro de la misma transacción |
|-----------|--------------------------------|
| Crear contacto | Contacto, teléfonos, correos y auditoría |
| Editar, eliminar o restaurar | Bloqueo de la fila del contacto, cambios y auditoría |
| Intento de inicio de sesión | Bloqueo de la fila de la cuenta y contador; al quinto fallo, también cambio de estado, cierre de sesiones y auditoría |
| Bloquear o desactivar una cuenta | Bloqueo de las filas de administradores activos, comprobación, cambio, cierre de sesiones y auditoría |
| Quitar el rol de administrador | Lo mismo, sin cerrar sesiones |
| Otros cambios de cuenta | Cambio y auditoría; al cambiar la contraseña, el correo o el nombre, también cierre de sesiones |
