# M15a — Migración de tests legados de plugins, backends, Outlook y UID

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 10 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m15a`, creada desde la punta de la rama de lote.
- **Commit base:** (entregado por el orquestador al lanzar). **Línea base de suite:** (entregada por el orquestador al lanzar).
- **Depende de:** M13 (`cli.py` unificado y shims eliminados). **Usado por:** M16.
- **ACs:** AC-180, AC-185, AC-186, AC-188 (migración mecánica de tests legados de Outlook, plugins, backends, body sources y UID).

## Objetivo

Migrar de forma exclusivamente mecánica (0 cambios en `src/`) los 5 módulos legados `test_outlook.py`, `test_plugins.py`, `test_backends.py`, `test_body_sources.py` y `test_uid.py` al contrato agnóstico (`mailquery_plugins.*`, `BackendRegistry`, sobre plano de errores, `W_STORE_EXCLUDED`, `E_CLIENT_NOT_RUNNING`, `<driver>:` obligatorio), sin hacer crecer los archivos legados > 1.050 líneas.

## Alcance

- Actualizar (0 cambios en `src/`):
  - `tests/test_outlook.py` (sin crecer sobre 7.769 líneas): migrar imports a `mailquery_plugins.outlook`, `BackendRegistry`, `W_STORE_EXCLUDED`, `E_CLIENT_NOT_RUNNING`, sobre plano, sin `excluded_stores`.
  - `tests/test_plugins.py` (sin crecer sobre 1.802 líneas): retirar referencias a `mailquery.store`/`emlx`/`accounts` y `RESERVED_DRIVER_NAMES`, sobre plano.
  - `tests/test_backends.py`, `tests/test_body_sources.py`: imports a `mailquery_plugins.*`, sin `native_driver()`.
  - `tests/test_uid.py`: retirar `from mailquery.backends import get_backend`, `<driver>:` obligatorio, sobre plano.

## Fuera de alcance

- `src/*` (0 cambios) y el resto de slices de oleada 10 (M14a, M14b, M15b–M15e).

## Ámbito de escritura

- `tests/test_outlook.py` (sin crecer)
- `tests/test_plugins.py` (sin crecer)
- `tests/test_backends.py`
- `tests/test_body_sources.py`
- `tests/test_uid.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M15a-legacy-tests-backends-outlook.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15a.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15a-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15a-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `### Elementos que se eliminan` y `### Riesgos` (líneas 314–329).

## Puntos de entrada en código

En `3b5b5f2`: referencias a `mail_root=`, `accounts_db=`, `_platform_override`, `["error"]["code"]`, `excluded_stores`, `mailquery.backends.get_backend`, `mailquery.store`/`emlx`/`accounts` y `mailquery.backends.outlook` en los 5 archivos del ámbito.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03, D-04, D-05:** migración mecánica (0 archivos en `src/`, 5 archivos de test); sin crecer `test_outlook.py` ni `test_plugins.py`.

## Fases

**Tabla: Fases de M15a**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Migrar `test_uid.py`, `test_backends.py`, `test_body_sources.py` y `test_plugins.py` | ⚪ |
| 2 | Migrar `test_outlook.py` sin crecer | ⚪ |
| 3 | Ejecutar los 5 módulos con `tests.one`, verificar límites y escribir evidencia | ⚪ |

## Pruebas

- Comando: `python3 scripts/run-test.py one tests/test_outlook.py tests/test_plugins.py tests/test_backends.py tests/test_body_sources.py tests/test_uid.py`

## Documentación

Ninguna.

## Actualizaciones de especificación

Ninguna (propuestas solo si algún test cambia de marca en `docs/tests/`).

## Puertas

- `python3 scripts/run-test.py one tests/test_outlook.py tests/test_plugins.py tests/test_backends.py tests/test_body_sources.py tests/test_uid.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero cambios en `src/` y cero crecimiento de `test_outlook.py` y `test_plugins.py`.

## Definición de Hecho

- Los 5 módulos de test pasan en verde sin violar límites de `AGENTS.md`.
- Evidencia comprometida en la rama del milestone.

## Registro de progreso

**Tabla: Registro de progreso de M15a**

| Fecha | Fase | Nota |
|---|---|---|
