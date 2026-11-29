# M05 — Servidor MCP y documentación de interfaces

- **Unidad:** `docs/changes/agrupar-por-conversacion.md` (la completa junto con M04).
- **Oleada / lote:** 3 / 2. **Rama del lote:** `feature/agrupar-por-conversacion-lote-2`. **Rama del milestone:** `feature/agrupar-por-conversacion-m05`, creada desde el tip de la rama del lote (con el lote 1 integrado).
- **Commit base:** `71cff07` (tip de `feature/agrupar-por-conversacion-lote-2`). **Línea base de la suite:** `develop` en `e549de4`: 1717 tests, OK (skipped=8); el tip del lote 1 da 1736.
- **Directorio de logs:** `/tmp/mailquery-logs/agrupar-por-conversacion/M05/` (desviación de entorno: el sandbox deniega `../mailquery-logs`; ver `REGISTRO.md`).
- **Depende de:** M03 (núcleo, CLI, `SKILL.md` y READMEs), integrado en el lote 1. **Lo usan:** nadie.
- **ACs:** criterios sin ID de `tools/list` en el servidor MCP y documentos consumidores (`docs/INTERFACES.md`, verificación de `SKILL.md` y READMEs).

## Objetivo

Verificar que el servidor MCP expone `conversation_id` y `thread` en `tools/list` y `tools/call`, actualizar `docs/INTERFACES.md` con el contrato de `conversation_id` y `--group-by thread`, y añadir `DOC-20` para fijar la documentación de hilos.

## Alcance

- `tests/test_mcp_server.py`: grupo nuevo `UT-MCP-14` verificando `tools/list` (`fields` de `search`, `new` y `show` incluyen `conversation_id` tras `message_id`; `group_by` de `search` incluye `thread` al final) y `tools/call` (`search` con `group_by: ["thread"]` y `fields: ["conversation_id"]`, y `show` con `fields: ["conversation_id"]`).
- `docs/INTERFACES.md`: añadir `conversation_id: str | None` a `MessageRow`, añadir `conversation_id` tras `message_id` en el contrato de `search`/`new`/`show` y añadir `thread` a `--group-by` (con omisión de `conversation_id` en las filas de grupo y grupo `"thread": null` al final).
- `tests/test_integration.py`: grupo nuevo `DOC-20` verificando que `skills/mailquery/SKILL.md`, `README.md` y `README.es.md` documentan `--group-by thread`, la omisión de `conversation_id` en sus filas y el ejemplo con `--group-by thread --limit 1 --fields mailbox` (y `--include-mailbox` / truncado a 50 hilos en la skill).

## Fuera de alcance

- `src/mailquery/mcp_server.py` (por RF-85 toma las descripciones del parser de `cli.py`; si un test descubre un fallo en `mcp_server.py`, releva al orquestador).
- `docs/prd/` y `docs/changes/agrupar-por-conversacion.md` (los edita el orquestador en el cierre).
- `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` (actualizados en M03).

## Alcance de escritura

`tests/test_mcp_server.py`, `docs/INTERFACES.md`, `tests/test_integration.py`; este archivo, `docs/plan/agrupar-por-conversacion/work/M05-handoff.md`, `docs/plan/agrupar-por-conversacion/work/M05-propuestas.md`, `docs/plan/agrupar-por-conversacion/work/M05-evidencia.md`.

## Especificación

Rangos de `docs/changes/agrupar-por-conversacion.md` en el commit `cff21c8` (encabezado y líneas):

- "Extracción en cada backend y contrato de `MessageRow`": 113-123.
- "Ayuda, servidor MCP, skill y README": 187-192.
- "Criterios de aceptación": criterios sin ID (234, 236).
- "Documentos consumidores": 292-310.

## Puntos de entrada en el código

Commit `cff21c8`; si la línea se movió, búscala por el nombre.

- `tests/test_mcp_server.py`: `UT-MCP-01` a `UT-MCP-13`, comprobación de `fields` en `tools/list` (328-329).
- `docs/INTERFACES.md`: `MessageRow` y secciones de `search`, `new`, `show` y `--group-by` (640-2504; localizar por búsqueda en el archivo).
- `tests/test_integration.py`: grupos `DOC-18`, `DOC-19`.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- Sin decisiones adicionales: `mcp_server.py` deriva `tools/list` del parser de `cli.py` por RF-85.

