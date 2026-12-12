# Contrato: rutas

Toda ruta exige sesión salvo `/entrar/`. Sin sesión se redirige a `/entrar/?next=…`
(sin `next` si la petición era un POST). Todo POST exige CSRF.
Ninguna URL contiene documentos, teléfonos, correos ni texto buscado; solo identificadores internos.

**Permiso**: *pública*, *sesión* (cualquier cuenta activa) o *admin* (`is_staff`; si no, 403).

## Cuentas

| Método | Ruta | Permiso | Resultado |
|--------|------|---------|-----------|
| GET | `/entrar/` | pública | Formulario; si ya hay sesión, redirige al listado |
| POST | `/entrar/` | pública | Correcto: redirige a `next` (solo rutas propias) o al listado. Fallo: mensaje genérico o de cuenta bloqueada |
| POST | `/salir/` | sesión | Cierra la sesión actual y redirige a `/entrar/`. GET responde 405 |

| Caso al entrar | Mensaje |
|----------------|---------|
| Correo inexistente, contraseña incorrecta o cuenta inactiva | "Correo o contraseña incorrectos." |
| Cuenta bloqueada con la contraseña correcta | "Cuenta bloqueada, contacta al administrador." |

## Contactos

| Método | Ruta | Permiso | Resultado |
|--------|------|---------|-----------|
| GET | `/` | sesión | Redirige a `/contactos/` |
| GET | `/contactos/?pagina=N` | sesión | Listado de 20 en 20, con la búsqueda guardada en la sesión |
| POST | `/contactos/buscar/` | sesión | Guarda el texto (`texto`; vacío = limpiar) y redirige al listado |
| GET, POST | `/contactos/nuevo/` | sesión | Formulario; crea y redirige a la ficha |
| POST | `/contactos/comprobar-documento/` | sesión | Fragmento HTML con el impedimento o la advertencia, o vacío |
| GET | `/contactos/<id>/` | sesión | Ficha; 404 si está eliminado |
| GET, POST | `/contactos/<id>/editar/` | sesión | Formulario; 403 si un usuario normal envía otro documento |
| GET, POST | `/contactos/<id>/eliminar/` | admin | Confirmación; eliminación lógica |
| GET | `/contactos/<id>/foto/` | sesión | Imagen con su tipo guardado; de un eliminado, solo admin (otros: 404) |
| GET | `/contactos/<id>/historial/` | admin | Auditoría del contacto, también si está eliminado |
| GET | `/contactos/<id>/fotos/<uuid>/` | admin | Una foto actual o anterior; 404 si no es del historial de ese contacto |
| GET, POST | `/contactos/<id>/fotos/<uuid>/borrar/` | admin | Confirmación; borra el archivo de una foto ya reemplazada |
| GET | `/contactos/eliminados/` | admin | Listado de eliminados |
| GET, POST | `/contactos/<id>/restaurar/` | admin | Confirmación, con el impedimento o la advertencia si el documento se repite |

### `POST /contactos/comprobar-documento/`

- **Entrada**: `tipo` de contacto, `tipo_documento`, `numero_documento` y, al editar, `contacto` (su id).
- **Salida**: 200 con HTML. Está vacío si no hay coincidencias o el documento no es válido. Si las hay, muestra
  el nombre de cada contacto, un enlace a su ficha en otra pestaña y, salvo que alguno sea del mismo tipo con el
  mismo documento, la casilla `confirmar_repetido`.

### Confirmación de documento repetido

`confirmar_repetido` vale `<tipo_documento>:<numero_documento>`, por ejemplo `dni:12345678`. Si hay coincidencias
de otro tipo y falta, o no corresponde al documento enviado, el servidor no guarda: responde 200 con el formulario y la
advertencia. Si el documento es de un contacto del mismo tipo, no guarda aunque se confirme.

### Errores al guardar

Responde 200 con el formulario, los errores en español junto a cada campo y los textos conservados. Si se había
elegido una foto, avisa que hay que volver a seleccionarla.

Si otra persona eliminó el contacto durante la edición, no guarda y avisa que ya no está disponible.

## Administración (`/admin/`)

| Ruta | Permiso | Resultado |
|------|---------|-----------|
| `/admin/login/` | – | Redirige a `/entrar/`; con sesión sin ser admin, 403 |
| `/admin/password_change/` | – | Deshabilitada |
| `/admin/cuentas/usuario/` | admin | Listado con filtros por estado y rol, sin buscador. Acciones: bloquear, desbloquear, desactivar, reactivar |
| `/admin/cuentas/usuario/add/` | admin | Alta: correo, nombre, rol y contraseña |
| `/admin/cuentas/usuario/<id>/change/` | admin | Se pueden cambiar el correo, los nombres, los apellidos y el rol. Cambiar el correo o el nombre cierra las sesiones de la cuenta |
| `/admin/cuentas/usuario/<id>/password/` | admin | Cambia la contraseña; si es la propia, cierra la sesión |
| `/admin/cuentas/auditoriacuenta/` | admin | Solo lectura |
| `/admin/contactos/auditoriacontacto/` | admin | Solo lectura |

No existen rutas para borrar cuentas ni para editar o borrar auditoría.
