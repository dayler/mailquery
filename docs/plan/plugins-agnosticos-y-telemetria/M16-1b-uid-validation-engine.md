# M16-1b — Validación de uid y errores de adjuntos (parte 1b de M16, fixes de núcleo)

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (UC 1). **Oleada / lote:** 11 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m16` (compartida por 1a/1b/1c/2, secuenciales; NO merges).
- **Commit base:** punta actual de m16 tras 1a (`678ad39`). **Depende de:** M16-1a (F-03 validador `int|str` ya en verde). **Usado por:** M16-1c, M16-2.
- **ACs:** AC-181/RF-50 (validación de uid agnóstica, sobre plano), AC-16 (no encontrado ⇒ `E_USAGE`), AC-186/AC-188.
- **Spec de fixes (leer entero, 186 l.):** `work/M16-core-fixes-spec.md` §2 (F-05, F-08, F-02 captura), §6 fila M16-1b, §8 (D-B=A para F-10 que va en M16-2), §9 límites. Líneas orientativas; relocalizar por función. Handoff de 1a: `work/M16-1a-handoff.md`.

## Objetivo

F-05: validar la parte nativa con `parse_native_id` del driver instalado **antes de crear home/config/store** en `cli._show_selection` (show) y `cli._parse_command_uid` (attachment); `invalid_uid`/`not_found` ⇒ `E_USAGE` (exit 2) con `invalid uid part '<native>': <detail>` + hint, sin crear home/caché; otro fallo ⇒ `E_PLUGIN_FAILED`. `run_show`/`_show_command` usan la parte nativa ya validada y tipada por `parse_native_id` para `find_message`/`recipients`/`_recipient_lists`, mostrando el uid prefijado original. F-08: `attachments/engine.py::_driver_error`/`_reason_error` conserva `hint`/`detail` del `PluginError(Reason.TIMEOUT)` (duck typing, **sin** importar `mailquery.plugins`), `E_CLIENT_TIMEOUT` exit 3, fallback a `_REASON_RULES["timeout"]`. F-02 (captura): `cli._run_attachment` captura `MessageNotFound` alrededor de `find_message` ⇒ `_attachment_not_found(show_uid, exc.hint)` exit 2, fila de caché intacta.

## Ámbito de escritura

- `src/mailquery/cli.py` (1947, **NO crecer**), `src/mailquery/search.py` (3124, **NO crecer**), `src/mailquery/attachments/engine.py` (975, **NO crecer**); helper nuevo `src/mailquery/<helper>.py` ≤800 si hace falta (extraer, no amontonar).
- `tests/test_outlook.py` (**sin crecer** ≤7769: OL-32.01/.02/.04/.05 parte prefijada, OL-36.02/.03, OL-23.01/.02/.06, OL-35.01 rama attachment, OL-31.06 no-encontrado; reconciliar uids sin prefijo al error de prefijo obligatorio), `tests/test_remote_attachments.py` (UT-RMT-05.05), `tests/test_cli.py` (≤4536), `tests/test_uid.py`, `tests/test_search.py` (≤3873), `tests/test_attachments.py` (≤2130).
- `docs/plan/plugins-agnosticos-y-telemetria/M16-1b-uid-validation-engine.md`, `evidencia/M16-1b.md`, `work/M16-1b-handoff.md`, `work/M16-1b-proposals.md`.

## Fuera de alcance

- `runtime.py`/`api.py`/`search_plugins.py`/`base.py`/`cli_doctor.py` (1a, ya hecho); plugins `apple_mail`/`outlook` (1c); `native_ids.py` (F-10 opción A: no tocar); AST/versión/docs (M16-2). `docs/tests/` (scribe). **F-10 (OL-32.06) y goldens TC-09.03/.04 y OL-35.13 van en M16-2**, no aquí.

## Decisiones aplicables

- **D-14/D-15**, **D-05/NO-ENMASCARAR**: reconciliar uids sin prefijo (OL-32.01/.02/.04/.05) al contrato de prefijo obligatorio es alineación, NO debilitar aserciones ni skip; citar contrato. F-08 sin importar `mailquery.plugins` (frontera AC-180). Cualquier fallo no mapeado sigue `E_PLUGIN_FAILED` (AC-16).

## Baseline de known-failures

- Spec §4 y handoff 1a: tras 1a quedan 42 known (1b/1c/2). Los que cubre 1b (F-05 OL-32/36/23/35.01, F-08 UT-RMT-05.05, F-02 captura OL-31.05/attachment) deben pasar; el resto sigue known hasta 1c/2. Gate no debe mostrar fallos NUEVOS fuera del baseline.

## Puertas

- `PYTHONPATH=src python3 scripts/run-test.py one tests/test_outlook.py tests/test_remote_attachments.py tests/test_cli.py tests/test_uid.py tests/test_search.py tests/test_attachments.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`
- Logs `/tmp/mplan-plugins-agnosticos-y-telemetria`, `UV_CACHE_DIR=/tmp/mplan-plugins-agnosticos-y-telemetria/uv-cache`. Salida ≤60; suite/cov global solo en M16-2.

## Evidencia / Definición de Hecho

- `evidencia/M16-1b.md` ≤35 (Git, ACs -> tests, one, suite "diferida a M16-2", cov diferida, Goldens, Handoff, Riesgos). F-05/F-08/F-02-captura cerrados con tests en verde (o known restantes documentados). 0 cambios fuera de scope; cli/search/engine NO crecen. Commits en rama m16. Handoff al ~100 calls. Final ≤60 líneas.
