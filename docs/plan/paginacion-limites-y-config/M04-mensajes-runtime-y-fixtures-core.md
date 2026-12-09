# M04 — Mensajes runtime y migración mecánica de fixtures no-CLI

- **Especificación:** `docs/changes/paginacion-limites-y-config.md` (contribuye a `AC-176`, `AC-178`).
- **Ola / lote:** 3 / 1 (en paralelo con M03). **Rama de lote:** `feature/paginacion-limites-y-config-batch-1`. **Rama de milestone:** `feature/paginacion-limites-y-config-m04`, creada desde el tip del lote.
- **Commit base:** `5efb349f2b7dd6a1d2d05072b7d66261799bda4a`. **Línea base de suite:** `Ran 2277 tests in 142.451s — FAILED (failures=14, errors=2, skipped=11)`.
- **Depende de:** M01 (parser de 3 raíces). **Usado por:** M05.
- **ACs:** AC-176 (mensajes/hints en `state`, `attachments/engine`, `search_filters`), AC-178 (parcial: fixtures no-CLI listos para corte limpio).

## Objetivo

Actualizar los mensajes y hints que mencionan secciones antiguas de `config.toml` en `state.py`, `attachments/engine.py` y `search_filters.py`, y migrar mecánicamente al esquema de 3 raíces los literales TOML y aserciones de mensaje de `config.toml` en `tests/fixtures/make_fixtures.py` y en los archivos de tests no-CLI sin añadir lógica ni hacer crecer ningún archivo legacy.

## Alcance

- Actualizar mensajes/hints/docstrings (sin citar PRD/RF en código `src/`) en:
  - `src/mailquery/state.py` (L445: `[lock]` → `[runtime.lock]`)
  - `src/mailquery/attachments/engine.py` (L81, L95, sin crecer sobre `975`: `[attachments]` → `[commands.attachments]`)
  - `src/mailquery/search_filters.py` (L148, L153: `[search].max_scan` → `[commands.search].max_scan`)
- Migrar mecánicamente únicamente los literales TOML de `config.toml` y aserciones de hint/error asociados (sin tocar lógica de negocio) en:
  - `tests/fixtures/make_fixtures.py` (sin crecer sobre `1.523`)
  - `tests/test_state.py` (sin crecer sobre `1.176`)
  - `tests/test_attachments.py` (sin crecer sobre `2.130`)
  - `tests/test_remote_attachments.py` (`<= 1.050`)
  - `tests/test_logging.py` (`<= 1.050`)
  - `tests/test_readonly.py` (`<= 1.050`)
  - `tests/test_outlook.py` (solo bloques TOML y hints de config; sin crecer sobre `7.772`)
  - `tests/test_fields.py` (L91; sin crecer sobre `1.483`)
  - `tests/test_mailboxes.py` (L317, L330; `<= 1.050`)
  - `tests/test_plugins.py` (L636, L659, L667, L755, L1617, L1713; sin crecer sobre `1.802`)
  - `tests/test_search_matches.py` (L490; `<= 1.050`)
  - `tests/test_warnings_integration.py` (L41, L57; `<= 1.050`)
  - `tests/test_warnings_search.py` (L43, L44; `<= 1.050`)
  - `tests/test_cli.py` (solo las 2 aserciones de hint que validan `state.py:445` y `attachments/engine.py:81,95`: L2269 `UT-CLI-15.02` y L3421 `UT-ATC-07.01`; sin crecer sobre `4.567`)

## Fuera de alcance

- Archivos CLI/MCP/search (`cli.py`, `cli_help.py`, `cli_validation.py`, resto de `test_cli.py` fuera de L2269 y L3421, `test_search.py`, `test_integration.py`, `test_mcp_server.py`, `test_group_count.py`, `test_packaging.py`) — pertenecen a M05.
- `tests/test_config.py` y retirada del shim heredado — pertenecen a M06.
- `OL-43.01` / `OL-43.02` (`--until` en `tests/test_outlook.py:7709-7772`) — pertenecen a M08.

## Alcance de escritura

- `src/mailquery/state.py` (`<= 800`)
- `src/mailquery/attachments/engine.py` (sin crecer sobre `975`)
- `src/mailquery/search_filters.py` (`<= 800`)
- `tests/fixtures/make_fixtures.py` (sin crecer sobre `1.523`)
- `tests/test_state.py` (sin crecer sobre `1.176`)
- `tests/test_attachments.py` (sin crecer sobre `2.130`)
- `tests/test_remote_attachments.py` (`<= 1.050`)
- `tests/test_logging.py` (`<= 1.050`)
- `tests/test_readonly.py` (`<= 1.050`)
- `tests/test_outlook.py` (sin crecer sobre `7.772`, solo fixtures TOML/hints de config)
- `tests/test_fields.py` (sin crecer sobre `1.483`)
- `tests/test_mailboxes.py` (`<= 1.050`)
- `tests/test_plugins.py` (sin crecer sobre `1.802`)
- `tests/test_search_matches.py` (`<= 1.050`)
- `tests/test_warnings_integration.py` (`<= 1.050`)
- `tests/test_warnings_search.py` (`<= 1.050`)
- `tests/test_cli.py` (sin crecer sobre `4.567`, solo L2269 `UT-CLI-15.02` y L3421 `UT-ATC-07.01`)
- `docs/plan/paginacion-limites-y-config/M04-mensajes-runtime-y-fixtures-core.md`
- `docs/plan/paginacion-limites-y-config/evidence/M04.md`
- `docs/plan/paginacion-limites-y-config/work/M04-handoff.md`
- `docs/plan/paginacion-limites-y-config/work/M04-proposals.md`

