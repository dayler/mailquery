# M02 — CLI `--text-any`, ayuda y MCP `text_any`

- **Especificación:** `docs/changes/search-text-any.md` (completa la implementación de la unidad junto con M01 y M03).
- **Ola / lote:** 2 / 1. **Rama de lote:** `feature/search-text-any-batch-1`. **Rama de milestone:** `feature/search-text-any-m02`, creada desde el tip de la rama de lote (con M01 ya integrado).
- **Commit base:** `c8b93e1` (tip de `feature/search-text-any-batch-1`, con M01 ya integrado). **Línea base de suite:** `develop` daba `Ran 2013 tests` / `OK (skipped=8)`, exit 0 (log `/tmp/mailquery-plan-logs/search-text-any/baseline-suite.log`); el lote añade 13 casos `UT-SR-25` y 4 `DOC-27`, así que el total esperado es 2030, sin fallos conocidos. Los saltos de los smoke tests pueden variar entre 8 y 9 según el buzón local real; no es una regresión.
- **Depende de:** M01 (`Filters.text_any` y motor de escaneo). **Usado por:** —.
- **ACs:** AC-133 (CLI `E_USAGE`, esquema y llamadas MCP `text_any`, ayuda `search --help`).

## Objetivo

Exponer `--text-any` únicamente en `mailquery search`, actualizar `search --help` y `SERVER_INSTRUCTIONS` del servidor MCP con la guía anti-inflado de contexto, y verificar el contrato CLI y MCP con `UT-MCP-21`.

## Alcance

- Refactor previo preservador de comportamiento: extraer `_SEARCH_EPILOG` (y epílogos de comandos si conviene) de `src/mailquery/cli.py` a `src/mailquery/cli_help.py` para que `src/mailquery/cli.py` (3,423 líneas, legacy) no crezca.
- En `src/mailquery/cli.py`: añadir `--text-any` (`action="append"`, `metavar="PATTERN"`, texto de ayuda literal de la especificación) solo en `search_parser`; actualizar el texto `help` de `--text` para referenciar `--text-any` (OR/sinónimos en una sola llamada, cumpliendo `RF-97` sobre el esquema MCP de `text` y `text_any`); pasar `text_any=tuple(args.text_any or ())` en `_build_filters()`.
- En `src/mailquery/cli_help.py`: actualizar `Matching:` (semántica OR de `--text-any` y combinación AND con `--text`), `Examples:` (ejemplo con `--since 2mo --text "*example.com*" --text-any password --text-any contrase`) y `Notes:` (agrupar sinónimos con `--text-any`, mantener `--limit` acotado o usar `--count`/`--group-by`, pasar a `show` cuando hay pocos candidatos).
- En `src/mailquery/mcp_server.py`: actualizar `SERVER_INSTRUCTIONS` para incluir `text_any` (sinónimos en una sola llamada) y la pauta anti-inflado de contexto; verificar que `tool_definitions()` y `build_argv()` derivan y traducen `text_any` automáticamente.
- En `tests/test_cli.py` (líneas 417–421): actualizar in-place (sin incrementar el total de líneas del archivo legacy) los fragmentos literales de `search --help` que cambien al actualizar `Matching:` en `_SEARCH_EPILOG`.
- Añadir `UT-MCP-21` en `tests/test_mcp_text_any.py` cubriendo CLI (`E_USAGE` en otros subcomandos, ejecución CLI con `--text` + `--text-any`, `search --help`) y MCP (`tools/list`, `tools/call`, `build_argv`, validación de tipos).

## Fuera de alcance

