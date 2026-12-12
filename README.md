# Gestor de contactos

Sistema web para que una pequeña empresa gestione sus clientes y proveedores. Reemplaza las hojas de cálculo, donde
se perdían datos, había contactos repetidos y cualquiera podía ver todo.

- **Contactos** con foto, documento de identidad, y varios teléfonos y correos.
- **Búsqueda** por cualquier fragmento, sin distinguir tildes.
- **Advertencia** cuando un documento ya está registrado.
- **Dos roles**: usuario y administrador.
- **Historial** de cada cambio y restauración de contactos eliminados.

Hecho con Django 5.2 LTS, PostgreSQL 16 y Bootstrap 5.

## Cómo levantar el proyecto

**Requisitos:** Git, Python 3.12 o superior, y Docker Desktop o un PostgreSQL 16 o superior ya instalado.

Los comandos son para PowerShell. En Linux o macOS cambian dos: `source .venv/bin/activate` y
`cp .env.example .env`.

1. Descargar el proyecto e instalar las dependencias:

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

### Pruebas

```powershell
python manage.py test
```

Crean su propia base de datos y la borran al terminar. Muestran muchos avisos, como `Forbidden` o `Not Found`, porque
provocan errores a propósito; lo que cuenta es que la salida incluya `OK`. También hay una
[lista de validación manual](specs/001-gestor-contactos/quickstart.md#validación-manual).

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

## Reglas de negocio

Las principales, con su motivo. La lista completa está en la [especificación](specs/001-gestor-contactos/spec.md).

### Contactos

| Regla | Por qué |
|-------|---------|
| Nombres, apellidos, documento, foto, un teléfono y un correo son obligatorios | Un contacto sin forma de identificarlo o de comunicarse con él no sirve |
| Un cliente se registra con DNI, carné de extranjería o pasaporte; un proveedor, también con RUC. "Cliente y proveedor" no admite RUC | Un proveedor puede facturar como empresa; a los clientes se los registra como personas. "Ambos" cumple la regla más estricta |
| Con RUC, la razón social es obligatoria | Indica qué empresa es, y los nombres, con quién hablar |
| Dos contactos del mismo tipo no pueden tener el mismo documento. "Cliente y proveedor" cuenta como los dos tipos | Serían dos fichas de la misma persona o empresa |
| Un cliente y un proveedor sí pueden compartirlo, tras ver una advertencia y confirmar | Quien compra y vende puede tener una ficha por cada papel; confirmar evita hacerlo por descuido |
| Entre proveedores, también hay advertencia si el RUC de uno contiene el DNI del otro | Es la misma persona, registrada dos veces como proveedor |
| Solo un administrador cambia el documento de un contacto ya creado | El documento identifica al contacto; cambiarlo sin control permitiría suplantarlo |
| Solo un administrador elimina, y el contacto se puede restaurar | Eliminar afecta a todo el equipo, y un error no debe perder datos |
| Los teléfonos se validan con el plan de numeración de su país | Un número que no existe no sirve para llamar |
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
| Cada cambio guarda quién, cuándo, desde qué IP y, en los contactos, todos los datos antes y después | Permite saber qué pasó y recuperar cualquier dato |
| El registro y el cambio se guardan juntos, o no se guarda ninguno | Un historial con huecos no es confiable |
| Nadie puede editar ni borrar la auditoría, ni siquiera un administrador | Quien comete un error no debe poder ocultarlo |

## Decisiones principales

Las alternativas descartadas están en [research.md](specs/001-gestor-contactos/research.md).

### Stack

- **Django 5.2 LTS.** Trae sesiones, protección CSRF, formularios y administración: casi todo lo que se necesita,
  con correcciones de seguridad por varios años.
- **PostgreSQL también en desarrollo.** SQLite no impone las mismas restricciones ni ignora tildes al buscar.
- **Plantillas de Django y Bootstrap local**, sin framework de JavaScript ni API. Solo hay dos archivos de
  JavaScript: uno para las filas de teléfonos y correos, y otro para la advertencia. Si fallan, el servidor aplica
  las mismas reglas.

### Organización del código

| Archivo | Responsabilidad |
|---------|-----------------|
| `validadores.py` | Comprobar y limpiar cada dato. Lo usan el formulario y el servicio |
| `services.py` | Reglas de negocio, permisos, transacciones y auditoría |
| `models.py` | Datos y restricciones de la base de datos |
| `views.py`, `forms.py`, `admin.py` | Recibir la petición y mostrar la respuesta |

La aplicación `cuentas` contiene el acceso y las cuentas; `contactos`, los contactos; `config`, la configuración.

### Modelo de datos

- **Las reglas se imponen dos veces**: en el servidor, para explicar el error, y en la base de datos, para que
  ningún camino guarde datos inválidos.
- **Teléfonos y correos en tablas propias**, porque un contacto tiene varios.
- **Los contactos eliminados se marcan, no se borran.** La consulta por defecto los excluye, de modo que olvidar el
  filtro no los muestra.
- **La auditoría solo admite inserciones.** Lo impone un trigger de PostgreSQL, que rechaza cualquier edición o
  borrado, incluso desde la consola de Django.

Detalle en [data-model.md](specs/001-gestor-contactos/data-model.md).

### Sesión persistente

La sesión se guarda en la base de datos y se renueva con cada uso: solo caduca tras 30 días sin usar el sistema. Al
guardarse en el servidor, un administrador puede cerrarla al instante, algo que no permitiría una sesión guardada
solo en el navegador.

### Seguridad

- **Todo exige sesión por defecto.** Una página nueva queda protegida aunque nadie lo recuerde, y una prueba
  recorre todas las rutas para comprobarlo.
- **Los permisos se comprueban en el servidor**, no ocultando botones.
- **Las fotos no tienen dirección pública**: las entrega una página que exige sesión.
- **Sin datos personales en direcciones ni registros técnicos.** La búsqueda viaja por POST, y los registros omiten
  el mensaje de los errores, que podría incluir un documento.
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

### Propuestas del agente que corregí o descarté

| Etapa | Propuesta del agente | Decisión |
|-------|----------------------|----------|
| Especificación | Basta un medio de contacto, teléfono o correo | Al menos un teléfono y un correo |
| Especificación | Foto opcional, que se agrega después | Foto obligatoria al crear |
| Especificación | Cualquier usuario puede eliminar, porque se puede restaurar | Solo el administrador elimina |
| Especificación | Buscar distinguiendo tildes | Ignorar las tildes |
| Especificación | Solo contactos con DNI | DNI o carné de extranjería; RUC para proveedores |
| Plan | Un teléfono y un correo principal, impuestos por la base de datos | Sin principal: basta con que haya uno de cada uno |
| Implementación | Correo y nombre de una cuenta fijos después del alta | El administrador puede corregirlos, y al hacerlo se cierran las sesiones de la cuenta |
| Implementación | Conservar todas las fotos reemplazadas, sin verlas ni borrarlas desde el sistema | El administrador las ve en el historial y puede borrarlas definitivamente |

### Correcciones en el otro sentido

- Al comparar el plan con la especificación, el agente se detuvo y señaló cinco contradicciones. Por ejemplo, el plan
  exigía un DNI único cuando la especificación ya permitía repetirlo con una advertencia.
- Para teléfonos y correos, el plan pedía los *inline formsets* de Django. El agente propuso formsets simples, que
  comparan por valor y permiten intercambiar dos números sin chocar con la restricción de repetidos.

### Cómo se comprobó el resultado

Además de las pruebas automáticas, en cada fase el agente recorrió las pantallas nuevas en un navegador real. Así
aparecieron detalles que las pruebas no detectaban, como el título de una columna que salía en inglés.

## Qué mejoraría con más tiempo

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
