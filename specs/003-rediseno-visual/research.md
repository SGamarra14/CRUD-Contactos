# Research: Rediseño visual corporativo

La numeración continúa la de la [002](../002-permisos-por-tipo/research.md), que termina en R24.

## R25. Tabler, HTMX y un CDN

- **Decisión**: Tabler 1.8.2, Tabler Icons 3.57.0 y HTMX 2.0.11, desde jsDelivr; la fuente Inter, desde Google Fonts.
  Reemplazan a Bootstrap local, una decisión de la 001 (R1).
- **Por qué cada una**:
  - *Tabler* es Bootstrap 5 con un diseño de panel ya resuelto: menú lateral, tarjetas, interruptores y ventanas que
    atrapan el foco. Las clases que ya usan las plantillas siguen sirviendo.
  - *Tabler Icons*: iconos del mismo estilo, sin dibujarlos.
  - *HTMX* abre los formularios en ventanas con HTML del servidor, sin escribir una API ni repetir lógica en el navegador.
- **Lo que se pierde con el CDN**: sin internet, o si el CDN falla, las páginas se ven sin estilos. Siguen funcionando,
  porque ninguna depende de HTMX (R27). Además, jsDelivr y Google ven la IP de cada persona. No ven en qué página está,
  porque el sistema ya envía `Referrer-Policy: same-origin`.
- **Descartado**: copiar los archivos al repositorio (evita lo anterior, pero el solicitante pidió CDN); `django-htmx`
  (una dependencia más para leer una cabecera); una SPA (R1).

## R26. Integridad de los recursos externos

- **Decisión**: `integrity` y `crossorigin="anonymous"` en las cuatro etiquetas de jsDelivr. El navegador rechaza un
  archivo alterado. Las huellas se calcularon sobre los archivos descargados el 2026-12-12:

| Archivo | `integrity` |
|---------|-------------|
| `@tabler/core@1.8.2/dist/css/tabler.min.css` | `sha384-+TS7OjqSlhcgzIIcweirDqFhRQGHKsiqpF30Bfmn7jOGD9YCklOK6/4sJVMvs0TS` |
| `@tabler/core@1.8.2/dist/js/tabler.min.js` | `sha384-QiYZ8+jNbrCKKnkZUbs2z99Gu4lSrflNgYo3PvG1naxQR3XwWFubqmwMyAnGmaVk` |
| `@tabler/icons-webfont@3.57.0/dist/tabler-icons.min.css` | `sha384-uKzxHpRKDh4FRm1nORNNGd+L9RGvk2SWCLijjOGgWfKZtoUFUqWcP1zpiQ0l6ss9` |
| `htmx.org@2.0.11/dist/htmx.min.js` | `sha384-2OatzQy1H+Zd/IIrjr1TcuDGqLXeHhbooAyJY1KdQMKnr4LZ22k31GBLdYKHmVjg` |

- **Sin SRI**: la hoja de Google Fonts, que cambia según el navegador (comprobado: dos navegadores, dos huellas), y los
  archivos de fuente que cargan Google y Tabler Icons, porque dentro de una hoja de estilos no se puede indicar SRI.
  Ninguno puede ejecutar código.
- **Probado en Edge**: los cuatro archivos cargan con su huella.

## R27. Una dirección, dos marcos

- **Decisión**: cada pantalla tiene una sola plantilla, que empieza con `{% extends marco %}`. `marco` es la página
  completa (`base_ventana.html`) o, si la petición trae `HX-Request`, solo la ventana (`components/modal.html`). Lo decide
  `config/ventanas.py`.
- **Los enlaces y formularios son normales**: `hx-boost` en la ventana hace que lo de dentro se envíe con HTMX. La misma
  plantilla sirve sin JavaScript, y Ctrl+clic abre la dirección en otra pestaña.
- **Refrescar el listado** pide otra vez la misma página y, con `hx-select`, se toma solo `#vista`. Así no hay una versión
  parcial de cada listado que mantener; a cambio, el servidor vuelve a generar el menú.
- **Por qué**: una plantilla para la página y otra para la ventana acabarían siendo distintas. Así, abrir la dirección
  directamente o sin JavaScript muestra lo mismo (FR-099).
- **Datos inválidos**: 422 con el formulario completo. HTMX no muestra por defecto las respuestas de error; se configura
  para que muestre solo esta.
- **Otros errores** (403, 404, 500 o sin conexión): la ventana queda como está y aparece un aviso de error que no se
  cierra solo. El texto depende del código; el de 404 es el mismo para lo inexistente y lo no visible.
- **Éxito**: 204 con `HX-Trigger`. Los eventos están en [contracts/ventanas.md](contracts/ventanas.md).
- **Sesión caducada**: la redirección a `/entrar/` metería el inicio de sesión dentro de la ventana. `HtmxMiddleware` la
  convierte en `HX-Redirect`, que lleva la página entera.
