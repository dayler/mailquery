# M04 — Parámetro `since` obligatorio en el servidor MCP

- **Spec:** `docs/changes/search-max-age.md` (completa la implementación junto con M01–M03).
- **Ola / lote:** 3 / 1. **Rama de lote:** `feature/search-max-age-batch-1`. **Rama de milestone:** `feature/search-max-age-m04`, creada desde la punta de la rama de lote.
- **Commit base:** `eb00f3b` (punta de `feature/search-max-age-batch-1` al lanzar; incluye M01 y M02 integrados).
- **Baseline de la suite:** sobre la punta del lote `eb00f3b`: **2004 tests, failures=3, skipped=9** — los únicos fallos son los transitorios de MCP que este milestone cierra: `test_ut_mcp_09_02_invalid_config_is_fixed_without_restart`, `test_ut_mcp_13_01_call_waits_for_a_lock_held_two_seconds`, `test_ut_mcp_13_02_invalid_lock_config_reaches_each_call` (todos en `tests/test_mcp_server.py`). Detalle en `/tmp/mailquery-plan-logs/search-max-age/batch1-after-m02.log`.
- **Depende de:** M02 (`--since` con `required=True` en `cli.py` y validación de `E_TIME_OUT_OF_RANGE`). **Usado por:** ninguno.
- **ACs:** AC-127.

## Objetivo

Hacer que el servidor MCP derive automáticamente opciones obligatorias del parser de la CLI (`action.required`), incluya `since` en `required` del esquema de `search`, rechace llamadas sin `since` con `E_USAGE` sin proceso hijo, y propague `E_TIME_OUT_OF_RANGE` cuando `since` exceda `[search].max_age`.

## Alcance

- En `src/mailquery/mcp_server.py`:
  - En `_tool_definition()`: cuando una opción de `subparser._actions` tiene `getattr(action, "required", False)` verdadero, añadir su `name` a `required` en `inputSchema`.
  - En `build_argv()`: validar todos los parámetros presentes en `required` (distintos de `"uid"`), lanzando `_usage(tool, name, f"the {name} parameter is required")` si faltan en `arguments`, antes de invocar cualquier proceso hijo.
- En `tests/test_mcp_server.py`:
  - Añadir el grupo `UT-MCP-20` (cubre AC-127).
  - Actualizar todas las llamadas existentes a la herramienta MCP `search` que omitieran `since`.
- En `tests/test_smoke.py`:
  - Actualizar la llamada MCP a `search` (línea 1206) para incluir `since`.

## Fuera de alcance

- Cambios en `cli.py`, `search.py`, `config.py`, `errors.py` o documentación (cubiertos en M01–M03).

## Alcance de escritura

- `src/mailquery/mcp_server.py`
- `tests/test_mcp_server.py`
- `tests/test_smoke.py` (llamada MCP)
- `docs/plan/search-max-age/M04-mcp-since-required.md`
- `docs/plan/search-max-age/evidence/M04.md`
- `docs/plan/search-max-age/work/M04-handoff.md`
- `docs/plan/search-max-age/work/M04-proposals.md`

## Especificación

Rangos de `docs/changes/search-max-age.md` en el commit `1651653`:

- `### Requerimientos` (`RF-96`, puntos "Sin anulación por CLI ni MCP" y "Servidor MCP", líneas 52 y 55)
- `## Criterios de aceptación` (`AC-127`, línea 108)

## Puntos de entrada en el código

En el commit `1651653` (localizar por nombre si la línea se movió):

- `src/mailquery/mcp_server.py`: `build_argv()` (líneas 126–198), `_tool_definition()` (líneas 211–263).
- `tests/test_mcp_server.py`: último grupo `UT-MCP-19`.
- `tests/test_smoke.py`: llamada MCP a `search` (línea 1206).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-05.** `_tool_definition()` y `build_argv()` se generalizan para incluir y validar cualquier opción del parser con `action.required == True` (no solo el posicional `uid`), cumpliendo RF-85 sin lógica ad-hoc por nombre de parámetro.

## Fases

**Tabla: Fases de M04**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Generalizar opciones `required` en `_tool_definition()` y `build_argv()` de `mcp_server.py` | 🟢 |
| 2 | Añadir `UT-MCP-20`, actualizar llamadas existentes de `search` en `tests/test_mcp_server.py` y la llamada MCP en `tests/test_smoke.py` | 🟢 |
| 3 | Correr gates locales, cobertura y escribir propuestas/evidencia | 🟢 |

## Tests

- **Nuevo grupo `UT-MCP-20` (`tests/test_mcp_server.py`, cubre AC-127):**
  - `UT-MCP-20.01`: `tools/list` incluye `"since"` en `inputSchema.required` de `search` con tipo `"string"`, y no expone ningún parámetro de anulación de `max_age`.
  - `UT-MCP-20.02`: `tools/call` a `search` sin `since` devuelve `E_USAGE` en JSON compacto sin lanzar proceso hijo.
  - `UT-MCP-20.03`: `tools/call` a `search` con `since` anterior a `[search].max_age` devuelve `E_TIME_OUT_OF_RANGE` en JSON compacto.
  - `UT-MCP-20.04`: `tools/call` a `search` con `{"since": "2w"}` funciona y las demás herramientas (`new`, `mailboxes`, `doctor`) no requieren `since`.
- **Comando del grupo (con `PYTHON="$(git rev-parse --git-common-dir)/../.venv/bin/python"`):** `"$PYTHON" -B -m unittest discover -s tests -t . -v -k ut_mcp_20`

## Documentación

Ninguna (la cubre M03).

## Actualizaciones de spec propuestas

Proponer en `work/M04-proposals.md`:

- Fila `RC-04` (`RF-85` en `06-requisitos-funcionales.md`) lista para conciliar.
- Nuevo grupo `UT-MCP-20` en `docs/tests/mcp-server.md` y en `docs/tests/acceptance-matrix.md` (AC-127).

## Gates

Con `PYTHON="$(git rev-parse --git-common-dir)/../.venv/bin/python"` (ver `RULES.md`):

- `"$PYTHON" -B -m unittest discover -s tests -t . -v -k ut_mcp_20`
- Suite completa en verde (sin fallos transitorios pendientes) redirigida a `/tmp/mailquery-plan-logs/search-max-age/m04-suite.log`.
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
| 2026-12-01 | 1–3 🟢 | Implementadas las fases 1–2 (D-05: `_tool_definition()` y `build_argv()` generalizados para toda opción con `action.required == True`; `UT-MCP-20.01–.04` añadidos y llamadas sin `since` actualizadas) y 3 (gates). Suite completa `Ran 2008 tests, OK (skipped=9), exit 0`; los 3 transitorios del baseline en verde. Evidencia, propuestas y entrega en `evidence/M04.md`, `work/M04-proposals.md` y `work/M04-handoff.md`. |