## Especificación

Rangos de `docs/changes/paginacion-limites-y-config.md`:

- Bloque 4 (mapeo de secciones): L91–L102
- Requerimiento `RF-111`: L167–L180

## Puntos de entrada en el código

- `src/mailquery/state.py`: L445 (`[lock] in ~/.mailquery/config.toml sets the retries`).
- `src/mailquery/attachments/engine.py`: L81, L95 (`[attachments].timeout_seconds`).
- `src/mailquery/search_filters.py`: L148, L153 (`[search].max_scan`).
- Tests no-CLI (líneas exactas de bloques TOML/hints heredados):
  - `tests/fixtures/make_fixtures.py`: L801, L821, L825.
  - `tests/test_state.py`: L863.
  - `tests/test_attachments.py`: L909, L1886, L1903.
  - `tests/test_remote_attachments.py`: L82, L315, L319, L323, L784, L900, L902.
  - `tests/test_logging.py`: L327, L805, L814, L887.
  - `tests/test_readonly.py`: L96.
  - `tests/test_outlook.py`: L4436, L4876, L4897, L7188.
  - `tests/test_fields.py`: L91.
  - `tests/test_mailboxes.py`: L317, L330.
  - `tests/test_plugins.py`: L636, L659, L667, L755, L1617, L1713.
  - `tests/test_search_matches.py`: L490.
  - `tests/test_warnings_integration.py`: L41, L57.
  - `tests/test_warnings_search.py`: L43, L44.
  - `tests/test_cli.py`: L2269 (`UT-CLI-15.02`, hint de `[lock]` → `[runtime.lock]`) y L3421 (`UT-ATC-07.01`, hint de `[attachments]` → `[commands.attachments]`).

## Refactors previos

Ninguno (alcance justificado explícitamente en `D-03`: migración mecánica no-CLI agrupada en el lote 1).

## Decisiones aplicables

- **D-03:** Migración mecánica no-CLI en lote 1 sin lógica nueva ni crecimiento de archivos legacy.
- **D-08:** Ningún archivo legacy puede ganar líneas (`attachments/engine.py <= 975`, `make_fixtures.py <= 1523`, `test_state.py <= 1176`, `test_attachments.py <= 2130`, `test_outlook.py <= 7772`, `test_fields.py <= 1483`, `test_plugins.py <= 1802`, `test_cli.py <= 4567`).

## Fases

**Tabla: Fases de M04**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar cadenas en `state.py`, `attachments/engine.py` y `search_filters.py` | Completada |
| 2 | Migrar fixtures TOML y aserciones de mensaje en `make_fixtures.py`, los 12 archivos no-CLI de `tests/` y las 2 aserciones de hint en `tests/test_cli.py` (L2269, L3421) | Completada |
| 3 | Correr pruebas focalizadas, `suite`, `cov` y `verify-milestone.py`; redactar evidencia y propuestas | Completada |

## Pruebas

- Sin grupos nuevos; validar con `run-test.py one`:
  - `python3 scripts/run-test.py one tests/test_state.py`
  - `python3 scripts/run-test.py one tests/test_attachments.py`
  - `python3 scripts/run-test.py one tests/test_remote_attachments.py`
  - `python3 scripts/run-test.py one tests/test_logging.py`
  - `python3 scripts/run-test.py one tests/test_fields.py`
  - `python3 scripts/run-test.py one tests/test_plugins.py`
  - `python3 scripts/run-test.py one tests/test_search_matches.py`
  - `python3 scripts/run-test.py one tests/test_outlook.py`
  - `python3 scripts/run-test.py one tests/test_cli.py`

## Documentación

Ninguna fuera de propuestas para `docs/tests/*`.

## Actualizaciones de especificación

Proponer en `work/M04-proposals.md` la actualización de rutas `config.toml` (`[commands.*]` / `[runtime.*]`) en `docs/tests/state-backends.md`, `docs/tests/attachments-command.md`, `docs/tests/log-output.md`, `docs/tests/outlook-data.md`, `docs/tests/plugin-runtime.md` y `docs/tests/smoke.md`.

## Compuertas

- `run-test.py one` sobre los módulos indicados
- `python3 scripts/run-test.py suite /tmp/mailquery-plan-paginacion-limites-y-config-logs/m04-suite.log`
- `python3 scripts/run-test.py cov /tmp/mailquery-plan-paginacion-limites-y-config-logs/m04-cov.log --include=src/mailquery/state.py,src/mailquery/attachments/engine.py,src/mailquery/search_filters.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La de `RULES.md`, incluyendo confirmación de que ningún archivo legacy creció respecto de su línea base.

## Definición de hecho

- Cero referencias heredadas en `state.py`, `attachments/engine.py`, `search_filters.py`, `make_fixtures.py`, los 12 archivos no-CLI de prueba y `tests/test_cli.py` (L2269, L3421); suite completa y `verify-milestone.py` en verde.

## Bitácora de progreso

**Tabla: Bitácora de progreso de M04**

| Fecha | Fase | Nota |
|---|---|---|
| — | — | Pendiente de lanzamiento |
| 2026-12-09 | 1–3 | Hints y fixtures migrados a las 3 raíces; `suite` con los 16 fallos conocidos de `test_smoke`, `cov` y `verify-milestone.py` en verde. Evidencia en `evidence/M04.md`. |
