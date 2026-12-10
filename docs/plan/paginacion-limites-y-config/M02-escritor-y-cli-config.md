# M02 — Escritor atómico y `mailquery config` para 3 raíces

- **Especificación:** `docs/changes/paginacion-limites-y-config.md` (contribuye a `AC-177`).
- **Ola / lote:** 2 / 1. **Rama de lote:** `feature/paginacion-limites-y-config-batch-1`. **Rama de milestone:** `feature/paginacion-limites-y-config-m02`, creada desde el tip del lote.
- **Commit base:** `d05ce173304ad520e612ed5f37d36868882bddef`. **Línea base de suite:** `Ran 2273 tests in 142.665s — FAILED (failures=14, errors=2, skipped=11)`.
- **Depende de:** M01 (`McpConfig` y estructura `config.py` en 3 raíces). **Usado por:** M03, M05.
- **ACs:** AC-177 (`mailquery config` sobre 19 claves y rechazo de claves heredadas con `E_CONFIG_INVALID` + hint de migración).

## Objetivo

Actualizar `config_writer.py` y `config_cli.py` para gestionar las 19 claves escalares del nuevo esquema de 3 raíces (incluida `commands.url_display` de 2 segmentos y `commands.mcp.max_bytes` de 3 segmentos), serializar correctamente los escalares de `[commands]` antes de sus subtablas y rechazar claves heredadas con `E_CONFIG_INVALID`.

## Alcance

- Actualizar `_KEY_SPECS` en `src/mailquery/config_writer.py` con las 19 claves (`commands.url_display` en sección `commands`, `commands.<subtabla>.<clave>`, `runtime.<subtabla>.<clave>`).
- Adaptar `set_key_in_doc` / `_render_body` / `render_document` para: (1) navegar tablas anidadas (`commands` → `search`, `runtime` → `logging`), (2) renderizar las claves escalares directas de `[commands]` (`url_display`) **antes** de las subtablas `[commands.*]` (`D-09`), y (3) no tratar subdiccionarios (`search`, `mcp`, etc.) como claves escalares al imprimir el cuerpo de `[commands]` o `[runtime]`.
- Rechazar claves heredadas de 2 segmentos (ej. `search.max_age`, `content.url_display`, `logging.level`, `lock.retries`, `new.lookback`, `attachments.enabled`) en `lookup_config_key` con `E_CONFIG_INVALID` (exit 2) y un `hint` que indique la ruta nueva exacta.
- Actualizar `src/mailquery/config_cli.py` (ayuda, ejemplos `commands.search.max_age`, `commands.mcp.max_bytes`, `list`/`get`/`set`).
- Actualizar `tests/test_config_writer.py`, `tests/test_config_cli.py` y `test_ut_pol_03` en `tests/test_include_mailbox_policy.py` (L95–L140, `commands.search.allow_include_mailbox`).

## Fuera de alcance

- `init_wizard.py` (M03).
- Otros tests de `test_include_mailbox_policy.py` fuera de `test_ut_pol_03` (M05).
- Rechazo de secciones raíz heredadas en `load_config` (M06).

## Alcance de escritura

- `src/mailquery/config_writer.py` (`<= 800`)
- `src/mailquery/config_cli.py` (`<= 800`)
- `tests/test_config_writer.py` (`<= 1.050`)
- `tests/test_config_cli.py` (`<= 1.050`)
- `tests/test_include_mailbox_policy.py` (`<= 1.050`, únicamente `test_ut_pol_03` y sus llamadas `config get/set`)
- `docs/plan/paginacion-limites-y-config/M02-escritor-y-cli-config.md`
- `docs/plan/paginacion-limites-y-config/evidence/M02.md`
- `docs/plan/paginacion-limites-y-config/work/M02-handoff.md`
- `docs/plan/paginacion-limites-y-config/work/M02-proposals.md`

## Especificación

Rangos de `docs/changes/paginacion-limites-y-config.md`:

- Bloque 4 (`mailquery config`): L91–L110
- Requerimiento `RF-111`: L167–L180
- Criterio `AC-177`: L212–L213

