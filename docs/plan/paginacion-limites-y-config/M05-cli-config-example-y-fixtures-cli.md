# M05 — Rutas CLI, `config.example.toml` y migración mecánica CLI/search/MCP

- **Especificación:** `docs/changes/paginacion-limites-y-config.md` (contribuye a `AC-176`, `AC-178`).
- **Ola / lote:** 4 / 2. **Rama de lote:** `feature/paginacion-limites-y-config-batch-2`. **Rama de milestone:** `feature/paginacion-limites-y-config-m05`, creada desde el tip del lote 2 (tras integrar el lote 1).
- **Commit base:** `74a88c079d1d64acb3d21e187636588d4d8bd817`. **Línea base de suite:** `Ran 2277 tests in 147.323s — FAILED (failures=14, errors=2, skipped=11)` (16 casos de smoke por `E_PERMISSION`).
- **Depende de:** M02, M03, M04 (lote 1 integrado en `feature/paginacion-limites-y-config`). **Usado por:** M06, M07.
- **ACs:** AC-176 (mensajes/ayudas CLI), AC-178 (parcial: `docs/config.example.toml` y `src/mailquery/data/config.example.toml` + migración de fixtures y validaciones de `config.example.toml`).

## Objetivo

Migrar todas las rutas de `config.toml` en mensajes de error y ayuda de CLI, sincronizar `docs/config.example.toml` con `src/mailquery/data/config.example.toml` bajo las 3 raíces (incluyendo `[commands.mcp] max_bytes = 40000`) y actualizar los literales TOML de los fixtures CLI/search/MCP y las aserciones sobre `config.example.toml` sin crecer ningún archivo legacy.

## Alcance

- Actualizar mensajes, ayudas y hints en:
  - `src/mailquery/cli.py` (sin crecer sobre `3.290`: `--log-level`, `--limit` defaults `[commands.search].default_limit` / `[commands.new].default_limit`, `--strip-links`, `[runtime.lock]`, `[runtime.logging].json`, `[commands.attachments].enabled`, `[commands.search].max_age`, `[commands.search].allow_include_mailbox`).
  - `src/mailquery/cli_help.py` (rutas `[commands.*]` y `[runtime.*]` en notas de `search`, `new`, `show`, `attachment`, etc.).
  - `src/mailquery/cli_validation.py` (L139–L141: `[commands.search].allow_include_mailbox` y `mailquery config set commands.search.allow_include_mailbox true`).
- Reorganizar `docs/config.example.toml` y copiar byte a byte a `src/mailquery/data/config.example.toml` con las 3 raíces (`[scope]`, `[commands]` con `url_display` y subtablas `search`/`new`/`attachments`/`mcp` incluyendo `max_bytes = 40000`, y `[runtime]` con `logging`/`lock`).
- Migrar los literales TOML, ayudas CLI y aserciones sobre `config.example.toml` (sin tocar límites ni cursor) en:
  - `tests/test_cli.py` (solo fixtures TOML y mensajes de 3 raíces restantes, excluyendo L2269 y L3421 ya migradas en M04; sin crecer sobre `4.567`)
  - `tests/test_include_mailbox_policy.py` (bloques TOML `[commands.search]` en L77–L89, L189, L229, aserción L259 sobre `desc` generado desde `cli.py:512` a `[commands.search].allow_include_mailbox = true`, y L316 sobre `config.example.toml`)
  - `tests/test_integration.py` (bloques TOML y aserciones de `config.example.toml`: `DOC-06.01`, `DOC-06.02`, `DOC-06.04`, `DOC-06.05`, `DOC-18.02`, `DOC-19.02` en L2211–L2280 y L2349–L2373; sin crecer sobre `2.927`)
  - `tests/test_mcp_server.py` (solo 3 bloques TOML; sin crecer sobre `1.989`)
  - `tests/test_search.py` (solo bloques TOML; sin crecer sobre `3.876`)
  - `tests/test_group_count.py` (todos los bloques TOML `[search]` y comentarios de config heredados: L201–202, L239, L384, L408, L652, L897–898, L1053, L1123, L1166, L1448 y `UT-GRP-11.07` L1487; sin crecer sobre `1.830`)
  - `tests/test_packaging.py` (solo `DOC-26.01` verificando `# [commands.search]` / `config.example.toml`; sin crecer sobre `986`)
  - `tests/test_install_scripts.py` (`INS-SMOKE-01`: L140 y L487 sobre secciones documentadas en `config.example.toml`; `<= 1.050`)
  - `tests/test_content_wiring.py` (solo bloques TOML y strings `[commands].url_display` / `[commands.search].max_age`; sin crecer sobre `2.173`)

## Fuera de alcance

- `mcp_server.py` (M09).
- `tests/test_config.py` y retirada del shim heredado (M06).
- Nuevos límites `500`/`200`/`100` (M07), cursor (M08) y `README*`/`SKILL.md`/`docs/INTERFACES.md`/`scripts/install.*` (M10).

## Alcance de escritura

- `src/mailquery/cli.py` (sin crecer sobre `3.290`)
- `src/mailquery/cli_help.py` (`<= 800`)
- `src/mailquery/cli_validation.py` (`<= 800`)
- `docs/config.example.toml`
- `src/mailquery/data/config.example.toml`
- `tests/test_cli.py` (sin crecer sobre `4.567`)
- `tests/test_include_mailbox_policy.py` (`<= 1.050`)
- `tests/test_integration.py` (sin crecer sobre `2.927`)
- `tests/test_mcp_server.py` (sin crecer sobre `1.989`)
- `tests/test_search.py` (sin crecer sobre `3.876`)
- `tests/test_group_count.py` (sin crecer sobre `1.830`)
- `tests/test_packaging.py` (`<= 1.050`)
- `tests/test_install_scripts.py` (`<= 1.050`)
- `tests/test_content_wiring.py` (sin crecer sobre `2.173`)
- `docs/plan/paginacion-limites-y-config/M05-cli-config-example-y-fixtures-cli.md`
- `docs/plan/paginacion-limites-y-config/evidence/M05.md`
- `docs/plan/paginacion-limites-y-config/work/M05-handoff.md`
- `docs/plan/paginacion-limites-y-config/work/M05-proposals.md`

