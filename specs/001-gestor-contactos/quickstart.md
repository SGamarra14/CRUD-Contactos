# Quickstart: Gestor de contactos

Pasos para levantar y validar el proyecto. Serán la base del README. **Los comandos funcionarán cuando la
implementación esté terminada.**

## Requisitos

- Python 3.12 o superior.
- PostgreSQL 16 o superior, con una de estas opciones:
  - **A.** Docker Desktop, con el `docker-compose.yml` del proyecto.
  - **B.** PostgreSQL instalado en el equipo.

## Puesta en marcha

Comandos para PowerShell, desde la raíz del proyecto. En Linux o macOS cambian dos: `cp .env.example .env` y
`source .venv/bin/activate`.

1. Crear el entorno e instalar las dependencias:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Crear el archivo de configuración. Los valores de ejemplo sirven para desarrollo:

   ```powershell
   Copy-Item .env.example .env
   ```

3. Preparar la base de datos.

   **Opción A, con Docker:**

   ```powershell
   docker compose up -d
   ```

   **Opción B, con PostgreSQL instalado:** ejecutar `psql -U postgres` y luego:

   ```sql
   CREATE ROLE contactos LOGIN CREATEDB PASSWORD 'contactos-desarrollo';
   CREATE DATABASE contactos OWNER contactos;
   ```

   `CREATEDB` permite que las pruebas creen su propia base de datos. Además, en `.env`, cambiar el puerto `5433`
   de `DATABASE_URL` por `5432`.

4. Crear las tablas y el usuario de prueba:

   ```powershell
   python manage.py migrate
   python manage.py crear_usuario_prueba
   ```

5. Levantar la aplicación y abrir <http://127.0.0.1:8000/>:

   ```powershell
   python manage.py runserver
   ```

   Se entra con `SEED_ADMIN_EMAIL` y `SEED_ADMIN_PASSWORD`, definidos en `.env`.

## Pruebas automáticas

```powershell
python manage.py test
```

**Esperado**: todas pasan. Incluyen una búsqueda con 5 000 contactos que debe tardar menos de 1 segundo.

## Validación manual

Las rutas y los mensajes exactos están en [contracts/rutas.md](contracts/rutas.md).

| # | Pasos | Esperado |
|---|-------|----------|
| 1 | Entrar, cerrar el navegador y volver a abrir el sitio | La sesión sigue abierta |
| 2 | En una ventana privada, abrir `/contactos/` y la dirección de una foto | Ambas llevan al inicio de sesión |
| 3 | Crear un cliente con DNI `12345678`, foto, teléfono `987 654 321` y un correo | Se crea; el teléfono aparece como `+51987654321` |
| 4 | En otro contacto, escribir el mismo DNI | Aparece la advertencia con el nombre del primero; solo guarda si se confirma |
| 5 | Crear un proveedor con RUC `10123456781` | Aparece la advertencia, porque contiene ese DNI |
| 6 | Registrar un cliente con RUC | Se rechaza |
| 7 | Subir un archivo de texto renombrado a `foto.jpg` | Se rechaza |
| 8 | Buscar un apellido con y sin tilde, y parte de un teléfono | Lo encuentra; la URL no contiene el texto |
| 9 | En `/admin/`, crear una cuenta sin rol de administrador y entrar con ella en otro navegador | Puede crear y editar; no ve eliminar ni historial, y no puede cambiar el documento |
| 10 | Con esa cuenta, abrir `/contactos/<id>/eliminar/` | Responde 403 |
| 11 | Como administrador, desactivar esa cuenta mientras tiene la sesión abierta | Su siguiente acción la lleva al inicio de sesión |
| 12 | Como administrador, eliminar un contacto, ver su historial y restaurarlo | Vuelve al listado; el historial muestra cada cambio con usuario, fecha de Lima e IP |
| 13 | Cerrar sesión y fallar 5 veces la contraseña del administrador | Queda bloqueado |
| 14 | Ejecutar `python manage.py desbloquear_admin <correo>` | Puede volver a entrar |

## Problemas frecuentes

- **`connection refused` o `password authentication failed`**: revisar el puerto de `DATABASE_URL`. Es `5433` con
  Docker y, normalmente, `5432` con PostgreSQL instalado.
- **`permission denied to create extension "unaccent"`**: el usuario no es dueño de la base de datos. Con la
  opción B, crearla con `OWNER contactos`.
- **`Got an error creating the test database: permission denied`**: al usuario le falta `CREATEDB`.
- **La aplicación no arranca con `DEBUG=False`**: hay que reemplazar la `SECRET_KEY` de ejemplo.
