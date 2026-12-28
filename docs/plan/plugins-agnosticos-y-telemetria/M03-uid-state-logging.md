# M03 — `uid` prefijado, `state.json` `schema: 3` y `logging_setup` con `_platform.py`

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 2 / 1. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-1`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m03`, creada desde la punta de la rama de lote.
- **Commit base:** `167be65709403d1fa18aa9438664d205de67fb31`. **Línea base de suite:** "Ran 2333 tests, OK (skipped=9)".
- **Depende de:** M01 (`_platform.py` y `errors.py`). **Usado por:** M09, M11, M13, M17.
- **ACs:** AC-179 (cero `sys.platform` directo en `state.py` y `logging_setup.py`), AC-185 (`uid` siempre prefijado, `state.json` `schema: 3` con `cursors["<driver>"]` y retirada de migración `schema: 1`).

## Objetivo

Exigir siempre `<driver>:` en `uid.py`, migrar `state.py` a `schema: 3` con cursores independientes por driver (sin migración `schema: 1`) y migrar `logging_setup.py` a `_platform.py` con reinicio limpio de `_current_run_id` al cerrar handlers.

## Alcance

- `src/mailquery/uid.py`:
  - Exigir siempre formato `<driver>:<native_id>` (rechazar `uid` sin prefijo con `E_USAGE`, exit 2).
  - Retirar toda referencia a `apple_mail`, `outlook` o `native_driver`.
- `src/mailquery/state.py`:
  - Adoptar `schema: 3` con `cursors: dict[str, Cursor]` (`last_date_received`, `last_uid`, `emitted_uids` con anillo de 1.000 por driver, `lookback_seconds`, `updated_at`), conservando intactas entradas de drivers no declarados o desinstalados.
  - Eliminar la migración automática `schema: 1 → 2`; cualquier `schema != 3` falla con `E_STATE_CORRUPT` (exit 3) con hint indicando renombrar o eliminar `~/.mailquery/state.json`.
  - Delegar bloqueo de archivos y permisos privados a `mailquery._platform` (cero `sys.platform` directo).
- `src/mailquery/logging_setup.py`:
  - Delegar permisos privados a `mailquery._platform` (cero `sys.platform` directo).
  - Restablecer `_current_run_id = "-"` al cerrar handlers para evitar fugas entre ejecuciones en proceso.
  - *(La retirada de `("backend", ...)` en `event=start` vive en `src/mailquery/cli.py` y la realiza M13.)*

## Fuera de alcance

- `cursors` en la salida JSON de `mailquery new` (`search.py`, M11).
- Configuración `[scope]` con prefijo obligatorio (M09).

## Ámbito de escritura

- `src/mailquery/uid.py`
- `src/mailquery/state.py`
- `src/mailquery/logging_setup.py`
- `tests/test_state_v3.py` (nuevo, ≤ 1.050 líneas; cubre `UT-UID-04`, `UT-ST-09` y permisos/reset de `logging_setup.py`)
- `docs/plan/plugins-agnosticos-y-telemetria/M03-uid-state-logging.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M03.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M03-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M03-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-112` (líneas 65–78) y `RF-115` (líneas 108–121).
- `ADR-61` (líneas 210–217) y ejemplo de `state.json` `schema: 3` (líneas 263–278).
- `AC-179`, `AC-185` (líneas 332–345).

## Puntos de entrada en código

En `3b5b5f2` (buscar por nombre):

- `src/mailquery/uid.py`: funciones de parseo/validación de `uid`.
- `src/mailquery/state.py`: `Cursor`, `AppState`, `StateStore`, `migrate_uid`, `_lock_fd`, `_state_to_payload`, `_state_from_payload`.
- `src/mailquery/logging_setup.py`: `setup_logging`, cierre de handlers y permisos privados.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03, D-04, D-05:** nuevos tests unitarios no-CLI (`UT-UID-04`, `UT-ST-09` y `logging_setup`) van en `tests/test_state_v3.py`; los tests CLI legados (`test_uid.py`, `test_state.py`, `test_logging.py`) se migran en M15a/M15e tras actualizar `cli.py`.

## Fases

**Tabla: Fases de M03**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Exigir `<driver>:` obligatorio en `uid.py` | ✅ |
| 2 | Migrar `state.py` a `schema: 3` por driver y usar `_platform.py` | ✅ |
| 3 | Migrar permisos de `logging_setup.py` a `_platform.py` y restablecer `_current_run_id = "-"` | ✅ |
| 4 | Tests (`UT-UID-04`, `UT-ST-09` y `logging_setup` en `test_state_v3.py`), evidencia y cierre | ✅ |

## Pruebas

- En `tests/test_state_v3.py`:
  - `UT-UID-04`: rechazo de `uid` sin prefijo con `E_USAGE` y aceptación de cualquier `<driver>:<native_id>` válido.
  - `UT-ST-09`: `schema: 3` con `cursors["<driver>"]`, conservación de drivers no declarados, anillo 1.000 por driver y rechazo de `schema != 3` (incluidos `1` y `2`) con `E_STATE_CORRUPT` + hint.
  - Permisos privados vía `_platform.py` y reinicio `_current_run_id = "-"` en `logging_setup.py`.
- Comando: `python3 scripts/run-test.py one tests/test_state_v3.py`

## Documentación

Ninguna (M16 actualiza documentos consumidores).

## Actualizaciones de especificación

Proponer en `work/M03-proposals.md`: avance de `RC-13`, `RC-28`, `RC-32`, retirada de `UT-ST-06` y alta de `UT-UID-04` / `UT-ST-09` en `docs/tests/state-backends.md`, `retired.md` y `acceptance-matrix.md`.

## Puertas

- `python3 scripts/run-test.py one tests/test_state_v3.py`
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m03-cov.log --include="src/mailquery/uid.py,src/mailquery/state.py,src/mailquery/logging_setup.py" -- tests/test_state_v3.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-1 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero `sys.platform` directo en los 3 módulos tocados.

## Definición de Hecho

- `uid.py`, `state.py` y `logging_setup.py` cumplen RF-112 y RF-115.
- Tests del ámbito en verde y límites cumplidos.
- Evidencia y propuestas comprometidas.

## Registro de progreso

**Tabla: Registro de progreso de M03**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–4 | `uid.py` prefijado, `state.py` `schema: 3` por driver con `_platform.py`, `logging_setup.py` con permisos `_platform` y reset de `_current_run_id`; `tests/test_state_v3.py` (43 tests) y evidencia; puertas en verde en `f722d00` (`cov` 100.0 %; evidencia/propuestas/handoff en commit posterior). |
