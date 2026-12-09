# M06 — Corte limpio de `config.toml` (retirada de shim heredado)

- **Especificación:** `docs/changes/paginacion-limites-y-config.md` (completa `AC-176`).
- **Ola / lote:** 5 / 2 (en paralelo con M07). **Rama de lote:** `feature/paginacion-limites-y-config-batch-2`. **Rama de milestone:** `feature/paginacion-limites-y-config-m06`, creada desde el tip del lote.
- **Commit base:** `0299e6f35cd2044867cf1f8bc17e6ad0bc0d33d8`. **Línea base de suite:** `Ran 2277 tests in 140.493s — FAILED (failures=14, errors=2, skipped=11)`.
- **Depende de:** M05 (fixtures migrados). **Usado por:** M08.
- **ACs:** AC-176 (completo: rechazo de las 6 secciones heredadas de primer nivel con `E_CONFIG_INVALID` + hint de migración).

## Objetivo

Retirar el adaptador de compatibilidad temporal de `config_schema.py`, rechazar todas las secciones heredadas de primer nivel (`[search]`, `[new]`, `[attachments]`, `[content]`, `[logging]`, `[lock]`) con `E_CONFIG_INVALID` y un `hint` explícito que indique su nueva ubicación, y migrar `tests/test_config.py` completo al esquema de 3 raíces sin aumentar sus `1.699` líneas.

## Alcance

- Eliminar de `src/mailquery/config_schema.py` el shim temporal introducido en M01.
- En `_unknown_top_level` / parseo raíz de `config_schema.py`, detectar las 6 secciones heredadas (`search`, `new`, `attachments`, `content`, `logging`, `lock`) y emitir `E_CONFIG_INVALID` (exit 2) con `hint` de migración explícito (p. ej. `[search] moved to [commands.search]`, `[content] moved to [commands] (url_display)`, `[logging] moved to [runtime.logging]`, `[lock] moved to [runtime.lock]`, `[new] moved to [commands.new]`, `[attachments] moved to [commands.attachments]`).
- Actualizar el docstring de `src/mailquery/plugins/api.py` (L76: `[attachments].timeout_seconds` → `[commands.attachments].timeout_seconds`).
- Migrar todos los casos de `tests/test_config.py` al esquema de 3 raíces y sus mensajes nuevos (sin superar sus `1.699` líneas base).
- Ampliar `tests/test_config_reorg.py` con `UT-CFG-11.09`–`.15` verificando el rechazo de cada una de las 6 secciones heredadas y sus `hint`s exactos, además de claves desconocidas en `[commands]` y `[runtime]`.

## Fuera de alcance

- `search.py` y límites `500`/`200`/`100` (M07, paralelo en ola 5).
- Documentación de usuario (`README*`, `SKILL.md`, `docs/INTERFACES.md`) (M10).

## Alcance de escritura

- `src/mailquery/config_schema.py` (`<= 800`)
- `src/mailquery/plugins/api.py` (docstring L76, sin crecer sobre `876`)
- `tests/test_config.py` (sin crecer sobre `1.699`)
- `tests/test_config_reorg.py` (`<= 1.050`)
- `src/mailquery/config.py` (solo `load_logging_config`; alcance ampliado por el orquestador en el relevo del 2026-12-09 para retirar la lectura de la antigua `[logging]`)
- `docs/plan/paginacion-limites-y-config/M06-corte-limpio-config-3-raices.md`
- `docs/plan/paginacion-limites-y-config/evidence/M06.md`
- `docs/plan/paginacion-limites-y-config/work/M06-handoff.md`
- `docs/plan/paginacion-limites-y-config/work/M06-proposals.md`

## Especificación

Rangos de `docs/changes/paginacion-limites-y-config.md`:

- Bloque 4 (Corte limpio para 3.0.0): L104–L106
- Requerimiento `RF-111` (Rechazo de secciones heredadas): L174–L175
- Criterio `AC-176`: L210–L211

## Puntos de entrada en el código

- `src/mailquery/config_schema.py`: adaptador temporal heredado y `_unknown_top_level`.
- `src/mailquery/plugins/api.py`: L76.
- `tests/test_config.py`: todos los fixtures TOML y aserciones de error.

## Refactors previos

Ninguno (completa la fase Contract de `D-02`).

## Decisiones aplicables

- **D-02:** Retirada del shim y rechazo limpio en `3.0.0`.
- **D-08:** `src/mailquery/plugins/api.py` no debe crecer sobre `876` líneas y `tests/test_config.py` no debe crecer sobre `1.699` líneas; casos nuevos van en `tests/test_config_reorg.py`.

## Fases

**Tabla: Fases de M06**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Retirar shim en `config_schema.py`, añadir rechazo explícito con hint de las 6 secciones heredadas, actualizar `plugins/api.py` | ✅ |
| 2 | Migrar `tests/test_config.py` y añadir `UT-CFG-11.09`–`.15` en `tests/test_config_reorg.py` | ✅ |
| 3 | Correr `one`, `suite`, `cov` y `verify-milestone.py`; evidencia y propuestas | ✅ |

## Pruebas

- Extender `UT-CFG-11` en `tests/test_config_reorg.py`:
  - `UT-CFG-11.09`..`.14` (N): rechazo individual de `[search]`, `[new]`, `[attachments]`, `[content]`, `[logging]`, `[lock]` ⇒ `E_CONFIG_INVALID` (exit 2) con el `hint` que nombra la ruta nueva (`[commands.search]`, `[commands.new]`, `[commands.attachments]`, `[commands].url_display`, `[runtime.logging]`, `[runtime.lock]`).
  - `UT-CFG-11.15` (N): `load_logging_config` y `load_mcp_config` ante un archivo con secciones heredadas siguen sin lanzar en `mcp serve` y devuelven defaults seguros (el proceso hijo devuelve `E_CONFIG_INVALID`).
- Comandos: `python3 scripts/run-test.py one tests/test_config.py`, `python3 scripts/run-test.py one tests/test_config_reorg.py`.

## Documentación

Ninguna fuera de `plugins/api.py` docstring y propuestas de catálogo.

## Actualizaciones de especificación

Proponer en `work/M06-proposals.md` la actualización de `docs/tests/cli-config.md` (`UT-CFG-01`–`08`, `UT-CFG-11.09`–`.15`) y `docs/tests/plugins.md`.

## Compuertas

- `python3 scripts/run-test.py one tests/test_config.py`
- `python3 scripts/run-test.py one tests/test_config_reorg.py`
- `python3 scripts/run-test.py suite /tmp/mailquery-plan-paginacion-limites-y-config-logs/m06-suite.log`
- `python3 scripts/run-test.py cov /tmp/mailquery-plan-paginacion-limites-y-config-logs/m06-cov.log --include=src/mailquery/config_schema.py,src/mailquery/plugins/api.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La de `RULES.md`, más confirmación de que `tests/test_config.py <= 1699` líneas.

## Definición de hecho

- Cualquier sección heredada en `config.toml` falla con `E_CONFIG_INVALID` y su `hint` de migración; toda la suite completa pasa en verde sin compatibilidad heredada.

## Bitácora de progreso

**Tabla: Bitácora de progreso de M06**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-09 | 1–3 | Shim retirado y secciones heredadas rechazadas con hint; tests migrados; `suite`, `cov` y `verify-milestone.py` en verde con los 16 fallos de entorno de la línea base. Evidencia y propuestas en el plan. |