## Puntos de entrada en el código

- `src/mailquery/config_writer.py`: `_KEY_SPECS` (L63), `lookup_config_key` (L107), `get_effective_value` (L120), renderizado/edición TOML (L180–L509).
- `src/mailquery/config_cli.py`: `run_config` (L232), ayuda y subcomandos `list`/`get`/`set` (L1–L231).
- `tests/test_include_mailbox_policy.py`: `test_ut_pol_03_mailquery_config_get_list_set_and_dry_run` (L95–L140).

## Refactors previos

Ninguno (justificado en `D-02` que modifique 5 archivos por acoplamiento directo de `test_ut_pol_03` con `mailquery config`).

## Decisiones aplicables

- **D-02:** 5 archivos autorizados para M02; rechazo de claves heredadas con `E_CONFIG_INVALID` + hint de migración.
- **D-09:** Escalares directos de `[commands]` se serializan antes de `[commands.*]`.

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `_KEY_SPECS`, navegación/serialización anidada y rechazo de claves heredadas en `config_writer.py` y `config_cli.py` | ✅ |
| 2 | Actualizar `test_config_writer.py`, `test_config_cli.py` y `test_ut_pol_03` en `test_include_mailbox_policy.py` | ✅ |
| 3 | Correr compuerta final (`suite`, `cov`, `verify-milestone.py`), evidencia y propuestas para `docs/tests/cli-config.md` | ✅ |

## Pruebas

- Extender `UT-CFG-09` en `tests/test_config_writer.py`: orden TOML válido al fijar `commands.url_display` junto a `commands.search.*`, 19 claves en `_KEY_SPECS`, lectura/escritura de `commands.mcp.max_bytes`.
- Extender `UT-CFG-10` y `UT-CLI-24` en `tests/test_config_cli.py`: `list --json` muestra 19 claves nuevas, `get`/`set` en `commands.mcp.max_bytes` y `commands.url_display`, `get`/`set` con claves heredadas (`search.max_age`, `content.url_display`, `logging.level`) devuelve `E_CONFIG_INVALID` (exit 2) con `hint` de migración, y `--help` refleja ejemplos nuevos.
- Actualizar `UT-POL-03` en `tests/test_include_mailbox_policy.py` a `commands.search.allow_include_mailbox`.
- Comandos: `python3 scripts/run-test.py one tests/test_config_writer.py`, `python3 scripts/run-test.py one tests/test_config_cli.py`, `python3 scripts/run-test.py one discover -s tests -t . -k ut_pol_03`.

## Documentación

Ayuda de `mailquery config` en `src/mailquery/config_cli.py` (las ayudas restantes van en M05/M10).

## Actualizaciones de especificación

Proponer en `work/M02-proposals.md` actualizaciones de `UT-CFG-09`, `UT-CFG-10` y `UT-CLI-24` en `docs/tests/cli-config.md`.

## Compuertas

- `python3 scripts/run-test.py one tests/test_config_writer.py`
- `python3 scripts/run-test.py one tests/test_config_cli.py`
- `python3 scripts/run-test.py one discover -s tests -t . -k ut_pol_03`
- `python3 scripts/run-test.py suite /tmp/mailquery-plan-paginacion-limites-y-config-logs/m02-suite.log`
- `python3 scripts/run-test.py cov /tmp/mailquery-plan-paginacion-limites-y-config-logs/m02-cov.log --include=src/mailquery/config_writer.py,src/mailquery/config_cli.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La de `RULES.md`, incluyendo salida de `mailquery config list --json` (19 claves) y `git diff --stat`.

## Definición de hecho

- `config_writer.py` y `config_cli.py` operan las 19 claves nuevas con TOML válido, rechazan claves heredadas con `E_CONFIG_INVALID` + hint, y todos los tests del milestone y la suite pasan en verde.

## Bitácora de progreso

**Tabla: Bitácora de progreso de M02**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-09 | 1–3 | Escritor y CLI con las 19 claves; tests y compuertas en verde, con los 16 fallos de entorno de la línea base. |
