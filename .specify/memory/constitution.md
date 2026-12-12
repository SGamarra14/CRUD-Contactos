<!--
- Versión: plantilla sin rellenar → 1.0.0 (adopción inicial)
- Principios modificados: ninguno; los nueve (I a IX) son nuevos
- Secciones añadidas: Convenciones del proyecto; Flujo de trabajo y criterios de aceptación
- Secciones eliminadas: ninguna
- Pendientes: ninguno; no quedan marcadores sin rellenar
-->

# Gestor de contactos Constitution

Sistema web para que una pequeña empresa gestione sus clientes y proveedores.

En este documento, **DEBE** y **NO DEBE** expresan reglas obligatorias. Los nueve principios son no
negociables.

## Core Principles

### I. Reglas de negocio en el servidor

- Toda validación y regla de negocio DEBE aplicarse en el servidor.
- La interfaz puede repetir una validación por comodidad, pero NO DEBE ser la única barrera.
- Cada regla DEBE quedar escrita en la especificación junto con su justificación.

**Justificación**: lo que ocurre en el navegador se puede omitir o alterar; solo el servidor
garantiza que la regla se cumpla siempre.

### II. Integridad de datos en dos niveles

- Además de la validación en el servidor, la base de datos DEBE imponer las reglas que puede
  imponer: NOT NULL, UNIQUE, CHECK y claves foráneas.
- Toda operación que modifica varias tablas DEBE ejecutarse en una sola transacción.
- Los contactos DEBEN eliminarse de forma lógica; NO DEBEN borrarse físicamente.
- Todo cambio DEBE quedar registrado en una auditoría de solo inserción.

**Justificación**: si el código falla o dos peticiones coinciden, la base de datos evita que se
guarden datos inválidos. La eliminación lógica y la auditoría evitan perder información.

### III. Seguro por defecto

- Ninguna página ni archivo DEBE ser accesible sin sesión, salvo el inicio de sesión.
- Las contraseñas DEBEN guardarse solo con el hash fuerte que provee el framework.
- Los secretos y la configuración DEBEN vivir en variables de entorno. En el repositorio solo
  existe un `.env.example` con valores de prueba.
- Todo formulario DEBE tener protección CSRF.
- Los archivos subidos DEBEN validarse por su contenido real, guardarse con un nombre generado por
  el servidor y servirse solo a usuarios autenticados.
- Los permisos DEBEN verificarse en el servidor; ocultar botones no es un control de acceso.
- Los datos personales (DNI, teléfonos, correos) NO DEBEN aparecer en logs ni en URLs.

**Justificación**: el sistema guarda datos personales de terceros. Si la protección es el
comportamiento por defecto, un olvido no deja nada expuesto.

### IV. Monolito ordenado

- El sistema DEBE ser un solo proyecto que incluye pantallas renderizadas en el servidor, lógica y
  una base de datos relacional.
- El código DEBE respetar estas capas:
  - **Vistas**: delgadas; reciben la petición y responden.
  - **Servicios**: reglas de negocio y transacciones.
  - **Modelos**: datos y restricciones.
  - **Plantillas**: solo presentación.
- NO DEBE haber reglas de negocio en vistas ni en plantillas.

**Justificación**: un solo proyecto basta para una pequeña empresa, y las capas claras permiten
saber dónde está cada regla y probarla por separado.

### V. Simplicidad y comprensión

- DEBE usarse primero lo que ya trae el framework, antes de reinventarlo o añadir dependencias.
- Toda dependencia nueva DEBE justificarse por escrito.
- NO DEBEN crearse abstracciones "por si acaso".
- Todo el código, también el generado por IA, DEBE poder explicarse línea por línea.

**Justificación**: el código que nadie puede explicar no se puede mantener ni corregir con
seguridad.

### VI. Pruebas de lo que importa

- Cada regla de negocio DEBE tener al menos una prueba automática.
- Cada control de seguridad DEBE tener al menos una prueba automática: acceso sin sesión, permisos
  de administrador, bloqueo de cuenta y validación de archivos.
- Una tarea NO DEBE considerarse terminada hasta que sus pruebas pasan.

**Justificación**: las pruebas se concentran donde un fallo causa más daño: reglas de negocio y
seguridad.

### VII. Desarrollo con agentes verificable

- Al terminar cada tarea, el agente DEBE resumir qué cambió y por qué.
- Ningún cambio DEBE aceptarse sin revisión humana.
- Las propuestas del agente que se corrijan o descarten DEBEN anotarse para la sección "Cómo
  trabajé con la IA" del README.
- Los archivos del agente y de Spec Kit DEBEN versionarse en el repositorio.

**Justificación**: la responsabilidad sobre el código es humana, y el registro permite comprobar
cómo se usó la IA.

### VIII. Git como bitácora

- Los commits DEBEN ser pequeños y atómicos: uno por cambio lógico.
- Los mensajes DEBEN decir qué cambió, en español y con formato Conventional Commits. Ejemplo:
  `feat(contactos): validar DNI único`.
- El historial NO DEBE reescribirse.
- NO DEBEN versionarse `.env`, archivos subidos ni dependencias instaladas.

**Justificación**: un historial claro y completo muestra cómo evolucionó el proyecto y facilita
revisar o revertir un cambio.

### IX. Documentación como entregable

El README DEBE mantenerse actualizado con:

- Cómo levantar el proyecto paso a paso, incluida la creación de la base de datos y de un usuario
  de prueba.
- Las reglas de negocio y su porqué.
- Las decisiones principales: stack, modelo de datos, sesión persistente y seguridad.
- Cómo se trabajó con la IA.
- Qué se mejoraría con más tiempo.

**Justificación**: otra persona debe poder levantar, entender y evaluar el proyecto sin ayuda de
quien lo escribió.

## Convenciones del proyecto

- La interfaz y los mensajes al usuario DEBEN estar en español (Perú).
- Los nombres del dominio DEBEN ir en español (`contacto`, `telefono`, `correo`). Lo propio del
  framework sigue sus convenciones.
- Las fechas DEBEN guardarse con zona horaria y mostrarse en hora de Lima (`America/Lima`).

## Flujo de trabajo y criterios de aceptación

Una tarea está terminada solo cuando se cumple todo lo siguiente:

1. Las reglas de negocio que introduce están en la especificación con su justificación (I).
2. Sus pruebas automáticas existen y pasan (VI).
3. El agente resumió qué cambió y por qué, y una persona revisó el cambio (VII).
4. Las propuestas del agente corregidas o descartadas quedaron anotadas (VII).
5. El cambio está en commits atómicos con el formato acordado (VIII).
6. El README refleja el cambio, si afecta a alguno de sus contenidos obligatorios (IX).

## Governance

- **Prevalencia**: esta constitución prevalece sobre especificaciones, planes y tareas.
- **Conflictos**: si un plan o una tarea contradice la constitución, el agente DEBE detenerse y
  señalar el conflicto en lugar de seguir.
- **Enmiendas**: todo cambio a la constitución DEBE llevar versión semántica, fecha y motivo, y
  requiere revisión humana. El motivo se registra en el mensaje del commit que la modifica.
- **Versionado**:
  - MAJOR: se elimina o redefine un principio de forma incompatible.
  - MINOR: se añade un principio o una sección, o se amplía de forma sustancial.
  - PATCH: aclaraciones y correcciones de redacción que no cambian el significado.
- **Cumplimiento**: cada plan DEBE comprobarse contra estos principios antes de generar tareas, y
  cada revisión humana DEBE verificar que el cambio los respeta.

**Version**: 1.0.0 | **Ratified**: 2026-12-11 | **Last Amended**: 2026-12-11
