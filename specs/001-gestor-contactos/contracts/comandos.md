# Contrato: comandos de consola

Ambos comandos usan los servicios de `cuentas`, así que validan las mismas reglas y dejan registro en
`AuditoriaCuenta` con `origen = consola`. Nunca muestran contraseñas.

## `python manage.py crear_usuario_prueba`

Crea el primer administrador con `SEED_ADMIN_EMAIL` y `SEED_ADMIN_PASSWORD`.

| Caso | Resultado | Código |
|------|-----------|--------|
| No existe | Lo crea activo y administrador | 0 |
| Ya existe | Lo informa y no cambia nada, tampoco la contraseña | 0 |
| Falta una variable o la contraseña no cumple las reglas | Explica el motivo y no crea nada | 1 |

## `python manage.py desbloquear_admin <correo>`

Recupera el acceso de un administrador bloqueado.

| Caso | Resultado | Código |
|------|-----------|--------|
| Administrador bloqueado | Queda activo, con el contador en 0 | 0 |
| No existe, no es administrador o no está bloqueado | Explica el motivo y no cambia nada | 1 |
