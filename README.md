# Gestor de contactos

Sistema web para que una pequeña empresa gestione sus clientes y proveedores, con acceso controlado, advertencia de
contactos repetidos y registro de cada cambio.

> **En desarrollo.** El avance está en [tasks.md](specs/001-gestor-contactos/tasks.md).

## Cómo levantar el proyecto

Los pasos completos, con Docker o con un PostgreSQL propio, están en
[quickstart.md](specs/001-gestor-contactos/quickstart.md). Se pasarán aquí al terminar la implementación.

## Reglas de negocio

Cada regla y su porqué están en la [especificación](specs/001-gestor-contactos/spec.md).

## Decisiones principales

- [Plan técnico](specs/001-gestor-contactos/plan.md)
- [Decisiones y alternativas descartadas](specs/001-gestor-contactos/research.md)
- [Modelo de datos](specs/001-gestor-contactos/data-model.md)

## Cómo trabajé con la IA

El proyecto se desarrolla con Claude Code y Spec Kit: constitución, especificación, plan, tareas e implementación.
El agente propone y una persona decide. Estas son las propuestas que se corrigieron o descartaron:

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

También hubo correcciones en el otro sentido. Al comparar el plan con la especificación, el agente se detuvo y señaló
cinco contradicciones; por ejemplo, el plan exigía un DNI único cuando la especificación ya permitía repetir el
documento con una advertencia.

## Qué mejoraría con más tiempo

Pendiente.
