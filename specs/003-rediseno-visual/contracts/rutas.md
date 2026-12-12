# Contrato: rutas

Solo las nuevas y las que cambian respecto a la [001](../../001-gestor-contactos/contracts/rutas.md) y la
[002](../../002-permisos-por-tipo/contracts/rutas.md). Siguen vigentes sus reglas: toda ruta exige sesión salvo
`/entrar/`, todo POST exige CSRF y ninguna URL contiene datos personales. El orden de las comprobaciones de permisos es
el de la 002, también para las peticiones de HTMX.

## Nuevas, solo para administradores

| Método | Ruta | Resultado |
|--------|------|-----------|
| POST | `/usuarios/buscar/` | Guarda el texto en la sesión y vuelve a `/usuarios/`, conservando el estado elegido |
| GET | `/usuarios/<id>/confirmar/<operacion>/` | Explica la consecuencia y pide confirmar. Su formulario envía a `/usuarios/<id>/<operacion>/` |
| GET | `/auditoria/` | Redirige a `/auditoria/contactos/` |
| GET | `/auditoria/<pestana>/` | Registros de `contactos`, `permisos` o `cuentas`, 20 por página. Filtros: `desde`, `hasta`, `usuario`, `accion` |
| GET | `/auditoria/<pestana>/<id>/` | Detalle: antes y después |

- Quien no es administrador recibe 403. Una pestaña, una operación o un id que no existen, 404.
- `/usuarios/<id>/<operacion>/` sigue aceptando solo POST. Por eso la confirmación tiene su propia dirección.

## Cambian

| Ruta | Cambio |
|------|--------|
| `/usuarios/` | Acepta `?estado=activo`, `bloqueado` o `inactivo`; cualquier otro valor se ignora |
| `/contactos/<tipo>/nuevo/`, `/contactos/<id>/editar/` | Cada teléfono acepta además `telefonos-N-pais`; sin él, Perú |

## Se abren como ventana o como página

| Ruta | Al terminar bien en una ventana |
|------|---------------------------------|
| `/contactos/<id>/` | Solo lectura |
| `/contactos/<tipo>/nuevo/`, `/contactos/<id>/editar/` | Cierra, refresca y avisa: "Cliente guardado" |
| `/contactos/<id>/eliminar/`, `/contactos/<id>/restaurar/` | Cierra, refresca y avisa |
| `/usuarios/nuevo/` | Refresca, avisa y abre los permisos de la cuenta nueva, salvo si es administrador |
| `/usuarios/<id>/editar/`, `contrasena/`, `permisos/`, `confirmar/<operacion>/` | Cierra, refresca y avisa |
| `/auditoria/<pestana>/<id>/` | Solo lectura |

El historial de un contacto y el borrado de fotos anteriores siguen siendo páginas completas: son largos y se enlazan
entre sí.

Si el cambio cierra la propia sesión o quita el propio rol, se carga la página entera que corresponde, como hoy.
