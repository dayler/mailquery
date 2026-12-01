# M04 — Parámetro `since` obligatorio en el servidor MCP

- **Spec:** `docs/changes/search-max-age.md` (completa la implementación junto con M01–M03).
- **Ola / lote:** 3 / 1. **Rama de lote:** `feature/search-max-age-batch-1`. **Rama de milestone:** `feature/search-max-age-m04`, creada desde la punta de la rama de lote.
- **Commit base:** (inyectado por el orquestador al lanzar; cópialo aquí en tu primer commit). **Baseline de la suite:** (inyectado por el orquestador al lanzar, con fallos y skips conocidos; cópialo aquí).
- **Depende de:** M02 (`--since` con `required=True` en `cli.py` y validación de `E_TIME_OUT_OF_RANGE`). **Usado por:** ninguno.
- **ACs:** AC-127.

## Objetivo

Hacer que el servidor MCP derive automáticamente opciones obligatorias del parser de la CLI (`action.required`), incluya `since` en `required` del esquema de `search`, rechace llamadas sin `since` con `E_USAGE` sin proceso hijo, y propague `E_TIME_OUT_OF_RANGE` cuando `since` exceda `[search].max_age`.

## Alcance

- En `src/mailquery/mcp_server.py`:
  - En `_tool_definition()`: cuando una opción de `subparser._actions` tiene `getattr(action, "required", False)` verdadero, añadir su `name` a `required` en `inputSchema`.
  - En `_build_argv()`: validar todos los parámetros presentes en `required` (distintos de `"uid"`), lanzando `_usage(tool, name, f"the {name} parameter is required")` si faltan en `arguments`, antes de invocar cualquier proceso hijo.
- En `tests/test_mcp_server.py`:
  - Añadir el grupo `UT-MCP-20` (cubre AC-127).
  - Actualizar cualquier llamada existente a la herramienta MCP `search` en `tests/test_mcp_server.py` que omitiera `since`.

## Fuera de alcance

- Cambios en `cli.py`, `search.py`, `config.py`, `errors.py` o documentación (cubiertos en M01–M03).

## Alcance de escritura

- `src/mailquery/mcp_server.py`
- `tests/test_mcp_server.py`
- `docs/plan/search-max-age/M04-mcp-since-required.md`
- `docs/plan/search-max-age/work/M04-handoff.md`
- `docs/plan/search-max-age/work/M04-proposals.md`

## Especificación

Rangos de `docs/changes/search-max-age.md`:

- `### Requerimientos` (`RF-96`, punto "Servidor MCP" y "Sin anulación por CLI ni MCP", líneas 52–56)
- `## Criterios de aceptación` (`AC-127`, línea 109)

## Puntos de entrada en el código

En el commit `c1aeb78` (localizar por nombre si la línea se movió):

- `src/mailquery/mcp_server.py`: `_build_argv()` (líneas 140–198), `_tool_definition()` (líneas 211–263).
- `tests/test_mcp_server.py`: último grupo `UT-MCP-19`.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-05.** `_tool_definition()` y `_build_argv()` se generalizan para incluir y validar cualquier opción del parser con `action.required == True` (no solo el posicional `uid`), cumpliendo RF-85 sin lógica ad-hoc por nombre de parámetro.

## Fases

**Tabla: Fases de M04**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Generalizar opciones `required` en `_tool_definition()` y `_build_argv()` de `mcp_server.py` | ⚪ |
| 2 | Añadir `UT-MCP-20` y actualizar llamadas existentes de `search` en `tests/test_mcp_server.py` | ⚪ |
| 3 | Correr gates locales, cobertura y escribir propuestas/evidencia | ⚪ |

## Tests

- **Nuevo grupo `UT-MCP-20` (`tests/test_mcp_server.py`, cubre AC-127):**
  - `UT-MCP-20.01`: `tools/list` incluye `"since"` en `inputSchema.required` de `search` con tipo `"string"`, y no expone ningún parámetro de anulación de `max_age`.
  - `UT-MCP-20.02`: `tools/call` a `search` sin `since` devuelve `E_USAGE` en JSON compacto sin lanzar proceso hijo.
  - `UT-MCP-20.03`: `tools/call` a `search` con `since` anterior a `[search].max_age` devuelve `E_TIME_OUT_OF_RANGE` en JSON compacto.
  - `UT-MCP-20.04`: `tools/call` a `search` con `{"since": "2w"}` funciona y las demás herramientas (`new`, `mailboxes`, `doctor`) no requieren `since`.
- **Comando del grupo:** `python3 -B -m unittest discover -s tests -t . -v -k ut_mcp_20`

## Documentación

Ninguna (la cubre M03).

## Actualizaciones de spec propuestas

Proponer en `work/M04-proposals.md`:

- Fila `RC-04` (`RF-85` en `06-requisitos-funcionales.md`) lista para conciliar.
- Nuevo grupo `UT-MCP-20` en `docs/tests/mcp-server.md` y en `docs/tests/acceptance-matrix.md` (AC-127).

## Gates

- `python3 -B -m unittest discover -s tests -t . -v -k ut_mcp_20`
- Suite completa en verde redirigida a `/tmp/mailquery-plan-logs/search-max-age/m04-suite.log`.
- Cobertura en `src/mailquery/mcp_server.py`.
- `git diff --check feature/search-max-age-batch-1...HEAD`

## Datos brutos de evidencia

Los indicados en la sección "Evidencia bruta" de `RULES.md`.

## Definition of Done

- `since` figura en `required` de la herramienta `search` en `tools/list`, derivado automáticamente del parser.
- Llamadas sin `since` devuelven `E_USAGE` sin proceso hijo; llamadas con `since` fuera de `max_age` devuelven `E_TIME_OUT_OF_RANGE`.
- `UT-MCP-20` y la suite completa pasan en verde; cobertura ≥ 85 %; `git diff --check` limpio.

## Registro de progreso

**Tabla: Registro de progreso de M04**

| Fecha | Fase | Nota |
|---|---|---|
