# Contrato: rutas

> **→ 003**: las rutas de contactos y de usuarios también se abren como ventanas, los cambios de estado y de rol piden
> confirmar, cada teléfono lleva su país, y la auditoría tiene su propia pantalla. Ver el
> [contrato de la 003](../../003-rediseno-visual/contracts/rutas.md).

Lo que cambia respecto a las [rutas de la 001](../../001-gestor-contactos/contracts/rutas.md). Siguen vigentes sus reglas
generales: toda ruta exige sesión salvo `/entrar/`, todo POST exige CSRF y ninguna URL contiene datos personales.

`<tipo>` es `cliente` o `proveedor`; cualquier otro valor responde 404.

## Orden de las comprobaciones

| Situación | Respuesta |
|-----------|-----------|
| Sin sesión | Redirige a `/entrar/`, exista o no el contacto |
| El contacto no existe, o no se puede ver su tipo | 404, la misma en ambos casos |
| Se puede ver, pero falta el permiso de la acción | 403, sin cambios |
| Ruta solo de administradores sin contacto en la dirección | 403 |

Se aplican igual a GET y a POST.

## Tableros

| Método | Ruta | Permiso | Resultado |
|--------|------|---------|-----------|
| GET | `/` | sesión | Redirige a `/contactos/` |
| GET | `/contactos/` | sesión | Redirige al primer tablero visible; sin ninguno, 200 con "No tienes tableros asignados" |
| GET | `/contactos/<tipo>/?pagina=N` | ver | Tablero, con su propia búsqueda |
| POST | `/contactos/<tipo>/buscar/` | ver | Guarda el texto de ese tablero y vuelve a él |
| GET, POST | `/contactos/<tipo>/nuevo/` | agregar | Formulario; crea un contacto de ese tipo |

## Contactos

| Método | Ruta | Permiso | Resultado |
|--------|------|---------|-----------|
| GET | `/contactos/<id>/` | ver | Ficha, solo con las acciones permitidas |
| GET | `/contactos/<id>/foto/` | ver | Imagen; de un eliminado, solo admin |
| GET, POST | `/contactos/<id>/editar/` | editar | Formulario sin tipo; 403 si un usuario envía otro DNI |
| GET, POST | `/contactos/<id>/eliminar/` | eliminar | Confirmación; eliminación lógica |
| GET | `/contactos/<id>/historial/` | admin | 403 si puede ver el contacto; si no, 404 |
| GET | `/contactos/<id>/fotos/<uuid>/` | admin | Igual |
| GET, POST | `/contactos/<id>/fotos/<uuid>/borrar/` | admin | Igual |
| GET, POST | `/contactos/<id>/restaurar/` | admin | Igual; un contacto eliminado es siempre 404 para un usuario |
| GET | `/contactos/eliminados/` | admin | Eliminados de ambos tipos, con una columna para el tipo |

**Tipo en la petición**: si el POST de `nuevo` o `editar` trae un campo `tipo` distinto al del tablero o al del contacto,
responde 200 con el formulario y "El tipo de un contacto no se puede cambiar.", sin guardar nada.

**Contacto eliminado durante la edición**: si la persona puede ver ese tipo, el POST redirige a su tablero con el aviso de
que ya no está disponible. Si no puede, 404.

**Se retiran** `/contactos/buscar/` y `/contactos/nuevo/`, reemplazadas por las de cada tablero.

## Usuarios

Todas son solo para administradores; a los demás responden 403.

| Método | Ruta | Resultado |
|--------|------|-----------|
| GET | `/usuarios/?pagina=N` | Listado de 20 en 20: nombre, correo, rol, estado y permisos |
| GET, POST | `/usuarios/nuevo/` | Alta: correo, nombre, rol y contraseña. Con rol de usuario, sigue en su matriz |
| GET | `/usuarios/<id>/` | Datos, estado, permisos, acciones disponibles y enlaces a su auditoría |
| GET, POST | `/usuarios/<id>/editar/` | Correo, nombres y apellidos. Cierra sus sesiones |
| GET, POST | `/usuarios/<id>/permisos/` | Matriz de 2 filas y 4 columnas |
| GET, POST | `/usuarios/<id>/contrasena/` | Contraseña nueva, dos veces. Cierra sus sesiones |
| POST | `/usuarios/<id>/bloquear/`, `/desbloquear/`, `/desactivar/`, `/reactivar/` | Cambia el estado y vuelve a la cuenta |
| POST | `/usuarios/<id>/dar-admin/`, `/quitar-admin/` | Cambia el rol. Dar el rol retira los permisos asignados |

- **Rechazos** (último administrador activo, estado que no corresponde): vuelve a la cuenta con el motivo, sin cambios.
- **Matriz**: en la pantalla, marcar una acción marca *ver* de ese tipo, y desmarcar *ver* desmarca sus acciones. Envía una
  lista `permisos` con los códigos marcados. Si falta *ver*, responde 200 con "Para agregar, editar o
  eliminar clientes hay que marcar también ver." y no guarda nada. Un código desconocido también se rechaza.
- **Cuenta de administrador**: `/permisos/` explica que tiene todos los permisos y no muestra la matriz. Un POST se rechaza.
- **Cuenta propia**: si el cambio cierra la sesión actual, redirige a `/entrar/`. Si la persona se quita el rol, redirige a
  `/contactos/`.

## Administración (`/admin/`)

Queda solo para consultar auditorías, en solo lectura y solo para administradores.

| Ruta | Contenido |
|------|-----------|
| `/admin/contactos/auditoriacontacto/` | Cambios de contactos |
| `/admin/cuentas/auditoriacuenta/` | Cambios de cuentas |
| `/admin/cuentas/auditoriapermisos/` | Cambios de permisos: quién, a quién, cuándo, IP, antes y después |

**Se retiran** todas las rutas de `/admin/cuentas/usuario/`.