## Especificación

Rangos de `docs/changes/paginacion-limites-y-config.md`:

- Bloque 4 (esquema 3 raíces): L91–L110
- Bloque 5 (`config.example.toml` y `--help`): L115–L120
- Requerimiento `RF-111`: L167–L180

## Puntos de entrada en el código

- `src/mailquery/cli.py`: L156, L163, L206, L350, L512, L519, L527, L576, L584, L614, L1908–L1909, L2164–L2166.
- `src/mailquery/cli_help.py`: L54–L112.
- `src/mailquery/cli_validation.py`: L139–L141.
- `tests/test_cli.py`: L327, L409, L425, L621, L835, L873, L1128–L1252, L1448, L1925, L2142, L2236–L2360 (excepto L2269 ya migrada en M04), L2454, L2635, L2752, L2781, L3241–L3420 (L3421 ya migrada en M04), L4099–L4201.
- `tests/test_include_mailbox_policy.py`: L77–L89, L189, L229, L259, L316.
- `tests/test_integration.py`: `DOC-06.*`, `DOC-18.02`, `DOC-19.02` (L2211–L2280, L2349–L2373) y bloques TOML en pruebas de integración.
- `tests/test_mcp_server.py`: L1114–L1168, L1286–L1317, L1950.
- `tests/test_search.py`: L366, L3033, L3716–L3832.
- `tests/test_group_count.py`: L201–L202, L239, L384, L408, L652, L897–L898, L1053, L1123, L1166, L1448 y `UT-GRP-11.07` (L1487).
- `tests/test_packaging.py`: `DOC-26.01` (L493–L525).
- `tests/test_install_scripts.py`: L140, L487 (`INS-SMOKE-01`).
- `tests/test_content_wiring.py`: L107–L115, L273, L437, L1181–L1190, L1353, L1606, L1989.

## Refactors previos

Ninguno (alcance de 3 `src/` + `config.example.toml` + migración mecánica de fixtures justificado en `D-04`).

## Decisiones aplicables

- **D-04:** Migración mecánica CLI/search/MCP y aserciones sobre `config.example.toml` sin crecer archivos legacy.
- **D-08:** Verificación estricta de líneas en todos los archivos legacy.

## Fases

**Tabla: Fases de M05**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar rutas en `cli.py`, `cli_help.py`, `cli_validation.py`, `docs/config.example.toml` y `src/mailquery/data/config.example.toml` | ✅ |
| 2 | Migrar literales TOML y aserciones de `config.example.toml` / CLI en los 9 archivos de `tests/` | ✅ |
| 3 | Correr `one` sobre los tests tocados, `suite`, `cov`, `verify-milestone.py`, evidencia y propuestas | ✅ |

## Pruebas

- Correr `run-test.py one` sobre `tests/test_include_mailbox_policy.py`, `tests/test_cli.py`, `tests/test_content_wiring.py`, `tests/test_packaging.py`, `tests/test_install_scripts.py`, `tests/test_integration.py`.

## Documentación

- `docs/config.example.toml` y su copia embebida `src/mailquery/data/config.example.toml`.

## Actualizaciones de especificación

Proponer en `work/M05-proposals.md` actualizaciones de `docs/tests/cli-config.md`, `docs/tests/content-wiring.md` y `docs/tests/docs-packaging.md` (`DOC-06`, `DOC-18.02`, `DOC-19.02`, `DOC-26.01`).

## Compuertas

- `python3 scripts/run-test.py one tests/test_include_mailbox_policy.py`
- `python3 scripts/run-test.py one tests/test_cli.py`
- `python3 scripts/run-test.py one tests/test_content_wiring.py`
- `python3 scripts/run-test.py one tests/test_packaging.py`
- `python3 scripts/run-test.py one tests/test_install_scripts.py`
- `python3 scripts/run-test.py suite /tmp/mailquery-plan-paginacion-limites-y-config-logs/m05-suite.log`
- `python3 scripts/run-test.py cov /tmp/mailquery-plan-paginacion-limites-y-config-logs/m05-cov.log --include=src/mailquery/cli.py,src/mailquery/cli_help.py,src/mailquery/cli_validation.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La de `RULES.md`, más confirmación de que `docs/config.example.toml` == `src/mailquery/data/config.example.toml` y que ningún archivo legacy creció.

## Definición de hecho

- Cero literales TOML heredados en `cli.py`, `cli_help.py`, `cli_validation.py`, `config.example.toml` y los 9 archivos de `tests/`; toda la suite en verde antes de activar el corte limpio en M06.

## Bitácora de progreso

**Tabla: Bitácora de progreso de M05**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-09 | 1 | Rutas migradas en los 3 módulos `src/`; ejemplo en 3 raíces y copia embebida idéntica byte a byte |
| 2026-12-09 | 2 | Fixtures TOML y aserciones migrados en los 9 archivos de `tests/` |
| 2026-12-09 | 3 | `one` en los 9 módulos, `suite`, `cov`, `verify-milestone.py`; evidencia y propuestas escritas |
