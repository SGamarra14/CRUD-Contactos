# Research: Permisos por tipo de contacto

La numeración continúa la de la [001](../001-gestor-contactos/research.md), que termina en R15.

## R16. Dónde se guardan los permisos

- **Decisión**: 8 permisos en `Contacto.Meta.permissions`, asignados con `usuario.user_permissions`. Se desactivan los
  cuatro que Django crea por defecto (`default_permissions = ()`), porque no distinguen el tipo.
- **Por qué**: el framework ya trae la tabla, la asignación, la comprobación y la caché (principio V).
- **Cuentas existentes** (FR-065): no hace falta migrar datos. El sistema nunca usó estos permisos; en la base de
  desarrollo hay 0 asignados, 0 grupos y 0 superusuarios.
- **Grupos**: no se usan. Siguen sin pantalla, como en la 001, y la asignación es por persona (FR-059).
- **Restos**: en bases ya creadas quedan las filas `add_contacto`, `change_contacto`, `delete_contacto` y
  `view_contacto`. Nada las consulta ni las ofrece, así que no se borran.
- **Descartado**: 8 columnas booleanas en `Usuario` (permitirían un `CHECK` para exigir *ver*, pero repiten lo que
  Django ya ofrece); un modelo propio `Permiso`; librerías de permisos por objeto, como django-guardian.

## R17. Una sola función decide

- **Decisión**: `puede(usuario, accion, tipo)` en `contactos/permisos.py`. Un administrador activo puede todo; un
  usuario necesita *ver* ese tipo y, además, el permiso de la acción.
- **Administradores por su rol**: `puede` consulta `is_staff`, el rol de la 001. `is_superuser` sería una segunda marca
  del mismo dato, que habría que mantener igual en cada cambio de rol y en las cuentas ya creadas.
- **En las plantillas** no se usa `perms.contactos.…`: ignoraría el rol de administrador y sería otro lugar que decide.
  Las vistas entregan las acciones permitidas, calculadas con `puede`.

## R18. Una acción exige también *ver*

- **Decisión**: `asignar_permisos` rechaza la matriz completa si falta *ver* (FR-062). Además, `puede` exige *ver* en
  toda acción: aunque una combinación inválida llegara a la base de datos por otra vía, no concedería nada.
- **En la pantalla** (FR-080), `permisos.js` marca *ver* al marcar una acción y desmarca las acciones al desmarcar *ver*.
  Es solo una ayuda: si falla, el servidor rechaza la combinación y conserva lo marcado.
- **Descartado: que el servidor añada *ver* por su cuenta.** Si alguien quitara *ver* y olvidara una acción marcada, el
  servidor le devolvería el acceso que quería retirar.
- **Base de datos**: cada permiso es una fila de una tabla de Django. La regla compara varias filas, y un `CHECK` solo
  ve una.
- **Descartado**: un trigger diferido sobre la tabla de Django. Tendría que traducir identificadores de permisos a sus
  nombres y dependería de una tabla interna del framework, para impedir algo que ya no tiene efecto.

## R19. Toda lectura pasa por un selector

- **Decisión**: `contactos/selectores.py` reúne las consultas, y todas reciben el usuario. `views.py` no importa
  `Contacto`, y una prueba lo comprueba.
- **Por qué**: si cada vista filtrara por su cuenta, bastaría olvidarlo una vez para filtrar datos. Sin el modelo a mano,
  el olvido no es posible.
- **Servicios**: reservan la fila a partir del selector, con `select_for_update`. Un contacto que la persona no puede ver
  es, para el servicio, un contacto que no existe.
- **Foto**: usa `accesibles`, igual que la ficha.
- **404 o 403**: lo decide la vista según lo que obtiene. Si el selector no devuelve el contacto, 404; si lo devuelve,
  pero `puede` niega la acción, 403. En las rutas solo de administradores que llevan un contacto se sigue el mismo
  orden, para que un 403 no confirme que existe.
- **Contacto eliminado durante la edición** (001): se mantiene el aviso "ya no está disponible", pero solo si la persona
  puede ver ese tipo. En otro caso recibe 404.
