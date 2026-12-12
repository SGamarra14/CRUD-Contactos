# Quickstart: Gestor de contactos

Cómo comprobar que el sistema cumple la especificación. Para levantarlo, seguir el [README](../../README.md), que
también incluye los problemas frecuentes.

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
| 4 | Crear otro contacto con el mismo DNI, primero de tipo cliente y luego de tipo proveedor | Como cliente, se rechaza e indica quién lo tiene; como proveedor, aparece la advertencia y solo guarda si se confirma |
| 5 | Crear un proveedor con RUC `10123456781` | Aparece la advertencia, porque contiene el DNI del proveedor del paso 4 |
| 6 | Registrar un cliente con RUC | Se rechaza |
| 7 | Subir un archivo de texto renombrado a `foto.jpg` | Se rechaza |
| 8 | Buscar un apellido con y sin tilde, y parte de un teléfono | Lo encuentra; la URL no contiene el texto |
| 9 | En `/admin/`, crear una cuenta sin rol de administrador y entrar con ella en otro navegador | Puede crear y editar; no ve eliminar ni historial, y no puede cambiar el documento |
| 10 | Con esa cuenta, abrir `/contactos/<id>/eliminar/` | Responde 403 |
| 11 | Como administrador, desactivar esa cuenta mientras tiene la sesión abierta | Su siguiente acción la lleva al inicio de sesión |
| 12 | Como administrador, eliminar un contacto, ver su historial y restaurarlo | Vuelve al listado; el historial muestra cada cambio con usuario, fecha de Lima e IP |
| 13 | Cerrar sesión y fallar 5 veces la contraseña del administrador | Queda bloqueado |
| 14 | Ejecutar `python manage.py desbloquear_admin <correo>` | Puede volver a entrar |