- **`Vary: HX-Request`** en todas las respuestas. Sin ella, el botón Atrás podría mostrar un trozo de página guardado.
- **Historial de HTMX desactivado**: guardaría copias de las páginas, con datos personales, en el navegador.
- **`allowEval: false`**: HTMX no ejecuta código escrito en atributos.
- **CSRF**: `hx-headers` va en la ventana, de donde salen todos los envíos. En `<body>`, el token también aparecería en
  las páginas 404, y cada una sería distinta; una prueba de la 002 comprueba que son iguales. Los formularios conservan
  además su campo oculto, que sirve sin JavaScript.

## R28. La foto elegida sobrevive a un error

- **Problema**: al volver un formulario con errores, HTMX lo reemplaza entero, y el servidor no puede devolver un archivo
  elegido. La foto se perdería (FR-097).
- **Decisión**: el campo de la foto y su vista previa van en un bloque con `hx-preserve`, que HTMX conserva al reemplazar
  lo demás. Los errores de la foto van fuera del bloque.
- **Probado en Edge**: tras un 422 siguen el archivo, la vista previa y el texto, y el segundo envío incluye la foto.
- **Sin JavaScript**: se mantiene el aviso "Vuelve a elegir la foto" de la 001.
- **Descartado**: guardar la foto en el servidor antes de validar (deja archivos huérfanos con datos personales).

## R29. Foco y cambios sin guardar

- **Foco**: la ventana de Bootstrap ya lo atrapa, responde a Escape y lo devuelve. Al refrescar el listado, el botón que
  la abrió se reemplaza, así que `app.js` lo busca por su dirección. Probado en Edge. Si ya no existe, por ejemplo tras
  eliminar, el foco va al título de la página.
- **Cambios sin guardar** (FR-098): si el formulario cambió, cerrar la ventana pide confirmación con el diálogo del
  navegador, que ya es accesible.
- **Doble clic**: HTMX desactiva el botón mientras espera la respuesta.

## R30. Identidad visual

- **Decisión**: los colores se definen una sola vez en `app.css`, como variables propias, y con ellas se sobrescriben las
  de Tabler. Contraste calculado; el mínimo exigido es 4.5:1:

| Uso | Texto / fondo | Contraste |
|-----|---------------|-----------|
| Principal, azul marino: menú y marca | `#ffffff` / `#1e3a5f` | 11.5 |
| Acento, azul: acción principal y enlaces | `#ffffff` / `#1d5fbf` | 6.1 |
| Acción destructiva | `#ffffff` / `#b3282f` | 6.4 |
| Texto / fondo de página | `#1f2937` / `#f5f7fa` | 13.7 |
| Texto secundario / fondo de página | `#556070` / `#f5f7fa` | 5.9 |
| Etiqueta azul: Cliente, Editar | `#1a4f9c` / `#e3edfb` | 6.7 |
| Etiqueta violeta: Proveedor, Permisos | `#5b3a9e` / `#eee8fa` | 6.9 |
| Etiqueta verde: Activo, Crear | `#17653a` / `#e0f3e8` | 6.1 |
| Etiqueta roja: Bloqueado, Eliminar | `#a1262d` / `#fbe6e7` | 6.2 |
| Etiqueta turquesa: Restaurar | `#0f5f66` / `#dcf2f3` | 6.3 |
| Etiqueta gris: Inactivo y las demás | `#4a5361` / `#e9ecf0` | 6.6 |
| Etiqueta azul marino: Administrador | `#ffffff` / `#1e3a5f` | 11.5 |

- **En las plantillas** hay nombres de componentes, no colores. Una prueba busca códigos de color y atributos `style`.

## R31. Componentes

- **Decisión**: en `templates/components/`: `badge`, `avatar`, `marca`, `campo`, `boton_accion`, `cancelar`,
  `buscador`, `persona`, `y_mas`, `empty_state`, `toast`, `paginacion`, `ventana`, `modal`, `confirmacion` y `cambio`.
- **Una sola plantilla para las etiquetas**: `badge_tipo`, `badge_estado`, `badge_rol` y `badge_accion` son etiquetas de
  plantilla que eligen el color, pero comparten el HTML. Con un archivo por cada una, el mismo marcado se repetiría.
- **Se añaden** a los que pidió el solicitante, porque se usan en varias pantallas: las etiquetas de rol y de acción, la
  marca (logo y nombre), el campo, los botones de acción y de cancelar, el buscador, la persona de una fila (avatar, nombre y
  dato), el "+N" y la ventana vacía, donde se carga `modal`.
- **La cabecera de cada vista** no es un archivo aparte: está en `base.html`, y cada plantilla llena sus bloques (título,
  subtítulo y acciones). Con un `{% include %}`, los botones habrían tenido que pasarse como texto.
