# M03 — Asistente `mailquery init` e `init_view` para 3 raíces

- **Especificación:** `docs/changes/paginacion-limites-y-config.md` (completa `AC-177` junto con M02).
- **Ola / lote:** 3 / 1. **Rama de lote:** `feature/paginacion-limites-y-config-batch-1`. **Rama de milestone:** `feature/paginacion-limites-y-config-m03`, creada desde el tip del lote.
- **Commit base:** `5efb349f2b7dd6a1d2d05072b7d66261799bda4a`. **Línea base de suite:** `Ran 2277 tests in 142.451s — FAILED (failures=14, errors=2, skipped=11)`; los 16 fallos son de `tests/test_smoke.py` por `E_PERMISSION` (macOS sin Full Disk Access).
- **Depende de:** M02 (`config_writer` en 3 raíces). **Usado por:** M05.
- **ACs:** AC-177 (`mailquery init`, resumen en `init_view.py`, preservación de tablas nuevas, `init --advanced` con `commands.search.max_age`, `commands.attachments.enabled` y `commands.url_display`).

## Objetivo

Adaptar `init_wizard.py`, `init_view.py` y su suite `tests/test_init_wizard.py` al esquema de 3 raíces de `config.toml` tanto en generación inicial, re-ejecución no destructiva, resumen de cambios (`render_summary` para claves de 2 o 3 segmentos), prompts `--advanced` y ayuda `--help`.

## Alcance

- Actualizar `src/mailquery/init_wizard.py` (`749` líneas base, mantener `<= 800`) para:
  - Leer y preservar intactas las secciones `[commands]` (incluyendo `[commands.search]`, `[commands.mcp]`, etc.) y `[runtime]` al re-ejecutar `init`.
  - Con `--advanced`, consultar y actualizar `commands.search.max_age`, `commands.attachments.enabled` y `commands.url_display`.
  - Actualizar `init --help` (descripción de `--advanced` con las tres claves nuevas).
- Actualizar `src/mailquery/init_view.py` (`98` líneas base, mantener `<= 800`, específicamente `render_summary` L39–L49) para resolver claves con puntos de profundidad arbitraria (`commands.search.max_age`, `commands.attachments.enabled` y `commands.url_display`), manteniendo compatibilidad con claves de 2 segmentos en `tests/test_cli_style.py`.
- Actualizar `tests/test_init_wizard.py` (`702` líneas base, mantener `<= 1.050`) migrando los TOML embebidos a 3 raíces y añadiendo verificaciones de preservación de `[commands.mcp]` / `[runtime]`, `--advanced` y salida de `render_summary`.

## Fuera de alcance

- Otros comandos CLI (`search`, `new`, `show`, `mcp`) o `docs/config.example.toml` (M05).

## Alcance de escritura

- `src/mailquery/init_wizard.py` (`<= 800`)
- `src/mailquery/init_view.py` (`<= 800`)
- `tests/test_init_wizard.py` (`<= 1.050`)
- `docs/plan/paginacion-limites-y-config/M03-asistente-init-3-raices.md`
- `docs/plan/paginacion-limites-y-config/evidence/M03.md`
- `docs/plan/paginacion-limites-y-config/work/M03-handoff.md`
- `docs/plan/paginacion-limites-y-config/work/M03-proposals.md`

## Especificación

Rangos de `docs/changes/paginacion-limites-y-config.md`:

- Bloque 4 (`mailquery init`): L107–L110
- Bloque 5 (`init --help`): L115
- Requerimiento `RF-111` (Asistente `mailquery init`): L177–L178
- Criterio `AC-177`: L212–L213

## Puntos de entrada en el código

- `src/mailquery/init_wizard.py`: `_ADVANCED_KEYS` (L59–L63), `run_init` (L130) y helpers de prompts/parser de ayuda (leer en rangos `<= 200`).
- `src/mailquery/init_view.py`: `render_summary` (L39–L49).

## Refactors previos

Ninguno (`3` archivos dentro de límites).

## Decisiones aplicables

- **D-08:** Mantener `init_wizard.py <= 800`, `init_view.py <= 800` y `test_init_wizard.py <= 1.050`.

## Fases

**Tabla: Fases de M03**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `init_wizard.py` (ayuda, `--advanced`, lectura/preservación de 3 raíces) e `init_view.py` (`render_summary` con claves anidadas) | ✅ |
| 2 | Migrar y ampliar `tests/test_init_wizard.py` (`UT-CLI-25`, `UT-CLI-26`) y verificar `tests/test_cli_style.py` | ✅ |
| 3 | Correr compuerta final (`one`, `suite`, `cov`, `verify-milestone.py`), evidencia y propuestas | ✅ |

## Pruebas

- Actualizar `UT-CLI-25` y `UT-CLI-26` en `tests/test_init_wizard.py` para usar `[commands.*]` / `[runtime.*]`, verificar `--advanced` y resumen visual en las 3 claves nuevas (`commands.search.max_age`, `commands.attachments.enabled`, `commands.url_display`) y verificar preservación de `[commands.mcp]`.
- Comandos: `python3 scripts/run-test.py one tests/test_init_wizard.py` y `python3 scripts/run-test.py one tests/test_cli_style.py`.

## Documentación

Ayuda de `mailquery init --help` en `src/mailquery/init_wizard.py`.

## Actualizaciones de especificación

Proponer en `work/M03-proposals.md` las notas actualizadas de `UT-CLI-25` y `UT-CLI-26` para `docs/tests/cli-config.md`.

## Compuertas

- `python3 scripts/run-test.py one tests/test_init_wizard.py`
- `python3 scripts/run-test.py one tests/test_cli_style.py`
- `python3 scripts/run-test.py suite /tmp/mailquery-plan-paginacion-limites-y-config-logs/m03-suite.log`
- `python3 scripts/run-test.py cov /tmp/mailquery-plan-paginacion-limites-y-config-logs/m03-cov.log --include=src/mailquery/init_wizard.py,src/mailquery/init_view.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La de `RULES.md`.

## Definición de hecho

- `mailquery init` lee, preserva y escribe el esquema de 3 raíces, `--advanced` edita y resume en `init_view.py` las 3 claves nuevas, y toda la suite pasa en verde.

## Bitácora de progreso

**Tabla: Bitácora de progreso de M03**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-09 | 1 | `init_wizard.py` e `init_view.py` adaptados a las 3 raíces (`--advanced` y `render_summary` con rutas con puntos). |
| 2026-12-09 | 2 | `test_init_wizard.py` migrado a `[commands.*]`/`[runtime.*]`; preservación, `--advanced`, resumen y ayuda verificados. |
| 2026-12-09 | 3 | `one` (32 + 8 OK), `suite` (solo 16 fallos de smoke conocidos), `cov` (`init_wizard` 92.1%, `init_view` 100%) y `verify-milestone` PASS. |
