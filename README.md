# Gestor de contactos

Sistema web para que una pequeña empresa gestione sus clientes y proveedores. Reemplaza las hojas de cálculo, donde
se perdían datos, había contactos repetidos y cualquiera podía ver todo.

- **Contactos** con foto, DNI, y varios teléfonos y correos.
- **Búsqueda** por cualquier fragmento, sin distinguir tildes.
- **Sin duplicados**: no puede haber dos clientes ni dos proveedores con el mismo DNI.
- **Permisos por tipo**: cada usuario ve solo los tableros que le asignan, Clientes o Proveedores, y hace en cada uno
  solo lo permitido. Los administradores pueden todo.
- **Gestión de usuarios** en pantallas propias.
- **Historial** de cada cambio y restauración de contactos eliminados.
- **Ventanas**: los contactos se ven, crean, editan y eliminan sin salir del tablero, también desde el celular.

Hecho con Django 5.2 LTS, PostgreSQL 16, Tabler (Bootstrap 5) y HTMX.

> **Estado del rediseño.** El inicio de sesión, el menú, las páginas de error y todo lo de contactos tienen el diseño
> nuevo. Por falta de tiempo, las pantallas de usuarios conservan el anterior dentro del menú nuevo, y las auditorías se
> consultan en `/admin/`. Todo funciona; el detalle está en [lo pendiente](#qué-mejoraría-con-más-tiempo).

## Cómo levantar el proyecto

**Requisitos:** Git, Python 3.12 o superior, y Docker Desktop o un PostgreSQL 16 o superior ya instalado. También
hace falta internet al usarlo: los estilos, los iconos y la fuente se descargan de un CDN.

Los comandos son para PowerShell. En Linux o macOS cambian dos: `source .venv/bin/activate` y
`cp .env.example .env`.

1. Descargar el proyecto e instalar las dependencias. Si se recibió en un ZIP, descomprimirlo, abrir la terminal en su
   carpeta y omitir las dos primeras líneas:

   ```powershell
   git clone https://github.com/SGamarra14/CRUD-Contactos.git
   cd CRUD-Contactos
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Crear el archivo de configuración. Los valores de ejemplo sirven para desarrollo:

   ```powershell
   Copy-Item .env.example .env
   ```

3. Crear la base de datos, con **una** de estas opciones:

   - **Con Docker.** Esperar a que termine antes de seguir:

     ```powershell
     docker compose up -d --wait
     ```

   - **Con PostgreSQL instalado.** Ejecutar `psql -U postgres` y, dentro:

     ```sql
     CREATE ROLE contactos LOGIN CREATEDB PASSWORD 'contactos-desarrollo';
     CREATE DATABASE contactos OWNER contactos;
     ```

     Después, en `.env`, cambiar el puerto `5433` de `DATABASE_URL` por `5432`.

4. Crear las tablas y el usuario de prueba:

   ```powershell
   python manage.py migrate
   python manage.py crear_usuario_prueba
   ```

5. Levantar la aplicación y abrir <http://127.0.0.1:8000/>:

   ```powershell
   python manage.py runserver
   ```

   Se entra con `admin@example.com` y `Prueba-Contactos-2026`, un administrador. Son los valores de
   `SEED_ADMIN_EMAIL` y `SEED_ADMIN_PASSWORD` en `.env`.

6. Para ver el sistema como un usuario normal, crear una cuenta en **Usuarios → Nuevo usuario** y marcar sus permisos.
   Sin ninguno, la persona entra pero no ve contactos.

### Pruebas

```powershell
python manage.py test
```

Crean su propia base de datos y la borran al terminar. Muestran muchos avisos, como `Forbidden` o `Not Found`, porque
provocan errores a propósito; lo que cuenta es que la salida incluya `OK`. También hay listas de validación manual de
[la primera entrega](specs/001-gestor-contactos/quickstart.md#validación-manual), de
[los permisos](specs/002-permisos-por-tipo/quickstart.md#validación-manual) y del
[rediseño](specs/003-rediseno-visual/quickstart.md); esta última incluye pasos de las pantallas pendientes.

### Si el único administrador se bloquea

Cinco contraseñas incorrectas seguidas bloquean cualquier cuenta. Si no queda otro administrador que la desbloquee:

```powershell
python manage.py desbloquear_admin admin@example.com
```

### Problemas frecuentes

| Mensaje | Solución |
|---------|----------|
| `la ejecución de scripts está deshabilitada en este sistema` | Ejecutar `Set-ExecutionPolicy -Scope Process RemoteSigned` y volver a activar el entorno |
| `connection refused` o `password authentication failed` | Revisar el puerto de `DATABASE_URL`: `5433` con Docker; normalmente `5432` con PostgreSQL instalado |
| `port is already allocated` | Otro programa usa el puerto `5433`. Cambiarlo en `POSTGRES_PORT` y en `DATABASE_URL` |
| `permission denied to create extension "unaccent"` | La base de datos debe crearse con `OWNER contactos` |
| `permission denied to create database` al probar | Al rol le falta `CREATEDB` |
| Las páginas se ven sin estilos | No hay internet, o la red bloquea `cdn.jsdelivr.net`. El sistema funciona igual |

## Reglas de negocio

Las principales, con su motivo. La lista completa está en las especificaciones del
[gestor](specs/001-gestor-contactos/spec.md), de los [permisos](specs/002-permisos-por-tipo/spec.md), que amplía y en
parte reemplaza a la primera, y del [rediseño](specs/003-rediseno-visual/spec.md), que solo cambia las de teléfonos.

### Permisos

| Acción | Usuario | Administrador |
|--------|---------|---------------|
| Ver, agregar, editar o eliminar clientes | Según sus 4 permisos de Cliente | Sí |
| Ver, agregar, editar o eliminar proveedores | Según sus 4 permisos de Proveedor | Sí |
| Cambiar el DNI de un contacto | No | Sí |
| Cambiar el tipo de un contacto | No | No |
| Restaurar contactos, ver su historial y las auditorías | No | Sí |
| Gestionar usuarios y permisos | No | Sí |

| Regla | Por qué |
|-------|---------|
| Una cuenta nueva no tiene ningún permiso | Un olvido debe dejar a alguien sin acceso, no con acceso de más |
| Agregar, editar y eliminar exigen también ver ese tipo | No tiene sentido modificar lo que no se puede ver |
| Un contacto de un tipo que no se puede ver responde 404, igual que uno inexistente | Un rechazo distinto confirmaría que existe |
| Si se puede ver pero falta el permiso para la acción, responde 403 | La pantalla oculta el botón, pero solo el servidor impide la acción |
| Un cambio de permisos rige en la siguiente petición, sin cerrar la sesión | Retirar un acceso debe surtir efecto de inmediato |
| Al dar el rol de administrador se retiran los permisos asignados | Si deja de serlo, no debe recuperar un acceso antiguo sin que alguien lo decida |

### Contactos

| Regla | Por qué |
|-------|---------|
| Nombres, apellidos, DNI, foto, un teléfono y un correo son obligatorios | Un contacto sin forma de identificarlo o de comunicarse con él no sirve |
| El DNI es el único documento que se acepta, con 8 dígitos exactos | Un solo documento hace simple identificar a cada contacto |
| El tipo es el del tablero donde se crea el contacto, y no cambia nunca | Cambiarlo lo movería a un tablero con otros permisos |
| El DNI es único por tipo: dos clientes o dos proveedores no pueden compartirlo | Serían dos fichas de la misma persona |
| Un cliente y un proveedor sí pueden compartirlo, y no se avisa | Quien compra y vende tiene dos fichas. Un aviso revelaría un contacto que quizá esa persona no puede ver |
| Al rechazar un DNI repetido no se dice quién lo tiene | Evita mostrar datos de otro contacto a quien solo está llenando un formulario |
| Solo un administrador cambia el DNI de un contacto ya creado | El DNI identifica al contacto; cambiarlo sin control permitiría suplantarlo |
| Elimina quien tiene ese permiso, pero solo un administrador restaura | Eliminar solo oculta el contacto: un error no debe perder datos |
| El prefijo de cada teléfono se elige de una lista de países, con Perú al inicio | Nadie tiene que saberse el prefijo, y un número extranjero no se confunde con uno local |
| El número debe existir en el plan telefónico del país elegido | Un número que no existe no sirve para llamar |
| Un número fijo no se puede guardar como móvil, ni al revés, si el plan del país los distingue | Se escribiría a un número que no recibe mensajes |
| Solo se aceptan fotos JPG, PNG o WebP de hasta 2 MB, comprobadas por su contenido | La extensión de un archivo se puede falsificar |
| Un administrador puede borrar para siempre una foto, solo si ya fue reemplazada | Puede ser una imagen equivocada o pedirlo la persona; la actual es obligatoria |

### Cuentas

| Regla | Por qué |
|-------|---------|
| No hay registro público: un administrador crea las cuentas | La empresa decide quién entra |
| Cinco contraseñas incorrectas seguidas bloquean la cuenta | Impide probar contraseñas sin límite |
| Solo un administrador cambia contraseñas y datos de las cuentas | La empresa quiere control central del acceso |
| Bloquear o desactivar una cuenta, o cambiar su contraseña, correo o nombre, cierra sus sesiones | El acceso retirado debe terminar de inmediato |
| No se puede bloquear, desactivar ni quitar el rol al último administrador activo | El sistema quedaría sin nadie que lo administre |

### Auditoría

| Regla | Por qué |
|-------|---------|
| Cada cambio guarda quién, cuándo, desde qué IP y, en los contactos y los permisos, todo el antes y el después | Permite saber qué pasó, recuperar cualquier dato y ver quién dio acceso a quién |
| El registro y el cambio se guardan juntos, o no se guarda ninguno | Un historial con huecos no es confiable |
| Nadie puede editar ni borrar la auditoría, ni siquiera un administrador | Quien comete un error no debe poder ocultarlo |

## Decisiones principales

Las alternativas descartadas están en research.md, del [gestor](specs/001-gestor-contactos/research.md), de los
[permisos](specs/002-permisos-por-tipo/research.md) y del [rediseño](specs/003-rediseno-visual/research.md).

### Stack

- **Django 5.2 LTS.** Trae sesiones, protección CSRF, formularios y administración: casi todo lo que se necesita,
  con correcciones de seguridad por varios años.
- **PostgreSQL también en desarrollo.** SQLite no impone las mismas restricciones ni ignora tildes al buscar.
- **Plantillas de Django con Tabler**, un diseño de panel hecho sobre Bootstrap 5. Los colores están solo en
  `static/css/app.css`, y las piezas que se repiten, en `templates/components/`.
- **HTMX para las ventanas**, sin framework de JavaScript ni API: el servidor entrega el mismo HTML como página completa
  o como ventana. Si JavaScript falla, cada enlace abre la página completa y el servidor aplica las mismas reglas.
- **Desde un CDN**, con versión fija y una huella (SRI) que impide cargar un archivo alterado. La excepción es la fuente
  de Google, que no admite huella, pero no puede ejecutar código. A cambio, sin internet se pierde el diseño.

### Organización del código

| Archivo | Responsabilidad |
|---------|-----------------|
| `validadores.py` | Comprobar y limpiar cada dato. Lo usan el formulario y el servicio |
| `permisos.py` | Decidir quién puede hacer qué con cada tipo. Es el único lugar que lo decide |
| `selectores.py` | Leer contactos. Cada consulta recibe a la persona y entrega solo lo que puede ver |
| `services.py` | Reglas de negocio, transacciones y auditoría. Comprueban el permiso antes de cambiar nada |
| `models.py` | Datos y restricciones de la base de datos |
| `prefijos.py` | Países y prefijos telefónicos de la lista |
| `views.py`, `forms.py`, `admin.py` | Recibir la petición y mostrar la respuesta |
| `config/ventanas.py` | Responder como página o como ventana, para que las vistas no lo repitan |

La aplicación `cuentas` contiene el acceso, los usuarios y la asignación de permisos; `contactos`, los contactos;
`config`, la configuración. El administrador de Django, en `/admin/`, solo sirve para consultar las auditorías.

### Modelo de datos

- **Las reglas se imponen dos veces**: en el servidor, para explicar el error, y en la base de datos, para que
  ningún camino guarde datos inválidos.
- **Teléfonos y correos en tablas propias**, porque un contacto tiene varios.
- **Los contactos eliminados se marcan, no se borran.** La consulta por defecto los excluye, de modo que olvidar el
  filtro no los muestra.
- **La auditoría solo admite inserciones.** Lo impone un trigger de PostgreSQL, que rechaza cualquier edición o
  borrado, incluso desde la consola de Django.
- **El tipo de un contacto tampoco puede cambiar.** Lo impide otro trigger, porque una restricción normal no conoce
  el valor anterior.
- **Los permisos son los de Django**, asignados a cada cuenta. No se usan grupos.

Detalle en data-model.md, del [gestor](specs/001-gestor-contactos/data-model.md) y de los
[permisos](specs/002-permisos-por-tipo/data-model.md).

### Sesión persistente

La sesión se guarda en la base de datos y se renueva con cada uso: solo caduca tras 30 días sin usar el sistema. Al
guardarse en el servidor, un administrador puede cerrarla al instante, algo que no permitiría una sesión guardada
solo en el navegador.

### Seguridad

- **Todo exige sesión por defecto.** Una página nueva queda protegida aunque nadie lo recuerde.
- **Cada ruta está clasificada** según quién puede usarla. Una prueba las recorre todas con cuentas distintas, y falla
  si se agrega una sin clasificar.
- **Los permisos se comprueban en el servidor**, no ocultando botones. Las vistas ni siquiera tienen acceso al modelo
  de contactos: solo a los selectores, que ya aplican el filtro.
- **Las fotos no tienen dirección pública**: las entrega una página que comprueba el permiso de ver ese contacto.
- **Sin datos personales en direcciones ni registros técnicos.** La búsqueda viaja por POST, y los registros omiten
  el mensaje de los errores, que podría incluir un DNI.
- **Las ventanas no abren otro camino**: usan las mismas direcciones, permisos y protección CSRF que las páginas. HTMX
  no guarda copias de las páginas en el navegador, porque contienen datos personales, ni ejecuta código escrito en el
  HTML.
- **Contraseñas con Argon2**, de al menos 10 caracteres y que no sean comunes.
- **Los secretos están en variables de entorno.** Con `DEBUG=False`, la aplicación no arranca si se conserva la
  clave de ejemplo.

## Cómo trabajé con la IA

Desarrollé el proyecto con Claude Code y Spec Kit, en este orden:

1. **[Constitución](.specify/memory/constitution.md)**: nueve principios que ni el plan ni el código pueden contradecir.
2. **[Especificación](specs/001-gestor-contactos/spec.md)**: qué debe hacer el sistema y por qué.
3. **[Plan](specs/001-gestor-contactos/plan.md)** y **[tareas](specs/001-gestor-contactos/tasks.md)**: cómo construirlo.
4. **Implementación por fases**: el agente escribió el código y las pruebas, con un commit por tarea. Al final de
   cada fase se detuvo, y nada se subió sin mi aprobación.

Los [permisos por tipo de contacto](specs/002-permisos-por-tipo/spec.md) llegaron después de la primera entrega y
repitieron los pasos 2 a 4 bajo la misma constitución. El [rediseño visual](specs/003-rediseno-visual/spec.md), también,
pero se quedó sin tiempo: se entregan sus dos historias prioritarias, y sus
[tareas](specs/003-rediseno-visual/tasks.md) muestran cuáles faltan.

### Propuestas del agente que corregí o descarté

| Etapa | Propuesta del agente | Decisión |
|-------|----------------------|----------|
| Especificación | Basta un medio de contacto, teléfono o correo | Al menos un teléfono y un correo |
| Especificación | Foto opcional, que se agrega después | Foto obligatoria al crear |
| Especificación | Cualquier usuario puede eliminar, porque se puede restaurar | Solo el administrador elimina |
| Especificación | Buscar distinguiendo tildes | Ignorar las tildes |
| Especificación | Solo contactos con DNI | Añadí carné de extranjería, pasaporte y RUC. Tras la entrega volví a aceptar solo el DNI |
| Plan | Un teléfono y un correo principal, impuestos por la base de datos | Sin principal: basta con que haya uno de cada uno |
| Implementación | Correo y nombre de una cuenta fijos después del alta | El administrador puede corregirlos, y al hacerlo se cierran las sesiones de la cuenta |
| Implementación | Conservar todas las fotos reemplazadas, sin verlas ni borrarlas desde el sistema | El administrador las ve en el historial y puede borrarlas definitivamente |
| Permisos | Rechazar una acción marcada sin *ver*, para que la persona lo corrija | Al marcar una acción se marca también *ver*. El servidor sigue rechazando la combinación inválida |
| Rediseño | Escribir el prefijo del teléfono; sin él, se asume Perú | Elegirlo de una lista de países, y comprobar que el número sea de ese país y de la clase indicada |

### Correcciones en el otro sentido

- Al comparar el plan con la especificación, el agente se detuvo y señaló cinco contradicciones. Por ejemplo, el plan
  exigía un DNI único cuando la especificación de entonces permitía repetirlo con una advertencia.
- Para teléfonos y correos, el plan pedía los *inline formsets* de Django. El agente propuso formsets simples, que
  comparan por valor y permiten intercambiar dos números sin chocar con la restricción de repetidos.
- Para los permisos, el plan pedía reemplazar una restricción global del DNI. El agente señaló que la restricción por
  tipo ya existía y que no hacía falta esa migración.
- El plan admitía que los administradores fueran superusuarios de Django. El agente propuso usar solo el rol que ya
  existía, para no mantener dos marcas de lo mismo.
- El plan del rediseño prohibía tocar los servicios y las pruebas existentes. El agente señaló que la nueva regla de
  teléfonos obligaba a cambiar una llamada, y que algunas pruebas comparaban HTML exacto. Las excepciones, aprobadas junto
  con el plan, [están enumeradas en él](specs/003-rediseno-visual/plan.md).

### Cómo se comprobó el resultado

Además de las pruebas automáticas, en cada fase el agente recorrió las pantallas nuevas en un navegador real. Así
aparecieron detalles que las pruebas no detectaban, como el título de una columna que salía en inglés.

En los permisos, además, quitó a propósito el filtro por tipo y la comprobación de acciones para confirmar que las
pruebas fallaban.

En el rediseño, una prueba anterior avisó de que el nuevo inicio de sesión ya no mostraba un mensaje. El navegador reveló
lo que ninguna prueba podía ver: avisos que tapaban botones, y errores de formulario que no recibían el foco.

## Qué mejoraría con más tiempo

Primero, terminar el [rediseño](specs/003-rediseno-visual/tasks.md), tareas T092 a T105:

- **Usuarios**: buscador y filtro por estado, formularios en ventanas y una confirmación antes de bloquear, desactivar o
  cambiar el rol. Hoy esas acciones se aplican al pulsar el botón.
- **Auditoría**: pantalla propia con filtros y el antes y el después lado a lado. Hoy se consulta en `/admin/`.
- **Panel técnico**: darle los colores y la fuente del sistema.
- **Cierre**: las comprobaciones finales de todo el rediseño, como la lista completa de accesibilidad y las rutas
  pedidas desde una ventana.

Después:

- **Despliegue.** Hoy solo está preparado para desarrollo. Faltan un servidor de aplicaciones, HTTPS, archivos
  estáticos y copias de seguridad. Detrás de un proxy también habría que configurar cómo se obtiene la IP.
- **Conservación de datos personales.** Los contactos eliminados y las fotos reemplazadas se guardan sin límite.
  La empresa debería fijar un plazo y un procedimiento para cuando una persona pida borrar todos sus datos.
- **Importar las hojas de cálculo actuales**, que quedó fuera del alcance.
- **Aviso de edición simultánea.** Si dos personas editan el mismo contacto, prevalece el último guardado. El
  historial conserva ambos, pero sería mejor avisar antes.
- **Segundo factor** al iniciar sesión, al menos para los administradores.
- **Pruebas de navegador automáticas.** Los recorridos de cada fase no forman parte del repositorio, así que nada
  avisaría si un cambio rompe el JavaScript.
- **Integración continua**, para ejecutar las pruebas en cada envío a GitHub.
