# Data Model: Permisos por tipo de contacto

Solo lo que cambia respecto al [modelo de la 001](../001-gestor-contactos/data-model.md).

## Permisos (tablas de Django)

Se declaran en `Contacto.Meta.permissions`; Django los crea al migrar. `default_permissions` queda vacío.

| Código | Permite |
|--------|---------|
| `ver_cliente`, `ver_proveedor` | Ver el tablero, las fichas y las fotos de ese tipo |
| `agregar_cliente`, `agregar_proveedor` | Crear contactos en ese tablero |
| `editar_cliente`, `editar_proveedor` | Editar contactos de ese tipo, salvo el DNI y el tipo |
| `eliminar_cliente`, `eliminar_proveedor` | Eliminar contactos de ese tipo, de forma lógica |

**Asignación**: `Usuario.user_permissions`. La tabla intermedia ya impide repetir un permiso en la misma cuenta (`UNIQUE`)
y asignar uno que no existe (clave foránea).

**Reglas en el servidor**

- Una acción exige *ver* del mismo tipo: lo comprueba la asignación y también `puede` (FR-062, R18).
- Solo un administrador asigna (FR-059). A un administrador no se le asignan (FR-060).
- Una cuenta nueva no tiene ninguno (FR-061). Las existentes tampoco (FR-065).

| Evento | Permisos asignados |
|--------|--------------------|
| Crear la cuenta | Ninguno |
| Guardar la matriz | Los marcados; se reemplaza el conjunto completo |
| Dar el rol de administrador | Se retiran todos |
| Quitar el rol de administrador | Ninguno hasta que se asignen |
| Bloquear, desactivar, desbloquear, reactivar, editar o cambiar la contraseña | Sin cambios |

## AuditoriaPermisos (nueva, app `cuentas`)

| Campo | Tipo | Reglas |
|-------|------|--------|
| `cuenta` | FK a `Usuario` | Obligatorio; `PROTECT` |
| `actor` | FK a `Usuario` | Obligatorio; `PROTECT`. Solo se asignan permisos desde la web |
| `permisos_antes` | lista de texto | Obligatorio; puede estar vacía |
| `permisos_despues` | lista de texto | Obligatorio; puede estar vacía |
| `ip` | IP | Obligatorio |
| `created_at` | fecha y hora | Automático |

**Base de datos**

- `CHECK auditoriapermisos_permisos_validos`: ambas listas contienen solo los 8 códigos.
- `CHECK auditoriapermisos_hay_cambio`: las listas son distintas. Se guardan siempre en el mismo orden: Cliente y
  Proveedor; dentro de cada uno, ver, agregar, editar y eliminar.
- Trigger `auditoriapermisos_solo_insercion`: impide modificar y borrar, con la función de la 001.

## Contacto

Sin columnas nuevas.

| Cambio | Dónde |
|--------|-------|
| `Meta.permissions` y `default_permissions = ()` | Migración `contactos/0009` |
| Trigger `contacto_tipo_fijo`: rechaza un `UPDATE` que cambie `tipo` (FR-074) | Migración `contactos/0010` |

**Sin cambios**: `contacto_dni_unico_por_tipo`, `UNIQUE (tipo, dni)` entre contactos no eliminados, ya cumple FR-076 y
FR-077 desde la migración `contactos/0008`.

## AuditoriaCuenta

Sin cambios. Registra el cambio de rol; si ese cambio retira permisos, se añade un registro en `AuditoriaPermisos` en la
misma transacción.

## Migraciones

| Migración | Contenido | Datos existentes |
|-----------|-----------|------------------|
| `contactos/0009` | Permisos en `Meta` | No los toca |
| `contactos/0010` | Trigger del tipo fijo | No los toca |
| `cuentas/0005` | Tabla `AuditoriaPermisos` | No los toca |
| `cuentas/0006` | Su trigger de solo inserción | No los toca |

Todas se pueden deshacer.
