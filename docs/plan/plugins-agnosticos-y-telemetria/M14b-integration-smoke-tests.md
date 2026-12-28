# M14b — Sincronización de tests de integración, contenido, harness y humo

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 10 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m14b`, creada desde la punta de la rama de lote.
- **Commit base:** (entregado por el orquestador al lanzar). **Línea base de suite:** (entregada por el orquestador al lanzar).
- **Depende de:** M13 (`cli.py`, `cli_doctor.py`, `cli_help.py`). **Usado por:** M16.
- **ACs:** AC-183, AC-186, AC-188 (sincronización de integración, contenido, políticas de buzón, instalador de harness y tests de humo).

## Objetivo

Sincronizar las aserciones de contratos (sobre plano de errores, `<driver>:` obligatorio, `cursors`, `source.location`, retirada de `excluded_stores`, `--version` sin `backend`) en los 5 módulos de integración/humo y sus fixtures (0 cambios en `src/`), sin hacer crecer los archivos legados por encima de su límite.

## Alcance

- Actualizar (0 cambios en `src/`):
  - `tests/test_integration.py` (sin crecer sobre 2.927 líneas).
  - `tests/test_content_wiring.py` (sin crecer sobre 2.173 líneas).
  - `tests/test_include_mailbox_policy.py`.
  - `tests/test_harness_install.py`.
  - `tests/test_smoke.py` (sin crecer sobre 1.317 líneas).
  - `tests/fixtures/*`.

## Fuera de alcance

- `src/*` (0 cambios), `mcp_server.py` y `test_mcp_*.py` (M14a, en paralelo en oleada 10).
- Tests CLI legados (M15a–M15e, en paralelo en oleada 10).

## Ámbito de escritura

- `tests/test_integration.py` (sin crecer)
- `tests/test_content_wiring.py` (sin crecer)
- `tests/test_include_mailbox_policy.py`
- `tests/test_harness_install.py`
- `tests/test_smoke.py` (sin crecer)
- `tests/fixtures/*`
- `docs/plan/plugins-agnosticos-y-telemetria/M14b-integration-smoke-tests.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M14b.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M14b-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M14b-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `### Elementos que se eliminan` y `### Riesgos` (líneas 314–329).
- `AC-183`, `AC-186`, `AC-188` (líneas 340–351).

## Puntos de entrada en código

En `3b5b5f2`:

- `tests/test_harness_install.py` (L222), `tests/test_smoke.py` (L354, L420, L1028, L1297).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03, D-04, D-05:** 0 archivos en `src/`, 5 módulos de test + fixtures; sin crecer ningún archivo legado > 1.050 líneas.

## Fases

**Tabla: Fases de M14b**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Sincronizar `test_integration.py`, `test_content_wiring.py` y `tests/fixtures/*` | ⚪ |
| 2 | Sincronizar `test_include_mailbox_policy.py`, `test_harness_install.py` y `test_smoke.py` | ⚪ |
| 3 | Ejecutar los 5 módulos con `tests.one`, verificar límites y escribir evidencia | ⚪ |

## Pruebas

- Comando: `python3 scripts/run-test.py one tests/test_integration.py tests/test_content_wiring.py tests/test_include_mailbox_policy.py tests/test_harness_install.py tests/test_smoke.py`

## Documentación

Ninguna.

## Actualizaciones de especificación

Ninguna (propuestas solo si algún test cambia de marca en `docs/tests/`).

## Puertas

- `python3 scripts/run-test.py one tests/test_integration.py tests/test_content_wiring.py tests/test_include_mailbox_policy.py tests/test_harness_install.py tests/test_smoke.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero cambios en `src/` y cero crecimiento de `test_integration.py`, `test_content_wiring.py` y `test_smoke.py`.

## Definición de Hecho

- Los 5 módulos de integración/contenido/harness/humo pasan en verde sin violar límites de `AGENTS.md`.
- Evidencia comprometida en la rama del milestone.

## Registro de progreso

**Tabla: Registro de progreso de M14b**

| Fecha | Fase | Nota |
|---|---|---|
