# M15d — Migración de tests legados de adjuntos y warnings

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 10 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m15d`, creada desde la punta de la rama de lote.
- **Commit base:** (entregado por el orquestador al lanzar). **Línea base de suite:** (entregada por el orquestador al lanzar).
- **Depende de:** M13 (`cli.py` unificado y shims eliminados). **Usado por:** M16.
- **ACs:** AC-186, AC-188 (migración mecánica de tests legados de adjuntos y warnings).

## Objetivo

Migrar de forma exclusivamente mecánica (0 cambios en `src/`) los 4 módulos legados `test_attachments.py`, `test_remote_attachments.py`, `test_warnings_search.py` y `test_warnings_integration.py` al contrato agnóstico (`BackendRegistry`, sobre plano de errores, `source.location`, `W_*` extensible), sin hacer crecer `test_attachments.py`.

## Alcance

- Actualizar (0 cambios en `src/`):
  - `tests/test_attachments.py` (sin crecer sobre 2.130 líneas).
  - `tests/test_remote_attachments.py`.
  - `tests/test_warnings_search.py`.
  - `tests/test_warnings_integration.py`.

## Fuera de alcance

- `src/*` (0 cambios) y el resto de slices de oleada 10 (M14a, M14b, M15a–M15c, M15e).

## Ámbito de escritura

- `tests/test_attachments.py` (sin crecer)
- `tests/test_remote_attachments.py`
- `tests/test_warnings_search.py`
- `tests/test_warnings_integration.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M15d-legacy-tests-attachments-warnings.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15d.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15d-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15d-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `### Elementos que se eliminan` y `### Riesgos` (líneas 314–329).

## Puntos de entrada en código

En `3b5b5f2`: llamadas a `mail_root=`, `accounts_db=`, `_platform_override`, `["error"]["code"]`, `emlx_path` y warnings de clientes en los 4 archivos del ámbito.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03, D-05:** migración mecánica (0 archivos en `src/`, 4 archivos de test); sin crecer `test_attachments.py`.

## Fases

**Tabla: Fases de M15d**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Migrar `test_attachments.py` (sin crecer) y `test_remote_attachments.py` | ⚪ |
| 2 | Migrar `test_warnings_search.py` y `test_warnings_integration.py` | ⚪ |
| 3 | Ejecutar los 4 módulos con `tests.one`, verificar límites y escribir evidencia | ⚪ |

## Pruebas

- Comando: `python3 scripts/run-test.py one tests/test_attachments.py tests/test_remote_attachments.py tests/test_warnings_search.py tests/test_warnings_integration.py`

## Documentación

Ninguna.

## Actualizaciones de especificación

Ninguna (propuestas solo si algún test cambia de marca en `docs/tests/`).

## Puertas

- `python3 scripts/run-test.py one tests/test_attachments.py tests/test_remote_attachments.py tests/test_warnings_search.py tests/test_warnings_integration.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero cambios en `src/` y cero crecimiento de `test_attachments.py`.

## Definición de Hecho

- Los 4 módulos de test pasan en verde sin violar límites de `AGENTS.md`.
- Evidencia comprometida en la rama del milestone.

## Registro de progreso

**Tabla: Registro de progreso de M15d**

| Fecha | Fase | Nota |
|---|---|---|
