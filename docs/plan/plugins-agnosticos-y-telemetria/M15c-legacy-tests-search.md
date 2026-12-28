# M15c — Migración de tests legados de búsqueda, `group_count` y multidriver

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 10 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m15c`, creada desde la punta de la rama de lote.
- **Commit base:** (entregado por el orquestador al lanzar). **Línea base de suite:** (entregada por el orquestador al lanzar).
- **Depende de:** M13 (`cli.py` unificado y shims eliminados). **Usado por:** M16.
- **ACs:** AC-185, AC-186, AC-188 (migración mecánica de tests legados de búsqueda, cursors, agrupación y multidriver).

## Objetivo

Migrar de forma exclusivamente mecánica (0 cambios en `src/`) los 8 módulos legados `test_search.py`, `test_group_count.py`, `test_multidriver.py`, `test_search_matches.py`, `test_show_native_id.py`, `test_search_cursor.py`, `test_search_limits.py` y `test_search_text_any.py` al contrato agnóstico (`BackendRegistry`, `cursors`, `source.location`, sobre plano de errores, `<driver>:` obligatorio), sin hacer crecer los archivos legados > 1.050 líneas.

## Alcance

- Actualizar (0 cambios en `src/`):
  - `tests/test_search.py` (sin crecer sobre 3.876 líneas).
  - `tests/test_group_count.py` (sin crecer sobre 1.830 líneas).
  - `tests/test_multidriver.py` (sin crecer sobre 1.596 líneas).
  - `tests/test_search_matches.py`, `tests/test_show_native_id.py`, `tests/test_search_cursor.py`, `tests/test_search_limits.py`, `tests/test_search_text_any.py`.

## Fuera de alcance

- `src/*` (0 cambios) y el resto de slices de oleada 10 (M14a, M14b, M15a, M15b, M15d, M15e).

## Ámbito de escritura

- `tests/test_search.py` (sin crecer)
- `tests/test_group_count.py` (sin crecer)
- `tests/test_multidriver.py` (sin crecer)
- `tests/test_search_matches.py`
- `tests/test_show_native_id.py`
- `tests/test_search_cursor.py`
- `tests/test_search_limits.py`
- `tests/test_search_text_any.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M15c-legacy-tests-search.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15c.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15c-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15c-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `### Elementos que se eliminan` y `### Riesgos` (líneas 314–329).

## Puntos de entrada en código

En `3b5b5f2`: llamadas a `mail_root=`, `accounts_db=`, `_platform_override`, `["error"]["code"]`, `emlx_path`, `cursor` en `new` y `[scope]` sin prefijo en los 8 archivos del ámbito.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03, D-04, D-05:** migración mecánica (0 archivos en `src/`, 8 archivos de test del área de búsqueda); sin crecer `test_search.py`, `test_group_count.py` ni `test_multidriver.py`.

## Fases

**Tabla: Fases de M15c**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Migrar `test_search.py`, `test_group_count.py` y `test_multidriver.py` sin crecer | ⚪ |
| 2 | Migrar `test_search_matches.py`, `test_show_native_id.py`, `test_search_cursor.py`, `test_search_limits.py` y `test_search_text_any.py` | ⚪ |
| 3 | Ejecutar los 8 módulos con `tests.one`, verificar límites y escribir evidencia | ⚪ |

## Pruebas

- Comando: `python3 scripts/run-test.py one tests/test_search.py tests/test_group_count.py tests/test_multidriver.py tests/test_search_matches.py tests/test_show_native_id.py tests/test_search_cursor.py tests/test_search_limits.py tests/test_search_text_any.py`

## Documentación

Ninguna.

## Actualizaciones de especificación

Ninguna (propuestas solo si algún test cambia de marca en `docs/tests/`).

## Puertas

- `python3 scripts/run-test.py one tests/test_search.py tests/test_group_count.py tests/test_multidriver.py tests/test_search_matches.py tests/test_show_native_id.py tests/test_search_cursor.py tests/test_search_limits.py tests/test_search_text_any.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero cambios en `src/` y cero crecimiento de `test_search.py`, `test_group_count.py` y `test_multidriver.py`.

## Definición de Hecho

- Los 8 módulos de test pasan en verde sin violar límites de `AGENTS.md`.
- Evidencia comprometida en la rama del milestone.

## Registro de progreso

**Tabla: Registro de progreso de M15c**

| Fecha | Fase | Nota |
|---|---|---|