- Motor de filtrado de cuerpos en `search.py` (M01).
- `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `DOC-27` (M03).
- Edición directa de `docs/changes/search-text-any.md`, `docs/tests/*` y `docs/prd/*` (orquestador).

## Alcance de escritura

- `src/mailquery/cli.py`
- `src/mailquery/cli_help.py` (nuevo, ≤ 800 líneas)
- `src/mailquery/mcp_server.py` (actualmente 594 líneas, mantener ≤ 800)
- `tests/test_mcp_text_any.py` (nuevo, ≤ 1,050 líneas)
- `tests/test_cli.py` (actualización puntual in-place de líneas 419–420; mantener ≤ 4,573 líneas)
- `docs/plan/search-text-any/M02-cli-ayuda-mcp-text-any.md`
- `docs/plan/search-text-any/evidence/M02.md`
- `docs/plan/search-text-any/work/M02-handoff.md`
- `docs/plan/search-text-any/work/M02-proposals.md`

## Especificación

Rangos de `docs/changes/search-text-any.md` (unidad aprobada):

- `### Requerimientos` (`RF-97`, opción CLI, parámetro MCP y guía anti-inflado): líneas 37–44 y 50.
- `### Ayuda y contrato MCP` (texto literal de `--text-any`, `Examples` y `Notes`): líneas 54–59.
- `## Criterios de aceptación` (`AC-133`): líneas 83–84.

## Puntos de entrada en el código

Referencias al commit `4dcb1a4` (reubicar por nombre si la línea cambió):

- `src/mailquery/cli.py`: `_SEARCH_EPILOG` (líneas 230–285), `build_parser()` opción `--text` en `search_parser` (líneas 551–559), `_build_filters()` (líneas 2287–2322).
- `src/mailquery/mcp_server.py`: `SERVER_INSTRUCTIONS` (líneas 30–34), `build_argv()` (líneas 131–209), `_parameter_schema()` (líneas 287–308).
- `tests/test_cli.py`: aserciones sobre `Matching:` de `search --help` (líneas 417–421).

## Refactors previos

- Extraer `_SEARCH_EPILOG` (y epílogos adyacentes si es necesario) de `src/mailquery/cli.py` a `src/mailquery/cli_help.py`, re-exportando `_SEARCH_EPILOG` en `cli.py` por compatibilidad con tests existentes.
- Justificación: `src/mailquery/cli.py` tiene 3,423 líneas (por encima del tope legacy de `CLAUDE.md`) y no debe crecer. Estrictamente preservador de comportamiento; `cli.py` debe quedar con ≤ 3,423 líneas tras M02.

## Decisiones aplicables

- **D-02:** extraer epílogos a `src/mailquery/cli_help.py` para que `src/mailquery/cli.py` no crezca.
- **D-03:** crear `tests/test_mcp_text_any.py` en lugar de añadir casos a `tests/test_mcp_server.py` (1,989 líneas) o `tests/test_cli.py` (4,573 líneas).
- **R-04:** el nuevo ejemplo de `mailquery search` en `Examples:` incluye `--since 2mo` para respetar `DOC-26.04`.

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Refactor previo: crear `src/mailquery/cli_help.py`, re-exportar en `src/mailquery/cli.py` y verificar `test_cli.py` sin regresiones | ✅ |
| 2 | Añadir `--text-any` en `cli.py`, cablear `_build_filters()`, actualizar `_SEARCH_EPILOG` en `cli_help.py` y `SERVER_INSTRUCTIONS` en `mcp_server.py` | ✅ |
| 3 | Escribir `tests/test_mcp_text_any.py` (`UT-MCP-21.01`…`UT-MCP-21.05`) y validar uno a uno | ✅ |
| 4 | Compuerta final: suite completa, cobertura de módulos tocados, verificación de líneas y diff, evidencia en `evidence/M02.md` y propuestas en `work/M02-proposals.md` | ✅ |

## Tests

Grupo nuevo **`UT-MCP-21`** (siguiente libre tras `UT-MCP-20`) en `tests/test_mcp_text_any.py`:

- `UT-MCP-21.01` (N, AC-133): `new --text-any x`, `show --text-any x <uid>`, `attachment <uid> --all --text-any x`, `mailboxes --text-any x` y `doctor --text-any x` devuelven `E_USAGE` (exit 2).
- `UT-MCP-21.02` (P, AC-133): en `tools/list` del servidor MCP, `search` expone `text_any` opcional con `type == "array"`, `items == {"type": "string"}` y `description` igual al texto literal de `--text-any`, y la descripción de `text` referencia `--text-any` para sinónimos en una sola llamada; ninguna otra herramienta (`new`, `show`, `attachment`, `mailboxes`, `doctor`) expone `text_any`, y pasarlo a `new` en `tools/call` da `E_USAGE`.
- `UT-MCP-21.03` (P, AC-133): `build_argv("search", {"since": "2mo", "text": ["admin.webcasts.com"], "text_any": ["password", "contrase"]})` genera `["search", ..., "--text=admin.webcasts.com", "--text-any=password", "--text-any=contrase"]` (y `--since=2mo`), y `tools/call` ejecuta la búsqueda combinada de forma equivalente a la CLI; un `text_any` que no sea lista de cadenas devuelve `E_USAGE`.
- `UT-MCP-21.04` (P, AC-133): invocación real por `cli.main` de `search --since 2mo --text ... --text-any ...` devuelve el JSON esperado en una sola pasada (`scan.mode == "text"`).
- `UT-MCP-21.05` (P, AC-133): `mailquery search --help` contiene el texto literal de `--text-any`, el ejemplo combinado con `--since`, `--text` y `--text-any`, y la nota anti-inflado (`--text-any` para sinónimos, `--limit`/`--count`/`--group-by` y `show`); `initialize` incluye la guía de `text_any` en `instructions`.

Comandos de ejecución (ver `REGLAS.md` para macOS/Linux vs Windows):
- Caso puntual: `python -B -m unittest discover -s tests -t . -k ut_mcp_21_01`
- Grupo completo: `python -B -m unittest discover -s tests -t . -k ut_mcp_21`

## Documentación

Ayuda de CLI (`mailquery search --help` en `src/mailquery/cli.py` y `src/mailquery/cli_help.py`) e instrucciones del servidor MCP (`SERVER_INSTRUCTIONS` en `src/mailquery/mcp_server.py`).

## Actualizaciones de especificación (propuestas)

En `docs/plan/search-text-any/work/M02-proposals.md`, proponer al orquestador:
- Avance de filas `RC-01`, `RC-05`, `RC-06`, `RC-08` (parte AC-133), `RC-09` de `docs/changes/search-text-any.md`.
- Entrada de `UT-MCP-21` en `docs/tests/mcp-server.md`, actualización de fila `UT-MCP` en `docs/tests/TEST-CATALOG.md` (añadiendo `tests/test_mcp_text_any.py`) y fila `AC-133` en `docs/tests/acceptance-matrix.md`.

## Compuertas

- `python -B -m unittest discover -s tests -t . -k ut_mcp_21`
- Suite completa y cobertura sobre `src/mailquery/cli.py,src/mailquery/cli_help.py,src/mailquery/mcp_server.py` (≥ 85 %, según `REGLAS.md`).
- `git diff --check feature/search-text-any-batch-1...HEAD`
- Conteo de líneas: `src/mailquery/cli.py` ≤ 3,423; `src/mailquery/cli_help.py` ≤ 800; `src/mailquery/mcp_server.py` ≤ 800; `tests/test_mcp_text_any.py` ≤ 1,050; `tests/test_cli.py` ≤ 4,573.

## Evidencia

La indicada en la sección «Evidencia» de `REGLAS.md`, más: conteo exacto de líneas de `cli.py`, `cli_help.py`, `mcp_server.py` y `test_mcp_text_any.py`, verificando que `cli.py` no creció.

## Definición de Hecho

- `src/mailquery/cli_help.py` creado y `src/mailquery/cli.py` ≤ 3,423 líneas; `mcp_server.py` ≤ 800 líneas.
- `UT-MCP-21.01`…`UT-MCP-21.05` pasan en solitario y en la suite completa sin fallos nuevos frente a la línea base.
- Cobertura de los módulos tocados ≥ 85 %; ningún comentario en `src/` cita documentos ni IDs.
- `evidence/M02.md` y `work/M02-proposals.md` cometidos en `feature/search-text-any-m02`.

## Registro de progreso

**Tabla: Registro de progreso de M02**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-02 | 1 | `_SEARCH_EPILOG` extraído a `src/mailquery/cli_help.py` y re-exportado; `tests.test_cli` (202) OK. |
| 2026-12-02 | 2 | `--text-any` en `search`, `--text` actualizado, `_build_filters()` cableado, ayuda y `SERVER_INSTRUCTIONS`; `tests.test_cli` y `tests.test_mcp_server` OK. |
| 2026-12-02 | 3 | `tests/test_mcp_text_any.py` con `UT-MCP-21.01`…`21.05`; `-k ut_mcp_21` (5) OK. |
| 2026-12-02 | 4 | Suite 2035 / `OK (skipped=9)`, cobertura 93.0 %, diff limpio; evidencia, propuestas y handoff cometidos. |
