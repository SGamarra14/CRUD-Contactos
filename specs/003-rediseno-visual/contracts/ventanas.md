# Contrato: ventanas

Cómo se comunican el navegador y las vistas cuando una pantalla se abre en una ventana.

## Petición

| Elemento | Valor |
|----------|-------|
| Abrir | Enlace normal con `href`, `hx-boost="true"` y destino `#ventana-contenido` |
| Enviar | `<form method="post" action="{{ request.path }}">`; sin `action` se enviaría a la página de atrás. Con foto, su `enctype`. La ventana aplica `hx-boost` a todo lo que contiene |
| `HX-Request: true` | Lo envía HTMX. Es lo único que distingue una ventana de una página |
| `X-CSRFToken` | En `hx-headers` de la ventana. El formulario lleva además su campo oculto |

## Respuesta con `HX-Request`

| Caso | Código | Contenido |
|------|--------|-----------|
| Abrir | 200 | Encabezado, cuerpo y botones de la ventana; sin `<html>` |
| Datos inválidos | 422 | El mismo formulario, con cada error junto a su campo y lo escrito, sin contraseñas |
| Guardado | 204 | Vacío, con `HX-Trigger` |
| Guardado, y sigue otra pantalla (permisos de un usuario nuevo) | 204 | Vacío, con `HX-Trigger` sin `ventana-cerrar`, y `HX-Location` con la dirección que se carga en la misma ventana |
| Debe cambiar toda la página | 204 | Vacío, con `HX-Redirect`. El aviso se muestra en la página de destino |
| Sin sesión | 204 | `HX-Redirect: /entrar/?next=<página donde estaba>` |
| Contacto eliminado mientras tanto | 204 | `HX-Trigger`: cierra, refresca y avisa con un error |
| Sin permiso, inexistente, CSRF o error del sistema | 403, 404, 500 | Se ignora el contenido y aparece un aviso de error |

Sin `HX-Request`: página completa con 200, también con errores, y redirección 302 al guardar, como hasta ahora.

Toda respuesta lleva `Vary: HX-Request`.

## Eventos de `HX-Trigger`

| Evento | Datos | Efecto |
|--------|-------|--------|
| `ventana-cerrar` | — | Cierra sin preguntar por cambios sin guardar |
| `vista-cambiada` | — | Se vuelve a pedir la dirección actual, con su página y sus filtros, y se reemplaza `#vista` |
| `aviso` | `texto`, `nivel` (`success` o `danger`) | Muestra un aviso. El texto se inserta como texto, nunca como HTML |

El JSON se envía en ASCII, con las tildes escapadas, para que ningún servidor intermedio altere la cabecera.

## Enlaces dentro de una ventana

| Enlace | Efecto |
|--------|--------|
| Sin marcar, como "Editar" en la ficha | Abre en la misma ventana |
| `hx-boost="false"`, como "Historial" | Cambia de página |
| `data-cancelar` | Cierra la ventana. Como página, vuelve a su `href` |

## Configuración de HTMX

`historyEnabled: false`, `allowEval: false`, `includeIndicatorStyles: false`, y `responseHandling` para mostrar 2xx y 422
e ignorar el resto. Los motivos están en [research.md](../research.md), R27.
