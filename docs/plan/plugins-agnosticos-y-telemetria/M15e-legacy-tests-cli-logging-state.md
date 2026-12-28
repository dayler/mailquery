# M15e — Migración de tests legados de CLI, `logging` y `state`

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 10 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m15e`, creada desde la punta de la rama de lote.
- **Commit base:** (entregado por el orquestador al lanzar). **Línea base de suite:** (entregada por el orquestador al lanzar).
- **Depende de:** M13 (`cli.py` unificado, `event=start` sin `backend=` y shims eliminados). **Usado por:** M16.
- **ACs:** AC-179 (`UT-LOG-03`: `event=start` sin `backend=`), AC-185 (`state.json` `schema: 3` y `<driver>:` obligatorio), AC-186 (sobre plano de errores en `test_cli.py`), AC-188 (`--version`, `source.location`, sin `excluded_stores`).

## Objetivo

Migrar de forma exclusivamente mecánica (0 cambios en `src/`) los 3 módulos legados `test_cli.py`, `test_logging.py` y `test_state.py` al contrato agnóstico post-M13 —añadiendo la aserción `UT-LOG-03` de `event=start` sin `backend=` en `tests/test_logging.py`— sin hacer crecer `test_cli.py` ni `test_state.py`.

## Alcance

- Actualizar (0 cambios en `src/`):
  - `tests/test_cli.py` (sin crecer sobre 4.536 líneas): migrar llamadas a `cli.main` (`mail_root`/`accounts_db`/`_platform_override` → `BackendRegistry`), sobre plano de errores (`code`/`errors`), `--version` sin `backend` y `<driver>:` obligatorio.
  - `tests/test_logging.py` (≤ 1.050 líneas): actualizar imports post-extracción y añadir/actualizar la aserción `UT-LOG-03` verificando que `event=start` omite `backend=`.
  - `tests/test_state.py` (sin crecer sobre 1.176 líneas): actualizar imports post-extracción y aserciones al contrato `schema: 3`.

## Fuera de alcance

- `src/*` (0 cambios) y el resto de slices de oleada 10 (M14a, M14b, M15a–M15d).

## Ámbito de escritura

- `tests/test_cli.py` (sin crecer)
- `tests/test_logging.py`
- `tests/test_state.py` (sin crecer)
- `docs/plan/plugins-agnosticos-y-telemetria/M15e-legacy-tests-cli-logging-state.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15e.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15e-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15e-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-112` (líneas 65–78), `### Elementos que se eliminan` y `### Riesgos` (líneas 314–329).
- `AC-179` (líneas 332–334).

## Puntos de entrada en código

En `3b5b5f2`: llamadas a `mail_root=`, `accounts_db=`, `_platform_override`, `["error"]["code"]`, `backend=` en logs y `mailquery.backends.get_backend` en los 3 archivos del ámbito.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03, D-05:** migración mecánica (0 archivos en `src/`, 3 archivos de test); sin crecer `test_cli.py` ni `test_state.py`.

## Fases

**Tabla: Fases de M15e**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Migrar `test_logging.py` (`UT-LOG-03` sin `backend=`) y `test_state.py` (sin crecer) | ⚪ |
| 2 | Migrar `test_cli.py` sin crecer | ⚪ |
| 3 | Ejecutar los 3 módulos con `tests.one`, verificar límites y escribir evidencia | ⚪ |

## Pruebas

- `UT-LOG-03` en `tests/test_logging.py`: verificar que `event=start` omite `backend=` (AC-179).
- Comando: `python3 scripts/run-test.py one tests/test_cli.py tests/test_logging.py tests/test_state.py`

## Documentación

Ninguna.

## Actualizaciones de especificación

Ninguna (propuestas solo si algún test cambia de marca en `docs/tests/`).

## Puertas

- `python3 scripts/run-test.py one tests/test_cli.py tests/test_logging.py tests/test_state.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero cambios en `src/`, `UT-LOG-03` en verde y cero crecimiento de `test_cli.py` y `test_state.py`.

## Definición de Hecho

- Los 3 módulos de test (`test_cli.py`, `test_logging.py`, `test_state.py`) pasan en verde sin violar límites de `AGENTS.md`.
- `UT-LOG-03` verifica `event=start` sin `backend=`.
- Evidencia comprometida en la rama del milestone.

## Registro de progreso

**Tabla: Registro de progreso de M15e**

| Fecha | Fase | Nota |
|---|---|---|
