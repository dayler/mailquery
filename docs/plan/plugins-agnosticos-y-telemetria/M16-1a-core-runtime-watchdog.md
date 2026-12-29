# M16-1a — Runtime de plugins y watchdog (parte 1a de M16, fixes de núcleo)

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (UC 1). **Oleada / lote:** 11 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m16` (compartida por 1a/1b/1c/2, secuenciales en este worktree).
- **Commit base:** `a79ca67`. **Depende de:** M15a–e mergeados en batch-4. **Usado por:** M16-1b (validador `int|str` de F-03).
- **ACs:** AC-16/RF-50 (sobre plano; reason no mapeado ⇒ `E_PLUGIN_FAILED`), AC-181 (`abort_on_timeout` agnóstico), AC-179/AC-180 (frontera de imports).
- **Spec de fixes (leer entero, 186 l.):** `work/M16-core-fixes-spec.md` §2 (F-01, F-02, F-03, F-04), §6 fila M16-1a, §8 (D-A=A, D-C=A), §9 límites. Las líneas del spec son orientativas en `49a4320`; relocalizar por función.

## Objetivo

Corregir en el núcleo: F-01 (watchdog de timeout aborta el proceso con `E_CLIENT_TIMEOUT` plano + `os._exit(3)`, inyectado por `search_plugins._context`, agnóstico), F-02 (propagar `MessageNotFound` en `runtime._execute` ambos modos + actualizar docstring `base.py`), F-03 (validador `parse_native_id` acepta `int|str`, rechaza `bool`/`None`/otros), F-04 (reconciliar tests/catálogo `com_call_failed` a `E_PLUGIN_FAILED` + `plugin_code E_OUTLOOK_COM_UNAVAILABLE`, opción A, SIN cambio de protocolo).

## Ámbito de escritura

- `src/mailquery/plugins/runtime.py` (790 → **≤800**, ≤10 líneas netas; si no, extraer helper a módulo nuevo `src/mailquery/<helper>.py` ≤800), `src/mailquery/plugins/api.py`, `src/mailquery/search_plugins.py`, `src/mailquery/backends/base.py`, `src/mailquery/cli_doctor.py` (solo `bind_command("doctor")` en `_plugin_checks`; ampliación autorizada por el orquestador el 2026-12-28 por el gap de doctor-mode de F-01).
- `tests/test_outlook.py` (**sin crecer** ≤7769: timeout/doctor OL-04/UT-DR-10/OL-35.12, MessageNotFound OL-23/31.06/34.04/35/36.03/40.01, F-04 OL-03.04/35.11/40.05/`test_com_internal_error`, stderr plano OL-04.01/.02), `tests/test_plugins.py` (≤1802), `tests/test_plugins_v1.py` (nuevo `UT-ERR-06` validador), `tests/test_multidriver.py` (≤1596).
- `tests/fakes/run_cli.py`, `tests/fixtures/outlook_cli_harness.py` (solo fusión de entry points instalados con el fake Outlook para UT-DR-10; ampliación autorizada por el orquestador el 2026-12-28).
- `docs/plan/plugins-agnosticos-y-telemetria/M16-1a-core-runtime-watchdog.md`, `evidencia/M16-1a.md`, `work/M16-1a-handoff.md`, `work/M16-1a-proposals.md`.

## Fuera de alcance

- `src/mailquery/cli.py`, `search.py`, `attachments/engine.py` (M16-1b); plugins `apple_mail`/`outlook` (M16-1c); AST/versión/docs UC1 (M16-2). `docs/tests/` (scribe/orquestador). `src/mailquery/native_ids.py` (F-10 opción A: no tocar). La captura de `MessageNotFound` en `cli._run_attachment` va en M16-1b.

## Decisiones aplicables

- **D-14** (split de M16), **D-15**: D-A=A (`com_call_failed` ⇒ `E_PLUGIN_FAILED` por RF-50/AC-16/UT-ERR-01.03/05.05; reconciliar tests/catálogo, NO abrir vía a `E_INTERNAL`), D-C=A (mantener `worker_thread`). **D-05 / NO-ENMASCARAR:** reconciliar F-04 es alineación al contrato aprobado, NO debilitar aserciones ni skip; citar el contrato en la propuesta. F-02: cualquier otro fallo no mapeado sigue `E_PLUGIN_FAILED`.

## Baseline de known-failures

- **Resolución de scope (orquestador, 2026-12-28):** `cli_doctor._plugin_checks` no llamaba `bind_command("doctor")`, así que `Watchdog.doctor_mode` quedaba falso y el `doctor_handler` no se invocaba (OL-04.03/.04 y UT-DR-10 esperaban 60 s). Se autoriza tocar solo `src/mailquery/cli_doctor.py` para enlazar el comando antes de los checks y se corrigen OL-04.01/.06 en `tests/test_outlook.py` para declarar cuenta en el subproceso.
- **Resolución de scope 2 (orquestador, 2026-12-28):** `run_cli.py`/`registry_for` inyectaban solo el fake Outlook y el plugin `graph` de UT-DR-10 nunca se descubría (E_DRIVER_UNKNOWN). Se autoriza ampliar a `tests/fixtures/outlook_cli_harness.py` (y `tests/fakes/run_cli.py` si hace falta) para fusionar `installed_entry_points()` con el fake, y reconciliar UT-DR-10 a la arquitectura actual de secciones `plugins[]` sin crecer `test_outlook.py` (≤7769).
- Spec §4 (base batch-4): M15a 456 tests / 82 fallos / 1 skip host; M14b 181 / 23 / 4. Los que cubre 1a (F-01 ~10, F-02, F-03 `UT-UID-03.01`+`UT-AM`+`OL-31.05`, F-04) deben pasar tras el fix; el resto sigue known hasta 1b/1c/2. Capturar lista íntegra con `suite` si `one` trunca.

## Puertas

- `PYTHONPATH=src python3 scripts/run-test.py one tests/test_outlook.py tests/test_plugins.py tests/test_plugins_v1.py tests/test_multidriver.py` (el venv compartido apunta al checkout principal; usar `PYTHONPATH=src` del worktree).
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`
- Logs en `/tmp/mplan-plugins-agnosticos-y-telemetria`, `UV_CACHE_DIR=/tmp/mplan-plugins-agnosticos-y-telemetria/uv-cache`. Salida ≤60 líneas; suite completa y cov global solo en M16-2.

## Evidencia / Definición de Hecho

- `evidencia/M16-1a.md` ≤35 líneas con campos Git, ACs -> tests, one, suite ("diferida a M16-2"), cov (diferida), Goldens, Handoff, Riesgos/deuda. F-01..F-04 cerrados con tests en verde (o known restantes documentados y enrutados). 0 cambios fuera de scope; `runtime.py` ≤800. Commits en rama m16 (evidencia+proposals). Handoff limpio al acercarse a ~100 calls. Final ≤60 líneas.
