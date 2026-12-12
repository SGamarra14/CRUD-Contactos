# Data Model: Rediseño visual corporativo

**La base de datos no cambia**: ni tablas, ni columnas, ni restricciones, ni migraciones. Siguen vigentes los modelos de
la [001](../001-gestor-contactos/data-model.md) y la [002](../002-permisos-por-tipo/data-model.md).

## Teléfono: validación nueva

| Dato | Regla | Requisito |
|------|-------|-----------|
| País elegido (solo en el formulario) | Código de la lista de prefijos; sin él, `PE` | FR-120 |
| `Telefono.numero` | Existe en el plan telefónico del prefijo elegido. Si se escribe con `+`, su prefijo debe ser el elegido. Se guarda en E.164, como hoy | FR-120, FR-015, FR-016 |
| `Telefono.pais` | El país al que pertenece el número, que puede no ser el elegido si comparten prefijo | FR-120 |
| `Telefono.tipo` | No contradice al plan telefónico, si este distingue la clase | FR-121 |

| Según el plan | Marcado móvil | Marcado fijo |
|---------------|---------------|--------------|
| Móvil | Acepta | Rechaza: "Este número es móvil." |
| Fijo | Rechaza: "Este número es fijo." | Acepta |
| No lo distingue, o es de servicio | Acepta | Acepta |

## Auditoría: forma común para la pantalla

Las tres tablas no cambian. `cuentas/auditoria.py` entrega cada registro con los mismos datos:

| Dato | Contactos | Permisos | Cuentas |
|------|-----------|----------|---------|
| Fecha | `created_at` | `created_at` | `created_at` |
| Quién | `usuario` | `actor` | `actor`; sin él, "Consola del servidor" o "Automático" |
| Acción | `accion` | Siempre "Permisos" | `accion` |
| Afectado | `contacto` | `cuenta` | `cuenta` |
| IP | `ip` | `ip` | `ip`, o "—" si no hay |
| Antes y después | Todos los datos y la foto | Permisos por tipo | Solo al editar: correo, nombres y apellidos. En las demás acciones, una frase |

### Filtros

| Filtro | Valores | Si no es válido |
|--------|---------|-----------------|
| `desde`, `hasta` | Fecha; incluyen el día completo en hora de Lima. `desde` no puede ser posterior a `hasta` | Error junto al campo, y no se filtra |
| `usuario` | Número interno de la cuenta que hizo el cambio | Igual |
| `accion` | Las de esa pestaña; en Permisos no existe | Igual |

## Datos en la sesión

| Clave | Contenido |
|-------|-----------|
| `texto_buscado_cliente`, `texto_buscado_proveedor` | Como en la 002 |
| `texto_buscado_usuarios` | Último texto buscado en Usuarios |
