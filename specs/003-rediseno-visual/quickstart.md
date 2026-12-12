# Quickstart: Rediseño visual corporativo

Cómo comprobar que la función cumple la especificación. Para levantar el sistema, seguir el [README](../../README.md).

## Preparación

```powershell
python manage.py test
python manage.py runserver
```

No hay migraciones ni paquetes nuevos. Hace falta internet para cargar Tabler, HTMX y la fuente.

**Esperado**: todas las pruebas pasan. Las que ya existían solo cambian en lo que enumera el [plan](plan.md), en el
apartado de excepciones. Las respuestas exactas están en [contracts/rutas.md](contracts/rutas.md) y
[contracts/ventanas.md](contracts/ventanas.md).

## Validación manual

Como administrador, salvo que se indique otra cosa.

| # | Pasos | Esperado |
|---|-------|----------|
| 1 | Entrar con una contraseña incorrecta | El mensaje genérico aparece en la tarjeta y el correo sigue escrito |
| 2 | Entrar bien y mirar el menú | Clientes, Proveedores, Usuarios y Auditoría, con la sección activa resaltada; al pie, avatar, nombre y rol |
| 3 | Crear un cliente con un DNI de 7 dígitos, `987 654 321` marcado como fijo y una foto | La ventana sigue abierta, con un error junto a cada campo y la foto elegida |
| 4 | Corregir y guardar | Se cierra, el cliente aparece y se lee "Cliente guardado" |
| 5 | Editarlo con el prefijo de España: `999 888 777`, móvil; luego `912 345 678`, fijo | El primero se rechaza; el segundo se acepta |
| 6 | Agregar `212 555 2368` con el prefijo de Estados Unidos | Se acepta como móvil o como fijo |
| 7 | Editar, cambiar el nombre y pulsar Escape | Pide confirmación antes de descartar |
| 8 | Ver el contacto | Foto grande, enlaces para llamar y escribir, tipo y fechas |
| 9 | Abrir `/contactos/<id>/editar/` en otra pestaña | El mismo formulario, como página completa |
| 10 | Eliminarlo | La ventana muestra su nombre; después, el foco queda en la página |
| 11 | Crear una cuenta en Usuarios | Al guardar se abren sus permisos; activar *agregar* activa *ver* |
| 12 | Buscarla por parte de su correo y filtrar por estado | Aparece; el correo no figura en la dirección |
| 13 | Bloquearla | La ventana explica que se cerrarán sus sesiones |
| 14 | En las tres pestañas de Auditoría, filtrar por hoy, por persona y por acción; abrir una edición | Antes y después lado a lado, con los cambios resaltados |
| 15 | Entrar con una cuenta que solo puede ver clientes, y con otra sin permisos | Nada de proveedores ni botones de acción; mensaje de "sin tableros" |
| 16 | Con una ventana abierta, cerrar la sesión en otra pestaña y guardar | La página entera va al inicio de sesión |
| 17 | Abrir `/contactos/999999/` | 404 con el diseño del sistema |
| 18 | Abrir el panel técnico, al pie del menú | Mismo nombre, logo y colores |

Repetir además:

- Los pasos 3, 10 y 11 solo con el teclado.
- Los pasos 2, 3 y 14 a 360 px de ancho: solo las tablas se desplazan hacia los lados.
- Los pasos 3 y 10 sin JavaScript, desactivado en el navegador: funcionan como páginas completas.
