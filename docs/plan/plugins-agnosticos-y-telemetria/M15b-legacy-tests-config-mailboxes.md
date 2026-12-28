# M15b — Migración de tests legados de configuración, `init`, `mailboxes` y campos

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 10 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m15b`, creada desde la punta de la rama de lote.
- **Commit base:** (entregado por el orquestador al lanzar). **Línea base de suite:** (entregada por el orquestador al lanzar).
- **Depende de:** M13 (`cli.py` unificado y shims eliminados). **Usado por:** M16.
- **ACs:** AC-185, AC-186, AC-188 (migración mecánica de tests legados de configuración, `init`, `mailboxes` y `fields`).

## Objetivo

Migrar de forma exclusivamente mecánica (0 cambios en `src/`) los 6 módulos legados `test_config.py`, `test_config_cli.py`, `test_mailboxes_cli.py`, `test_init_wizard.py`, `test_fields.py` y `test_mailboxes.py` al contrato agnóstico (`<driver>:` obligatorio, `BackendRegistry`, sobre plano de errores, `source.location`, sin `excluded_stores`), sin hacer crecer los archivos legados > 1.050 líneas.

## Alcance

- Actualizar (0 cambios en `src/`):
  - `tests/test_config.py` (sin crecer sobre 1.699 líneas).
  - `tests/test_config_cli.py`, `tests/test_mailboxes_cli.py`, `tests/test_init_wizard.py`.
  - `tests/test_fields.py` (sin crecer sobre 1.483 líneas).
  - `tests/test_mailboxes.py`.

## Fuera de alcance

- `src/*` (0 cambios) y el resto de slices de oleada 10 (M14a, M14b, M15a, M15c–M15e).

## Ámbito de escritura

- `tests/test_config.py` (sin crecer)
- `tests/test_config_cli.py`
- `tests/test_mailboxes_cli.py`
- `tests/test_init_wizard.py`
- `tests/test_fields.py` (sin crecer)
- `tests/test_mailboxes.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M15b-legacy-tests-config-mailboxes.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15b.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15b-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15b-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `### Elementos que se eliminan` y `### Riesgos` (líneas 314–329).

## Puntos de entrada en código

En `3b5b5f2`: llamadas a `mail_root=`, `accounts_db=`, `_platform_override`, `["error"]["code"]`, `emlx_path`, `excluded_stores` y bloques `[scope."<cuenta>"]` sin prefijo en los 6 archivos del ámbito.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03, D-04, D-05:** migración mecánica (0 archivos en `src/`, 6 archivos de test); sin crecer `test_config.py` ni `test_fields.py`.

## Fases

**Tabla: Fases de M15b**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Migrar `test_config.py`, `test_config_cli.py` y `test_init_wizard.py` | ⚪ |
| 2 | Migrar `test_mailboxes_cli.py`, `test_mailboxes.py` y `test_fields.py` | ⚪ |
| 3 | Ejecutar los 6 módulos con `tests.one`, verificar límites y escribir evidencia | ⚪ |

## Pruebas

- Comando: `python3 scripts/run-test.py one tests/test_config.py tests/test_config_cli.py tests/test_mailboxes_cli.py tests/test_init_wizard.py tests/test_fields.py tests/test_mailboxes.py`

## Documentación

Ninguna.

## Actualizaciones de especificación

Ninguna (propuestas solo si algún test cambia de marca en `docs/tests/`).

## Puertas

- `python3 scripts/run-test.py one tests/test_config.py tests/test_config_cli.py tests/test_mailboxes_cli.py tests/test_init_wizard.py tests/test_fields.py tests/test_mailboxes.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero cambios en `src/` y cero crecimiento de `test_config.py` y `test_fields.py`.

## Definición de Hecho

- Los 6 módulos de test pasan en verde sin violar límites de `AGENTS.md`.
- Evidencia comprometida en la rama del milestone.

## Registro de progreso

**Tabla: Registro de progreso de M15b**

| Fecha | Fase | Nota |
|---|---|---|
