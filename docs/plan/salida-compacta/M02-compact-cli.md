# M02 — Flag global `--compact` y serialización compacta en CLI

- **Unidad:** `docs/changes/salida-compacta.md` (contribuye).
- **Oleada / lote:** 1 / 1. **Rama del lote:** `feature/salida-compacta-lote-1`. **Rama del milestone:** `feature/salida-compacta-m02`, creada desde el tip de la rama del lote.
- **Commit base:** `c96132a` (2026-11-29). **Línea base de la suite:** 1849 tests, `OK (skipped=8)`, sin fallos. **Directorio de logs:** `/tmp/mailquery-logs/salida-compacta/M02/`. **Worktree:** `/tmp/mailquery-wt/salida-compacta-m02` (crear `.vscode/diff/vulsCount.txt` con `0/0` antes del primer commit).
- **Depende de:** ninguno. **Lo usan:** M03, M04.
- **ACs:** AC-108, AC-75 (ayuda raíz y ayuda de `mcp` / `mcp serve`).

## Objetivo

Añadir la serialización JSON compacta en una sola línea a `src/mailquery/output.py` y el flag global `--compact` a `src/mailquery/cli.py`, aplicable a todas las salidas JSON y errores previos al despacho, sin efecto en salidas no-JSON ni en `mcp serve`.

## Alcance

- `src/mailquery/output.py`:
  - Añadir parámetro `compact: bool = False` a `dumps_json` y `write_json`.
  - Con `compact=True`: `json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=False)` (una sola línea, sin sangría, sin espacios tras `,` o `:`, LF final en `write_json`). Sin `compact`: idéntico al comportamiento actual (`indent=2`, `separators=(",", ": ")`).
- `src/mailquery/cli.py`:
  - Añadir `--compact` (`action="store_true"`) al parser raíz en `build_parser`, al mismo nivel que `--log-level`, con la ayuda literal de la unidad: `emit compact single-line JSON without indentation (applies to all JSON outputs; always on in mcp serve)` y el `usage:` raíz `usage: mailquery [-h] [-v] [--log-level LEVEL] [--compact] <command> ...`.
  - Implementar `_wants_compact(raw_argv)` (D-04) para errores de parseo antes del despacho: detecta `--compact` antes del subcomando y antes del error, ignorándolo si es el argumento de `--log-level` o si aparece tras el subcomando.
  - Propagar `compact` a todas las llamadas a `write_json` (`_run_command`, `_emit_doctor_report`, `_report_error`).
  - En `-h`/`--help`, `-v`/`--version`, `doctor` sin `--json` y `mcp serve`, `--compact` no tiene efecto ni da error.
  - Actualizar `_MCP_EPILOG` y `_MCP_SERVE_EPILOG` para indicar que el servidor ejecuta cada proceso hijo con `--compact` y entrega el JSON en formato compacto (una sola línea, sin sangría), en éxito y en error, sin exponer `compact` como parámetro (eliminando el texto obsoleto `returns the same JSON as the CLI` sin mención al formato compacto).
- Añadir grupos `UT-OUT-04` (`tests/test_output.py`) y `UT-CLI-19` (`tests/test_cli.py`).

## Fuera de alcance

- Campo `mailbox` en `search.py` (M01).
- Servidor MCP (`mcp_server.py`) (M03).
- Documentación fuera de la ayuda CLI (M04).

## Alcance de escritura

`src/mailquery/output.py`, `src/mailquery/cli.py`, `tests/test_output.py`, `tests/test_cli.py`, `tests/test_doctor.py`; este archivo, `docs/plan/salida-compacta/work/M02-handoff.md`, `docs/plan/salida-compacta/work/M02-propuestas.md`, `docs/plan/salida-compacta/work/M02-evidencia.md`.

## Especificación

Rangos de `docs/changes/salida-compacta.md` en el commit `cff21c8`:

- RF-93 (condiciones de CLI): 86-98.
- "Ayuda": 107-113.
- Ejemplos de `--compact` y error compacto: 164-186.
- Criterios: AC-108 (227), AC-75 (234).

## Puntos de entrada en el código

Commit `c96132a` (recolocados en la fase 0; `cli.py` mide 3100 líneas y `output.py` 973):

