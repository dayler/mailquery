# M03 — Verificación del parámetro `matches` en el servidor MCP

- **Spec:** `docs/changes/search-matches.md` (contribuye sin completarla solo).
- **Ola / lote:** 3 / 1. **Rama del lote:** `feature/search-matches-batch-1`. **Rama del milestone:** `feature/search-matches-m03`, creada desde el tip de la rama del lote.
- **Commit base:** `a8addfb` (tip de `feature/search-matches-batch-1`). **Línea base de la suite:** `Ran 2086 tests`, `OK (skipped=8)`, exit 0 (`/tmp/mailquery-plan-logs/search-matches/m02-cov.log`); sin fallos conocidos, 8 saltos conocidos y el conteo de saltos SMOKE puede variar ±1.
- **Depende de:** M02 (`--matches` en `cli.build_parser()` y `search`). **Usado por:** ninguno (corre en paralelo con M04).
- **ACs:** AC-139 (servidor MCP: `tools/list` y `tools/call`).

## Objetivo

Verificar con la suite `UT-MCP-22` que el servidor MCP expone el parámetro booleano opcional `matches` exclusivamente en la herramienta `search` (derivado del parser CLI) y traduce `tools/call` de forma equivalente a la CLI.

## Alcance

- Confirmar que `mcp_server.tool_definitions(cli.build_parser())` y `mcp_server.build_argv` derivan automáticamente `matches` desde `search_parser` (si existiera cualquier discrepancia real en `mcp_server.py`, entregar nota de relevo fuera de ámbito al orquestador en lugar de editar fuera del ámbito).
- Crear `tests/test_mcp_matches.py` (≤ 1.050 líneas, sin tocar `tests/test_mcp_server.py`) con el grupo `UT-MCP-22`.

## Fuera de alcance

- Cambios en `src/mailquery/cli.py`, `src/mailquery/search.py` o `src/mailquery/matches.py` (M01–M02).
- Documentación `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` (M04).

## Ámbito de escritura

- `tests/test_mcp_matches.py` (nuevo, ≤ 1.050 líneas)
- `docs/plan/search-matches/M03-mcp-matches.md`
- `docs/plan/search-matches/evidence/M03.md`
- `docs/plan/search-matches/work/M03-handoff.md`
- `docs/plan/search-matches/work/M03-proposals.md`

## Especificación

Rangos de `docs/changes/search-matches.md` en commit `527b0e1`:

- `## Requerimiento` / `### Requerimientos` (opción CLI y parámetro MCP): líneas 44–45.
- `### Contrato de salida y ayuda` (descripción de `matches` en `tools/list`): líneas 81–84.
- `## Criterios de aceptación` (`AC-139`): línea 109.

## Puntos de entrada en el código

Tip del lote (solo lectura; localiza por nombre si alguna línea se movió):

- `src/mailquery/mcp_server.py` (598 líneas): `serve` (L105), `tool_definitions` (L120), `build_argv` (L135), `_tool_definition` (L226), `_parameter_schema` (L291).
- `tests/test_mcp_server.py`: helpers de servidor stdio y pruebas `test_ut_mcp_19_*` / `test_ut_mcp_20_*` (buscar con búsqueda acotada por nombre de método).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04:** los tests nuevos de MCP viven en `tests/test_mcp_matches.py` (≤ 1.050 líneas) para no hacer crecer `tests/test_mcp_server.py` (1.989 líneas totales).

## Fases

**Tabla: Fases de M03**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Escribir y pasar `UT-MCP-22.01`…`UT-MCP-22.05` en `tests/test_mcp_matches.py` | 🟢 |
| 2 | Ejecutar suite completa, cobertura de `mcp_server.py` y escribir evidencia y propuestas | 🟢 |

## Tests

Nuevo grupo en `tests/test_mcp_matches.py` (próximo ID libre `UT-MCP-22`):

- `UT-MCP-22.01` (P): `tools/list` expone `matches` en `search.inputSchema.properties` con `type: "boolean"`, no está en `required`, su `description` coincide exactamente con el texto de ayuda de `--matches` en `search --help`, y ninguna otra herramienta (`new`, `show`, `attachment`, `mailboxes`, `doctor`) expone `matches`.
- `UT-MCP-22.02` (P): `build_argv("search", {"since": "2mo", "text": ["admin.webcasts.com"], "matches": True})` devuelve los argumentos equivalentes a `mailquery search --since=2mo --text=admin.webcasts.com --matches`.
- `UT-MCP-22.03` (P): `build_argv("search", {"since": "2mo", "text": ["admin.webcasts.com"], "matches": False})` omite `--matches`.
- `UT-MCP-22.04` (N): `build_argv("search", {"since": "2mo", "text": ["foo"], "matches": "yes"})` falla con `E_USAGE` (tipo incorrecto) y pasar `matches: True` a `new`/`show` falla con `E_USAGE` (parámetro desconocido).
- `UT-MCP-22.05` (P): `tools/call` sobre el servidor MCP real (o con `SubprocessToolRunner` aislado en `HOME`/`USERPROFILE` temporal) a `search` con `matches: true` + `text` devuelve `matches[]` en el payload JSON compacto, y `matches: true` sin `text` devuelve error `E_USAGE`.

Comando unitario: `tests.test_mcp_matches`.

## Documentación

Ninguna (M04).

## Actualizaciones de spec

En `work/M03-proposals.md`: proponer quitar la marca `[pendiente]` de `UT-MCP-22` en `docs/tests/mcp-server.md` (registrado en Fase 0), añadir `tests/test_mcp_matches.py` en la fila `UT-MCP` de `docs/tests/TEST-CATALOG.md` y actualizar `docs/tests/acceptance-matrix.md` para `AC-139`.

## Gates

Ver `RULES.md`:

- Grupos en solitario: `tests.test_mcp_matches` y `tests.test_mcp_server`.
- Suite completa dirigida a log (sin nuevos fallos respecto a la línea base).
- Cobertura de `src/mailquery/mcp_server.py` ≥ 85 %.
- `git diff --check feature/search-matches-batch-1...HEAD && git diff --stat feature/search-matches-batch-1...HEAD`.

## Evidencia

La de `RULES.md`, confirmando además que `tests/test_mcp_server.py` no fue modificado.

## Definition of Done

- `UT-MCP-22.01`…`UT-MCP-22.05` en verde; suite completa sin regresiones; cobertura ≥ 85 %.
- `evidence/M03.md` y `work/M03-proposals.md` comprometidos en `feature/search-matches-m03`.

## Registro de progreso

**Tabla: Registro de progreso de M03**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-02 | 1 | `tests/test_mcp_matches.py` (5 tests, `UT-MCP-22.01`–`.05`) en verde; `matches` se deriva automáticamente de `search_parser` en `tools/list` y `build_argv`, sin discrepancia en `mcp_server.py`. |
| 2026-12-02 | 2 | Suite `Ran 2092`, `OK (skipped=9)`, exit 0; cobertura de `mcp_server.py` 93.8 %; evidencia y propuestas escritas. Sin cambios en `src/` ni en `tests/test_mcp_server.py`. |
