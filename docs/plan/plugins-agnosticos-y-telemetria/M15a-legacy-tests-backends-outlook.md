# M15a — Migración de tests legados de plugins, backends, Outlook y UID

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 10 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m15a`, creada desde la punta de la rama de lote.
- **Commit base:** `9935d6e` (punta de `batch-4` tras M14b + nota BITACORA). **Línea base de suite:** los 5 módulos legados están rojos en la base por imports retirados (R-01); el implementador captura la línea base exacta (fallos/skips) ejecutando la puerta ANTES de editar y la registra en `evidencia/M15a.md`. `test_outlook.py` es Outlook (Windows): en host macOS sus casos de ruta real se omiten por plataforma/config (skip preexistente, no enmascarar).
- **Depende de:** M13 (`cli.py` unificado y shims eliminados). **Usado por:** M16.
- **ACs:** AC-180, AC-185, AC-186, AC-188 (migración mecánica de tests legados de Outlook, plugins, backends, body sources y UID).

## Objetivo

Migrar de forma exclusivamente mecánica (0 cambios en `src/`) los 5 módulos legados `test_outlook.py`, `test_plugins.py`, `test_backends.py`, `test_body_sources.py` y `test_uid.py` al contrato agnóstico (`mailquery_plugins.*`, `BackendRegistry`, sobre plano de errores, `W_STORE_EXCLUDED`, `E_CLIENT_NOT_RUNNING`, `<driver>:` obligatorio), sin hacer crecer los archivos legados > 1.050 líneas.

## Alcance

- Actualizar (0 cambios en `src/`):
  - `tests/test_outlook.py` (≤ 7.769, NO-CRECEN): imports a `mailquery_plugins.outlook` + `BackendRegistry`; `E_OUTLOOK_NOT_RUNNING`→`E_CLIENT_NOT_RUNNING` (10 ocurrencias); `excluded_stores`→`W_STORE_EXCLUDED` (26); sobre plano (14); `get_backend`→registro (4).
  - `tests/test_plugins.py` (≤ 1.802, NO-CRECEN): retirar `mailquery.store`/`emlx`/`accounts` (3) y `RESERVED_DRIVER_NAMES`; sobre plano (14); `get_backend`→registro (1).
  - `tests/test_backends.py` (901, ≤ 1.050): imports a `mailquery_plugins.*` (10), `get_backend`→`BackendRegistry` (12), sin `excluded_stores` (3).
  - `tests/test_body_sources.py` (998, ≤ 1.050): imports a `mailquery_plugins.*` (4), retirar `mailquery.store`/`emlx`/`accounts` (2), `get_backend`→registro (2).
  - `tests/test_uid.py` (433, ≤ 1.050): retirar `from mailquery.backends import get_backend` (4) y `native_driver()` (7); `<driver>:` obligatorio; sobre plano (4).

## Fuera de alcance

- `src/*` (0 cambios) y el resto de slices de oleada 10 (M14a, M14b, M15b–M15e).

## Ámbito de escritura

- `tests/test_outlook.py` (sin crecer)
- `tests/test_plugins.py` (sin crecer)
- `tests/test_backends.py`
- `tests/test_body_sources.py`
- `tests/test_uid.py`
- `tests/fakes/run_cli.py`
- `tests/fixtures/outlook_cli_harness.py` (nuevo)
- `docs/plan/plugins-agnosticos-y-telemetria/M15a-legacy-tests-backends-outlook.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15a.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15a-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15a-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `9935d6e` (spec sin cambios desde M14b):

- RF-112 (L65–91), RF-114 (L92–121), RF-116 (L122–146), RF-117 (L147–159), RF-118 (L160–178).
- AC-180, AC-185, AC-186, AC-188 (bloque AC L332–355).
- `### Elementos que se eliminan` (L314–324) y `### Riesgos` (L325–328).

## Puntos de entrada en código

En `9935d6e` (ocurrencias medidas; relocalizar por búsqueda si la línea cambia): buscar en los 5 archivos del ámbito `mailquery.backends` (outlook 21 / plugins 2 / backends 10 / body_sources 4 / uid 1), `get_backend` (4/1/12/2/4), `native_driver` (uid 7), `excluded_stores` (26/1/3/0/0), sobre anidado `["error"]["code"]` (14/14/0/0/4), `E_OUTLOOK_NOT_RUNNING` (outlook 10), `mailquery.store`/`emlx`/`accounts` (plugins 3 / backends 1 / body_sources 2). Sustituir por `mailquery_plugins.*`, `BackendRegistry`, sobre plano, `W_STORE_EXCLUDED`, `E_CLIENT_NOT_RUNNING`, `<driver>:` obligatorio. Los params legados `mail_root=`/`accounts_db=`/`_platform_override` ya no aparecen en estos 5 archivos (0 ocurrencias); si emergen en la migración, retirar.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03, D-04, D-05:** migración mecánica (0 archivos en `src/`, 5 archivos de test); sin crecer `test_outlook.py` ni `test_plugins.py`.
- **No enmascarar (lección M14b):** si tras migrar los imports un test falla por un bug preexistente de `apple_mail` (`parse_native_id` str-only en `runtime.py:591` vs `base.py:277` int|str; `recipients()` uid str vs índice int; SQLite afinidad de hilo), NO debilitar la aserción ni añadir `skipIf` sobre la ruta del bug: registrar el fallo como conocido en `evidencia/M15a.md` y proponer el fix en `work/M15a-proposals.md` enrutado a M16 (D-05). Los skips por plataforma/config de host (Outlook en macOS) son preexistentes y se registran, no enmascaran bugs.
- **IDs de test:** comentarios en `tests/` pueden citar RF/AC del PRD y UT/TC del catálogo; NUNCA milestones ni IDs de plan. M15a no propone IDs nuevos (migración mecánica); `UT-PL-12` sigue libre.

## Known failures (D-05, NO-ENMASCARAR; enrutados a M16)

- **Watchdog timeout Outlook (regresión de núcleo):** `default_on_expire` → `context.abort_on_timeout` lanza en el hilo watchdog (swallowed); `search_plugins._context` no inyecta callback de salida. IDs: OL-04.01–06, UT-DR-10.01/02, UT-OL-ATT-03.03, OL-35.12. Los tests corren y fallan (sin skip).
- **`MessageNotFound` swallow en `plugins/runtime.py::_execute`:** `find_message` que lanza `MessageNotFound` se reporta `E_PLUGIN_FAILED` (exit 3) en vez de `E_USAGE` not-found con hint. IDs: OL-23.*, OL-35.* (absent/moved), OL-40.01/05.
- **`run_show` no llama `parse_native_id`:** `outlook:<short id malformado>` no se rechaza con `E_USAGE "expected a short id"`; cae a `E_PLUGIN_FAILED`. IDs: OL-32.01/02/04–06, OL-36.02/03.
- **`com_call_failed` sin mapa de razón en runtime:** errores COM inesperados salen `E_PLUGIN_FAILED` (exit 3) en vez de `E_INTERNAL` (exit 1). IDs: OL-03.04, OL-35.11, OL-40.05.
- **Goldens de error TC-09.03/09.04:** sobre antiguo `payload["error"]`; pendientes de actualizar (fuera del ámbito de escritura).
- **apple_mail preexistentes (fase 1):** `parse_native_id` int|str (UT-UID-03.01 + 18 UT-AM) y fallback `HTMLBody`→`Body` (UT-BOD-02.06).

## Fases

**Tabla: Fases de M15a**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Migrar `test_uid.py`, `test_backends.py`, `test_body_sources.py` y `test_plugins.py` (4/5; bugs apple_mail preexistentes → M16, sin enmascarar) | ✅ |
| 2 | M15a-2: reescritura estructural de `test_outlook.py` sin crecer + `tests/fakes/run_cli.py` + nuevo `tests/fixtures/outlook_cli_harness.py`; receta en `work/M15a-handoff.md` | ✅ |
| 3 | Ejecutar los 5 módulos con `tests.one`, verificar límites y escribir evidencia | ✅ |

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

- Los 5 módulos de test pasan en verde, O los fallos restantes son bugs preexistentes de `apple_mail` registrados como conocidos y enrutados a M16 (sin enmascarar), sin violar límites de `AGENTS.md`.
- Evidencia comprometida en la rama del milestone.

## Registro de progreso

**Tabla: Registro de progreso de M15a**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 2–3 | M15a-2 cerró `test_outlook.py` en 7767 líneas (0 cambios en `src/`); gate de 456 tests con los known-failures de núcleo enrutados a M16; con M16 mergeado (`919ec70`) quedan cerrados y la suite global pasa. |