## Fases

**Tabla: Fases de M05**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Escribir `UT-MCP-14` en `tests/test_mcp_server.py` | 🟢 |
| 2 | Actualizar `docs/INTERFACES.md` | 🟢 |
| 3 | Escribir `DOC-20` en `tests/test_integration.py` | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `UT-MCP-14 — conversation_id y thread en el servidor MCP` en `tests/test_mcp_server.py` (Requisitos: RF-68, RF-69, RF-70, RF-85); definición en `docs/tests/mcp-server.md`, detrás de `UT-MCP-13`:

- **.01 P.** `tools/list`: la descripción de `fields` de `search`, `new` y `show` incluye `conversation_id` justo después de `message_id`, y la descripción de `group_by` de `search` incluye `thread` al final de la lista de claves (`from, domain, mailbox, account, day, week, month, thread`).
- **.02 P.** `tools/call`: `search` con `group_by: ["thread"]` devuelve `groups[]` agrupado por `thread`; `search` con `fields: ["conversation_id"]` y `show` con `fields: ["conversation_id"]` devuelven `conversation_id`.

Grupo nuevo `DOC-20 — Documentación de conversation_id y --group-by thread` en `tests/test_integration.py` (Requisitos: RF-73, AC-82, AC-83); definición en `docs/tests/docs-packaging.md`, detrás de `DOC-19`:

- **.01 P.** `skills/mailquery/SKILL.md` documenta `--group-by thread`, la omisión de `conversation_id` en las filas de grupo, el ejemplo `--group-by thread --limit 1 --fields mailbox`, `--include-mailbox` para incluir enviados y el truncado al pasar de 50 hilos.
- **.02 P.** `README.md` y `README.es.md` documentan `conversation_id` (en el orden canónico de `search`/`new` y `show`), `thread` en `--group-by` (con omisión de `conversation_id` en las filas) y un ejemplo con `--group-by thread`.

Tests que cambian: ninguno. Comandos: `-k ut_mcp_14`, `-k doc_20`.

## Documentación

`docs/INTERFACES.md` (en español, siguiendo la excepción de `docs/` en `CLAUDE.md` y el idioma del documento existente, con títulos `**Tabla: <título>**` en toda tabla añadida o modificada).

## Actualizaciones de la unidad

Propón al orquestador:

- Quitar `[pendiente]` de `UT-MCP-14` y `DOC-20` en `docs/tests/`.
- Marcar `docs/INTERFACES.md` como `actualizado` en "Documentos consumidores".
- Marcar `RC-18` (AC-82…AC-84) como `implementado` cuando M04 también haya cerrado.

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_mcp_14`, `-k doc_20`, `-k test_mcp_server`, `-k doc_14`, `-k doc_15`, `-k test_tc_03`, `git diff --check`.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: confirmación de que toda tabla añadida o modificada en `docs/INTERFACES.md` lleva título `**Tabla: <título>**`.

## Definition of Done

- `UT-MCP-14` y `DOC-20` pasan solos y en la suite.
- `docs/INTERFACES.md` refleja `conversation_id` y `--group-by thread` en español y cumple la regla de títulos de tabla de `CLAUDE.md`.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Fases en 🟢; `work/M05-propuestas.md` y `work/M05-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M05**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | `UT-MCP-14.01` y `.02` en `tests/test_mcp_server.py`, con el runner sobre el store sintético. |
| 2026-11-29 | 2 | `docs/INTERFACES.md`: `conversation_id` en `MessageRow`, en las filas canónicas y en `show`, y `thread` con su grupo `null` y la omisión en las filas. |
| 2026-11-29 | 3 | `DOC-20.01` y `.02` en `tests/test_integration.py`, sobre la skill y los dos README. |
| 2026-11-29 | 4 | Gates verdes: `test_tc_03`, `doc_14`, `doc_15` y la suite completa; evidencia y propuestas confirmadas. |
