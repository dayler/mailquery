# M03 — Parámetros `not_from` y `not_subject` en el servidor MCP

- **Unidad:** `docs/changes/filtros-de-exclusion.md` (contribuye sin completarla sola).
- **Oleada / lote:** 2 / 1. **Rama del lote:** `feature/filtros-de-exclusion-lote-1`. **Rama del milestone:** `feature/filtros-de-exclusion-m03`, creada desde el tip del lote.
- **Commit base:** `c4e8ff9` (tip de `feature/filtros-de-exclusion-lote-1`, con M01 integrado). **Línea base de la suite:** 1976 tests, `OK (skipped=8)`, 0 fallos, en `c4e8ff9`.
- **Depende de:** M01 (opciones `--not-from` y `--not-subject` en el parser de `search`). **Lo usan:** —.
- **ACs:** AC-122 (MCP).

## Objetivo

Verificar (y ajustar solo si el generador de esquemas lo requiere) que el servidor MCP expone `not_from` y `not_subject` en `search` con el tipo y las descripciones exactas de "Ayuda", los omite en `new` y traduce las llamadas `tools/call` a las opciones CLI equivalentes.

## Alcance

- Comprobar que `tool_definitions` y `build_argv` en `src/mailquery/mcp_server.py` generan automáticamente:
  - En `search`: `not_from` y `not_subject` opcionales, `type: "array"`, `items: {"type": "string"}`, con las descripciones literales de "Ayuda" de la unidad.
  - En `new` (y resto de herramientas): sin `not_from` ni `not_subject`.
  - Traducción de `{"since": "2w", "not_from": ["jira"], "not_subject": ["weekly report"]}` a `["search", "--since=2w", "--not-from=jira", "--not-subject=weekly report"]` (orden según esquema del parser).
- Si `src/mailquery/mcp_server.py` requiriera algún ajuste mínimo para cumplir AC-122, aplicarlo respetando el contrato general del generador.
- Añadir el grupo `UT-MCP-19` en `tests/test_mcp_server.py`.

## Fuera de alcance

- Cambios en `src/mailquery/cli.py` o `src/mailquery/search.py` (M01).
- Tests de Outlook/plugins (M02) y documentación (M04).
- Edición de `docs/tests/`, `docs/changes/` y `docs/prd/` (orquestador).

## Alcance de escritura

- `tests/test_mcp_server.py`
- `src/mailquery/mcp_server.py` (solo si el generador necesitara ajuste)
- `docs/plan/filtros-de-exclusion/M03-mcp.md`
- `docs/plan/filtros-de-exclusion/work/M03-evidencia.md`
- `docs/plan/filtros-de-exclusion/work/M03-propuestas.md`
- `docs/plan/filtros-de-exclusion/work/M03-handoff.md`

## Especificación

Rangos de `docs/changes/filtros-de-exclusion.md` en el commit `cff21c8`:

- Condición "Opciones" de RF-95: línea 60.
- `### Ejemplos` (llamada MCP) y `### Ayuda`: líneas 83–109.
- AC-122: línea 143.

## Puntos de entrada en el código

En el commit `cff21c8` (si las líneas se movieron, localizar por nombre):

- `src/mailquery/mcp_server.py`: `tool_definitions` (L111), `build_argv` (L126), `_tool_definition` (L200).
- `tests/test_mcp_server.py`: `UT-MCP-03` (L287–L355) como referencia de aserciones sobre `tools/list` y `build_argv`.

## Refactors previos

Ninguno.

## Decisiones aplicables

Ninguna específica más allá de la generación automática desde el parser (RF-85).

## Fases

**Tabla: Fases de M03**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Verificar esquema y traducción de `not_from`/`not_subject` en `mcp_server.py` (ajustar solo si hace falta) | 🟢 sin cambios en `src/` |
| 2 | Escribir `UT-MCP-19` en `tests/test_mcp_server.py` | 🟢 |
| 3 | Gates locales, cobertura (si se tocó `src/`), `work/M03-evidencia.md` y `work/M03-propuestas.md` | 🟢 |

## Tests

ID confirmado en la fase 0 (D-10): `UT-MCP-19` (el provisional `UT-MCP-14` estaba ocupado por `agrupar-por-conversacion`).

- **`UT-MCP-19` (`tests/test_mcp_server.py`, catálogo `docs/tests/mcp-server.md`, requisito RF-95; comando `-k ut_mcp_19`):**
  - `.01` (P, AC-122): en `tools/list`, `search` expone `not_from` y `not_subject` opcionales de tipo `array` de `string` con las descripciones literales de "Ayuda" de la unidad.
  - `.02` (N, AC-122): `new` (y el resto de herramientas distintas de `search`) no exponen `not_from` ni `not_subject`; pasarlos a `new` en `tools/call` da `E_USAGE`.
  - `.03` (P, AC-122): `build_argv` y `tools/call` para `search` con `{"since": "2w", "not_from": ["jira"], "not_subject": ["weekly report"]}` generan `--since=2w`, `--not-from=jira` y `--not-subject=weekly report`, y una llamada con `not_from` de tipo no `array` da `E_USAGE`.

## Documentación

Ninguna.

## Actualizaciones de la unidad

Proponer en `work/M03-propuestas.md`:

- Quitar `[pendiente]` de `UT-MCP-19` en `docs/tests/mcp-server.md`.
- Marcar `docs/tests/mcp-server.md` como `actualizado` en "Documentos consumidores".

## Gates

Comandos de `REGLAS.md` para:

- `-k ut_mcp_19`, `-k test_tc_03`.
- Suite completa (y cobertura sobre `src/mailquery/mcp_server.py` si se modificó).
- `git diff --check <base del lote>` y `git diff --stat <base del lote>`.

## Datos de evidencia cruda

Los de la sección "Evidencia cruda" de `REGLAS.md`.

## Definición de terminado

- Todas las fases de M03 en 🟢.
- `UT-MCP-19` y `-k test_tc_03` verdes; suite completa sin fallos nuevos frente a la línea base.
- `work/M03-evidencia.md` y `work/M03-propuestas.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M03**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | `tool_definitions` y `build_argv` ya generan `not_from`/`not_subject` desde el parser: `action="append"` ⇒ `array` de `string`, `help` ⇒ descripción literal de "Ayuda". No hizo falta tocar `src/mailquery/mcp_server.py`. |
| 2026-11-29 | 2 | `UT-MCP-19.01`–`.03` escritos y verdes por separado. |
| 2026-11-29 | 3 | `-k ut_mcp_19` y `-k test_tc_03` verdes; suite 1979 tests `OK (skipped=9)`; `git diff --check` limpio. Evidencia y propuestas confirmadas. |