- **Los avisos** salen abajo a la derecha: arriba, uno de error, que no se cierra solo, taparía la acción principal. En el
  inicio de sesión van dentro de la tarjeta y no se cierran: explican por qué se volvió ahí.
- **Con lógica** (etiquetas, avatar y acciones): *inclusion tags*. El resto, `{% include %}`.
- **Avatar**: primera letra del nombre y del apellido; sin ellos, la del correo. Es decorativo, porque el nombre está al
  lado, y los lectores de pantalla lo omiten.

## R32. Menú y acciones según los permisos

- **Menú**: el procesador de contexto entrega las secciones permitidas, con su icono y cuál está activa, a partir de
  `tipos_visibles` y `es_admin`. `base.html` solo las recorre.
- **Acciones**: `{% accion %}` llama a `puede` y, si no está permitido, no escribe nada.
- **Lo exclusivo de administradores** (eliminados, historial) usa la misma etiqueta, con `es_admin`. Desaparecen los
  `user.is_staff` de las plantillas.
- **El panel técnico** se enlaza al pie del menú, solo para administradores: "Auditoría" abre ahora la pantalla nueva,
  pero el panel debe seguir siendo alcanzable.

## R33. Auditoría

- **Decisión**: una pantalla con tres pestañas y una ventana de detalle. `cuentas/auditoria.py` convierte los tres
  registros a la misma forma, y una sola plantilla sirve para todos. Reemplaza, para el uso diario, la consulta en el
  panel técnico que eligió la 002 (R23).
- **Detalle de contactos**: reutiliza `historial.py`, que ya muestra el antes y el después, también de registros antiguos.
- **Filtros en la dirección** (`?desde=&hasta=&usuario=&accion=`), para conservarlos al paginar. El usuario va como número
  interno, no como correo (FR-030).
- **Fechas**: días completos en hora de Lima, ambos incluidos. Una fecha inválida muestra el error y no filtra.
- **Permisos** tiene una sola acción, así que esa pestaña no muestra el filtro por acción.
- **Sin índices nuevos**: requerirían modificar los modelos, y con 1 000 registros no hacen falta.
- **El panel técnico** mantiene sus tres auditorías: hay enlaces y pruebas que las usan.

## R34. Teléfonos

- **Lista de prefijos**: una entrada por país, "Perú (+51)". Los nombres se tomaron de `phonenumbers` una vez y están
  escritos en `contactos/prefijos.py`: pedírselos a la librería en cada arranque carga todos sus datos geográficos, más de
  90 MB de memoria. Los prefijos sí salen de ella, y una prueba comprueba que no falte ningún país. Perú va primero; el resto, por orden alfabético. Es una lista nativa: permite escribir para saltar a un país y funciona sin
  JavaScript.
- **Sin nombre en español en la librería**: Kosovo, Ascensión y Tristán de Acuña, añadidos a mano.
- **El campo envía el país** (`PE`), no el prefijo, porque varios países comparten `+1`. El número se valida contra el
  prefijo, y se guarda el país al que pertenece.
- **Sin el campo en la petición**, se asume Perú, como hoy.
- **Clase**: la indica `phonenumbers`. Solo se rechaza si dice claramente "móvil" o "fijo" y no coincide. Comprobado: Perú
  y España las distinguen; Estados Unidos, Canadá, México y Chile, no siempre; los `0800` son otra clase y se aceptan.
- **Para mostrar**, el formato internacional: `+51 987 654 321`. Al editar, el nacional, junto a su prefijo.
- **Datos existentes**: en la base de desarrollo, 1 de 3 teléfonos es un fijo marcado como móvil. No se corrige solo: la
  persona lo confirma en la siguiente edición.
- **Descartado**: deducir la clase (no se puede en varios países); el componente telefónico de Tabler (solo funciona con
  JavaScript).

## R35. Páginas de error

- **403 y 404** usan `base.html`, con menú y sin ventana (R27).
- **400, CSRF y 500** usan `base_centrada.html`, una tarjeta sobre `base_minima.html`: Django las muestra sin sesión ni
  contexto, y la 500 puede deberse a la base de datos. El inicio de sesión usa la misma tarjeta.

## R36. Panel técnico

- **Decisión**: `base_site.html` carga `app.css` y un `admin.css` que asigna esos colores a las variables del admin de
  Django. Así no se repite ningún color. `app.css` solo define variables y clases propias, para no alterar el panel.
- **Sin modo oscuro**, que Django activa según el equipo: la especificación lo deja fuera.

## R37. Buscar usuarios

- **Decisión**: como los tableros (R7): el texto se envía por POST y se guarda en la sesión, porque puede ser un correo. El
  estado va en la dirección, porque no es un dato personal.
- **Tildes**: `unaccent` ya está instalado y lo usa la búsqueda de contactos.
- **La columna de permisos** del listado actual se conserva: la especificación no la menciona, pero quitarla haría perder
  información.