- `src/mailquery/output.py`: `dumps_json` (956-958), `write_json` (969-973).
- `src/mailquery/cli.py`: `_MCP_EPILOG` (187-198), `_MCP_SERVE_EPILOG` (202-216), `build_parser` (414-520), `_main` (750-868), `_run_mcp` (1344-1369), `_run_command` (1383-1540; `write_json` en 1531), `_run_doctor` (2101-2180), `_emit_doctor_report` (2181-2222; `write_json` en 2215), `_report_error` (2984-2995), `_guess_command` (3096). `_reorder_show_argv` se aplica antes de `parse_args`: `_wants_compact` escanea el argv crudo, no el reordenado.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-04.** `_wants_compact(raw_argv)` recorre las opciones globales iniciales antes del subcomando y antes del primer fallo: si encuentra `--log-level` (o `--log-level=...`), valida su valor contra `LOG_LEVELS` y detiene el escaneo si el valor falta o es inválido. Así `mailquery --log-level --compact search`, `mailquery --log-level bogus --compact search` y `mailquery search --compact` emiten `E_USAGE` indentado, mientras `mailquery --compact ...` con error previo al despacho emite `E_USAGE` compacto.

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Tests `UT-OUT-04` y `UT-CLI-19` en rojo | 🟢 |
| 2 | `dumps_json`/`write_json` en `output.py` y `--compact` + ayudas en `cli.py` | 🟢 |
| 3 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

- Grupo nuevo `UT-OUT-04 — Serialización JSON compacta` en `tests/test_output.py` (Requisitos: RF-16, RF-30, RF-93, AC-108); en `docs/tests/log-output.md`:
  - **.01 P.** `dumps_json(payload, compact=True)` emite una sola línea sin espacios tras `,`/`:`, preservando orden de claves y UTF-8 sin escapar (`ensure_ascii=False`); `write_json(..., compact=True)` termina en un único `\n`.
  - **.02 P.** Sin `compact`, la salida conserva la indentación de 2 espacios y equivale semánticamente tras `json.loads`.
- Grupo nuevo `UT-CLI-19 — Flag global --compact y ayudas` en `tests/test_cli.py` (Requisitos: RF-16, RF-84, RF-93, AC-108, AC-75); en `docs/tests/cli-config.md`:
  - **.01 P.** `mailquery --compact <cmd>` (y ambos órdenes con `--log-level`) emite JSON compacto de una línea con el mismo objeto parseado que sin `--compact` en `search` (plana, `--group-by`, `--count`), `new`, `show`, `attachment`, `mailboxes` y `doctor --json`.
  - **.02 P.** Errores JSON previos al despacho y de subcomando salen compactos con `--compact`: sin subcomando, `--unknown`, `--log-level bogus search`, `search --unknown-flag`, `search --since bogus`, `mcp`, `mcp serve extra`.
  - **.03 N.** `mailquery search --compact` y `mailquery --log-level --compact search` devuelven `E_USAGE` (exit 2) en JSON formateado con sangría de 2 espacios.
  - **.04 P.** Con `-h`/`--help`, `-v`/`--version`, `doctor` sin `--json` y `mailquery --compact mcp serve` (con `stdin` en EOF, exit 0), `--compact` no tiene efecto ni da error.
  - **.05 P.** `mailquery --help` muestra `usage: mailquery [-h] [-v] [--log-level LEVEL] [--compact] <command> ...` y el texto de `--compact`; `mailquery mcp --help` y `mailquery mcp serve --help` documentan la salida JSON compacta automática.

Comando: `-k ut_out_04 -k ut_cli_19`.

## Documentación

Textos de ayuda en `cli.py` (`--help`, `mcp --help`, `mcp serve --help`). El resto es de M04.

## Actualizaciones de la unidad

Propón al orquestador quitar `[pendiente]` de `UT-OUT-04` y `UT-CLI-19` en `docs/tests/` y pasar a `implementado` las filas RC de CLI/`output.py` (RC-05, RC-10, RC-18, RC-22).

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_out_04 -k ut_cli_19`, cobertura de `src/mailquery/output.py` y `src/mailquery/cli.py`, `git diff --check`.

## Datos crudos de evidencia

Los de `REGLAS.md`, más la salida de `mailquery --help`, `mailquery mcp --help` y `mailquery mcp serve --help`.

## Definition of Done

- Todos los casos de `UT-OUT-04` y `UT-CLI-19` pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M02-propuestas.md` y `work/M02-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M02**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1–3 | `--compact` propaga a las tres llamadas a `write_json` y a `doctor`; `_wants_compact` aplica D-04; grupos nuevos verdes. |