- **Descartado**: filtrar en un *manager* (no conoce al usuario de la petición); un middleware que lo guarde en una
  variable global (oculta de dónde sale el filtro y complica los comandos y las pruebas).

## R20. El tipo en la dirección

- **Decisión**: `/contactos/cliente/` y `/contactos/proveedor/`, con un conversor de rutas que solo acepta esos dos
  valores. Cualquier otro responde 404 sin código adicional.
- **`/contactos/`**: lleva al primer tablero visible; sin ninguno, muestra el mensaje de FR-071. Es también el destino al
  iniciar sesión.
- **La ficha** sigue en `/contactos/<id>/`: el id ya identifica al contacto, y su tipo se obtiene de él.
- **Búsqueda**: sigue en la sesión (R7), con una clave por tablero, para que una no se aplique al otro.
- **Eliminados**: una sola lista para administradores, con una columna que indica el tipo.

## R21. El tipo no cambia

- **Decisión**, en tres niveles:
  1. `ContactoForm` no tiene el campo `tipo`. Si la petición trae uno distinto al del tablero o al del contacto, el
     formulario la rechaza completa (FR-074). Ignorarlo guardaría el resto y haría creer que el tipo cambió.
  2. `editar_contacto` no recibe el tipo.
  3. Un trigger rechaza cualquier `UPDATE` que cambie `contactos_contacto.tipo`. Un `CHECK` no sirve, porque no conoce el
     valor anterior.
- **Comprobado**: guardar el contacto sin tocar el tipo funciona; cambiarlo con `update()` se rechaza.

## R22. Vigencia de los permisos

- **Decisión**: no invalidar nada. Django guarda los permisos en el objeto `usuario`, y el middleware de autenticación
  carga uno nuevo en cada petición. Un permiso retirado deja de valer en la siguiente (FR-063).
- **Cuidado en los servicios**: `asignar_permisos` lee los permisos actuales de la tabla, con la cuenta reservada, y no
  de la caché. Así, "antes" es correcto aunque dos administradores guarden a la vez.
- **Cuidado en las pruebas**: después de cambiar los permisos hay que volver a cargar la cuenta; `refresh_from_db` no
  borra esa caché.

## R23. Qué pasa con `/admin/`

> → 003: las auditorías tienen ahora su propia pantalla, y el menú la enlaza. `/admin/` las conserva como panel técnico
> ([R33](../003-rediseno-visual/research.md)).

- **Decisión**: se retira la gestión de cuentas (`CuentaAdmin`), que pasa a pantallas propias en `/usuarios/`. El admin
  queda solo para consultar las tres auditorías, en solo lectura y solo para administradores.
- **Por qué**: FR-082 pide un único lugar para gestionar cuentas. Para las auditorías, el admin ya ofrece listado,
  filtros y paginación; rehacerlo no añade nada (principio V). El menú lo enlaza como "Auditoría".
- **Lógica que se mueve**: cerrar la sesión propia tras cambiar los datos o la contraseña de uno mismo, hoy en
  `CuentaAdmin`, pasa a `cuentas/views.py`. Los servicios no cambian.
- **Descartado**: quitar el admin por completo (obliga a construir tres pantallas más); conservar ambos (dos caminos
  para lo mismo).

## R24. Registro de permisos

- **Decisión**: un modelo `AuditoriaPermisos`, separado de `AuditoriaCuenta`, con las listas completas antes y después.
  Reutiliza la función del trigger que ya impide modificar las otras auditorías (R11).
- **Listas de texto** (`ArrayField`), no referencias a la tabla de permisos: el registro debe leerse igual aunque esa
  tabla cambie. La base de datos comprueba que los nombres existan y que el antes y el después sean distintos.
- **Cambio de rol**: dar el rol de administrador retira los permisos asignados (FR-064). Se registran el cambio de rol en
  `AuditoriaCuenta` y, si tenía permisos, su retiro en `AuditoriaPermisos`, todo en la misma transacción.
- **Descartado**: usar `datos_antes` y `datos_despues` de `AuditoriaCuenta` (mezcla dos formatos en las mismas columnas);
  una fila por permiso (no muestra el conjunto antes y después).
