# Quickstart: Permisos por tipo de contacto

Cómo comprobar que la función cumple la especificación. Para levantar el sistema, seguir el [README](../../README.md).

## Preparación

```powershell
python manage.py migrate
python manage.py test
python manage.py runserver
```

**Esperado**: todas las pruebas pasan. Las rutas y los mensajes exactos están en
[contracts/rutas.md](contracts/rutas.md).

Entrar como administrador y crear un cliente y un proveedor, cada uno con su foto, si todavía no existen. Anotar el
número que aparece en la dirección de cada ficha.

## Validación manual

Conviene usar dos navegadores: uno con el administrador y otro con el usuario de prueba.

| # | Pasos | Esperado |
|---|-------|----------|
| 1 | Admin: en Usuarios, crear una cuenta con rol de usuario | Queda sin permisos y se abre su matriz |
| 2 | Usuario: iniciar sesión | Entra y ve que no tiene tableros asignados |
| 3 | Admin: en la matriz, marcar *agregar* en Cliente; después, desmarcar *ver* | Primero se marca también *ver*, solo en Cliente; después se desmarcan las dos |
| 4 | Admin: marcar solo *ver* en Cliente y guardar | Se guarda |
| 5 | Usuario: recargar, sin volver a entrar | Aparece el tablero Clientes; no hay Proveedores ni botones de agregar, editar o eliminar |
| 6 | Usuario: buscar en Clientes el nombre y el DNI del proveedor | Sin resultados |
| 7 | Usuario: abrir `/contactos/<id del proveedor>/` y `/contactos/<id del proveedor>/foto/` | 404 en ambas, igual que con un número que no existe |
| 8 | Usuario: abrir `/contactos/<id del cliente>/editar/` y `/contactos/cliente/nuevo/` | 403 en ambas |
| 9 | Admin: añadir *agregar* y *editar* en Cliente. Usuario: crear un cliente y editarlo | Funciona; el formulario no permite elegir el tipo |
| 10 | Usuario: abrir el formulario de edición. Admin: quitarle *editar*. Usuario: guardar | 403; el contacto no cambia |
| 11 | Admin: registrar en Proveedores el DNI del cliente; después, otro cliente con ese mismo DNI | El proveedor se guarda; el segundo cliente se rechaza sin decir quién lo tiene |
| 12 | Admin: bloquear, desbloquear, desactivar y reactivar la cuenta de prueba, y cambiarle la contraseña | Todo funciona desde Usuarios; la cuenta conserva sus permisos |
| 13 | Admin: quitarse el rol siendo el único administrador | Se rechaza y se explica el motivo |
| 14 | Admin: dar el rol de administrador a la cuenta de prueba y quitárselo | Queda sin permisos |
| 15 | Admin: abrir Auditoría, cambios de permisos | Cada cambio muestra quién, a quién, cuándo, IP, antes y después |
| 16 | Usuario: abrir `/usuarios/` y `/admin/` | 403 en ambas |

En el paso 7, con `DEBUG=True` la página de error de Django repite la dirección pedida. Es la única diferencia entre las
respuestas; con `DEBUG=False` son idénticas.

Los pasos 1 a 4 sirven para medir SC-015: crear una cuenta y darle permisos en menos de 2 minutos.
