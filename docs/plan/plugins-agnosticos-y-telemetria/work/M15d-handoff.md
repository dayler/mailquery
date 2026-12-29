# Handoff M15d — Migración de tests legados de adjuntos y warnings

## Estado

- **Rama:** `feature/plugins-agnosticos-y-telemetria-m15d` (base de lote `feature/plugins-agnosticos-y-telemetria-batch-4`, `9935d6e`; brief `bdbea34`).
- **Implementación:** commit `b80d91a` (`test(m15d): migrate legacy attachment and warnings tests to the agnostic contract`), 3 archivos de test, +156/−83; 0 cambios en `src/` y `scripts/`.
- **Evidencia y propuestas:** en el commit siguiente de documentación (`evidencia/M15d.md`, `work/M15d-proposals.md`, este handoff).
- **Estado propuesto:** `M15d` implementado con **1 fallo conocido** (`UT-RMT-05.05`) enrutado a M16 (D-05), sin enmascarar.

## Hecho

- Línea base capturada en `bdbea34` antes de editar: 4 módulos = `Ran 84 tests`, `FAILED (errors=3)` (imports retirados: `outlook_com`, `get_backend`, `apple_mail` vía `tests.test_cli`); `test_attachments` ya verde (81 tests).
- `tests/test_attachments.py`: sin cambios (2130 líneas, sin crecimiento; no había imports retirados).
- `tests/test_remote_attachments.py` (988→1002): migrado a `mailquery_plugins.outlook.com_proxy`, `BackendRegistry` + entry point, `cli.main(..., home=...)`, sobre de error plano y `close_logging_handlers`.
- `tests/test_warnings_search.py` (560→574): migrado a `search.run_search(config, filters, registry=...)`, `OutlookBackend` real sobre `FakeOutlook` vía factory/entry point, scope `outlook:`, error plano y `close_logging_handlers`.
- `tests/test_warnings_integration.py` (763→810): sin dependencia de `tests.test_cli`; `excluded_stores` → `W_STORE_EXCLUDED` por `emit_warning`; `excluded_reason`; `W_FIRST_RUN` con driver; `close_logging_handlers`.
- Ejecuciones: `test_attachments` 81 OK; `test_remote_attachments` 24 con 1 fallo (UT-RMT-05.05); `test_warnings_search` 14 OK; `test_warnings_integration` 12 OK; los 4 juntos `Ran 131 tests`, `FAILED (failures=1)`.
- Compuerta en `b80d91a`: `verify-milestone` exit 0 (`status: PASS`, `functional_status: PASS`, `clean: True`, `python_files_checked: 3`); `git diff --check` exit 0.
- Compuerta final tras el commit de evidencia: `verify-milestone` exit 0 (`status: PASS`, `functional_status: PASS`, `clean: True`, `python_files_checked: 3`, `diff_stat: 7 files changed, 326 insertions(+), 89 deletions(-)`); `git diff --check` exit 0; sin cambios en `src/` ni `scripts/`.

## Pendiente / bloqueo abierto

- **Único fallo abierto:** `UT-RMT-05.05` (`tests/test_remote_attachments.py`). Causa preexistente en `src/` (`mailquery/attachments/engine.py::_reason_error` ignora `hint`/`detail` del `PluginError` de `outlook` y pierde el mensaje/hint de RF-31). No se tocó `src/` (fuera de alcance) ni se debilitó la aserción. Propuesta concreta en `work/M15d-proposals.md` §1, enrutada a **M16 (D-05)**.
- El DoD del brief limitaba los fallos conocidos a bugs de `apple_mail`; este es de `outlook`/motor de adjuntos, también preexistente. El orquestador decide si M16 aplica el fix antes de cerrar el lote o si se acepta como known-failure documentado.
- Sin más trabajo de M15d: no hay tests nuevos, goldens ni cambios de `src/`.

## Siguiente comando

1. Cuando M16 corrija el motor: `python3 scripts/run-test.py one tests/test_remote_attachments.py` (esperado `Ran 24 tests ... OK`) y después la compuerta:
   `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`
2. Revisar y aplicar `work/M15d-proposals.md` §2 en `docs/tests/log-output.md` (UT-OUT-06.02 y UT-OUT-06.05).

## Archivos

- Evidencia: `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15d.md`
- Propuestas: `docs/plan/plugins-agnosticos-y-telemetria/work/M15d-proposals.md`
- Handoff: `docs/plan/plugins-agnosticos-y-telemetria/work/M15d-handoff.md`
- Tests: `tests/test_remote_attachments.py`, `tests/test_warnings_search.py`, `tests/test_warnings_integration.py` (y `tests/test_attachments.py` sin cambios).
