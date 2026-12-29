# Revisión M14b (ronda 1 de 2) — sincronización de tests, 0 cambios en `src/`

- **Revisor:** `reviewer-m14b-a` (solo lectura sobre código/tests/src; escribe únicamente este archivo).
- **Rama:** `feature/plugins-agnosticos-y-telemetria-m14b` (worktree `.worktrees/m14b`). **Base:** `5c3ba6f`.
- **Commits del milestone:** `ea0b683` (tests/fixtures/goldens) + `017791e` (docs/plan).
- **Diff revisado:** `git diff 5c3ba6f...HEAD` (y `--stat`, `--name-only`, `--check`). Verificación por inspección; no se re-ejecutaron suites (la puerta ya fue ejecutada por el implementador).

## Veredicto

**APROBADO** — sin hallazgos bloqueantes ni mayores. La sincronización es correcta, no enmascara los bugs preexistentes de `apple_mail`, no toca `src/` y no crece los legados. Se registran 1 hallazgo menor y 2 nits (detalle abajo).

**Tabla: Índice por checklist (A–I)**

| Check | Resultado | Evidencia |
|---|---|---|
| A. 0 cambios en `src/` | ✅ PASS | `git diff --name-only 5c3ba6f...HEAD -- src/` vacío; el diff toca solo `tests/`, `tests/fixtures/` y `docs/plan/`. |
| B. Imports/harness retirados sustituidos | ✅ PASS | `test_integration.py` L33-45 y `test_content_wiring.py` L30 usan `mailquery_plugins.*` + `BackendRegistry`; sin `backends.apple_mail`/`get_backend`/`outlook_com`/`run_backend` (retirado); `tests/fixtures/plugin_harness.py` nuevo. |
| C. Aserciones de contrato sincronizadas | ✅ PASS (1 nit) | Sobre plano, `<driver>:` obligatorio, `cursors.<driver>`, `source.location`, sin `excluded_stores`, `--version` sin `backend` y con `drivers:`; `version_line_regex` y su `assertRegex` coherentes; docstring `E_CLIENT_NOT_RUNNING` correcto. |
| D. NO-MASKING (crítico) | ✅ PASS | 23 fallos = 20 `parse_native_id` + 3 `recipients`, preexistentes; aserciones corrigen la expectativa correcta; goldens afectados por bugs no regenerados; smoke saltado por host (no `skipIf` nuevo); bug 1.1 reproducido por sonda worker. |
| E. Límites NO-CRECEN | ✅ PASS (1 minor) | Líneas dentro de límite en los 7 archivos; longitud ≤120 salvo una línea modificada que creció de 135→142 (ver Hallazgo 1); sin IDs nuevos (`UT-PL-12` libre). |
| F. Reglas de comentarios | ✅ PASS | Sin citas de plan/milestone en los archivos de test tocados; solo IDs de PRD/catálogo. |
| G. Redacción | ✅ PASS (1 nit) | Fixtures/goldens sintéticos (`fixture.example`, `fixture@icloud.com`/`gmail.com`); sin datos reales de correo. |
| H. Propuestas correctas | ✅ PASS | 3 bugs con ambas opciones + consecuencia contractual, enrutados a M16; `PKG-02.03` fuera de ámbito a M16. |
| I. Propuestas a documentos compartidos | ✅ PASS | Solo propuestas (sección 3 de `work/M14b-proposals.md`); 0 escrituras a `docs/changes`/`docs/tests`/`docs/prd`; acceptance-matrix `parcial` hasta M16. |

## Hallazgos

**Tabla: Hallazgos de la revisión**

| # | Severidad | Ubicación | Problema | Fix requerido |
|---|---|---|---|---|
| 1 | minor | `tests/test_integration.py:796` | La aserción `set(cursor_state.emitted_uids)` mide 142 caracteres (>120). En la base (`5c3ba6f`) la misma línea con `state.emitted_uids` ya medía 135 (violación preexistente), pero el renombrado `state`→`cursor_state` la **alargó** 7 caracteres; un legado >1.050 líneas no debe crecer ni añadir violaciones. | Envolver el literal de conjunto: `self.assertEqual(set(cursor_state.emitted_uids), {prefixed_uid(83143), prefixed_uid(83150), prefixed_uid(83160), prefixed_uid(83170)})` repartido en varias líneas (por ejemplo, una `set(...)` con los 4 `prefixed_uid(...)` en líneas separadas). No bloquea: la línea ya superaba 120 en la base y el conteo de líneas del archivo bajó (2927→2922). |
| 2 | nit | `tests/test_smoke.py:374-378` | El docstring de `test_smoke_install_02_version_shows_platform_backend` aún dice «shows the platform backend» y usa una variable local `backend` (L378), cuando `--version` ya no muestra `backend` (RC-24 / AC-188). Cosmético; la regex es correcta. | Renombrar docstring a algo como «shows the platform and the driver list» y la variable `backend`→`driver`. |
| 3 | nit | `docs/plan/.../work/M14b-handoff.md:42` | El bloque de reproducción usa la ruta absoluta real de usuario `/Users/dayler/...`. No es dato de correo, y es la convención preexistente en el plan (véase `work/M14a-handoff.md:54`, briefs M09–M12), pero la regla de redacción menciona «rutas de usuario reales». | Opcional: sustituir por una ruta relativa (`cd .worktrees/m14b`) o un placeholder (`<worktree>`). No bloqueante. |

## Detalle por checklist

### A. 0 cambios en `src/` — PASS

`git diff --name-only 5c3ba6f...HEAD -- src/` devuelve vacío. El `--name-only` completo muestra 20 archivos: 4 en `docs/plan/`, 9 goldens en `tests/fixtures/expected/`, `tests/fixtures/make_fixtures.py`, `tests/fixtures/plugin_harness.py` (nuevo) y 5 módulos de test. Confirmado 0 cambios en `src/mailquery/` y `src/mailquery_plugins/`.

### B. Imports/harness retirados sustituidos — PASS

- `test_integration.py`: imports vigentes L33-45 (`mailquery_plugins.apple_mail.AppleMailBackend`, `BackendRegistry`/`package_version`, `mailquery_plugins.outlook.OutlookBackend`, `tests.fakes.plugin.FakeEntryPoint/...`, `tests.fixtures.plugin_harness` no importado aquí pero los entry points viven en `plugin_harness.py`). Grep de `backends.apple_mail`/`get_backend`/`outlook_com`/`mailquery.backends` solo devuelve `mailquery.backends.registry` (válido). `run_backend` es ahora un método de clase (L1636), no el import retirado.
- `test_content_wiring.py` L30: `from mailquery.backends.registry import BackendRegistry` (antes `get_backend, outlook_com`). Sin restos.
- `tests/fixtures/plugin_harness.py` (95 líneas): `apple_mail_entry`, `apple_mail_spy_entry`, `outlook_entry`, `outlook_seed_uid`, `run_cli`; inyecta `BackendRegistry` vía `mock.patch.object(cli_mod, "BackendRegistry", ...)` y llama `cli.main(argv, home=home)` (sin `backend=`/`mail_root=`/`accounts_db=` en `main`, retirados per RF-112).

### C. Aserciones de contrato sincronizadas — PASS (1 nit)

Verificado contra la especificación (`docs/changes/arquitectura-plugins-agnostica.md` RF-112/114/115/116/117/118, AC-183/186/188) y el contrato de M13:

- **Sobre plano**: `test_harness_install.py:221-222` y `test_include_mailbox_policy.py` usan `payload["code"]`, `payload["errors"]`, `payload["hint"]` (no `payload["error"]["code"]`). `test_smoke.py:1296` (`payload["code"]`).
- **`<driver>:` obligatorio**: `DRIVER = "outlook" if win32 else "apple_mail"` (`test_smoke.py:32`); scopes `[scope."apple_mail:<label>"]` (`test_smoke.py:196/781/942`), `apple_mail:ICLOUD_LABEL` (`test_include_mailbox_policy.py`), `[scope."<driver>:<label>"]` en fixtures `make_fixtures.py`.
- **`cursors.<driver>.{previous,current}`**: `test_smoke.py:438-440` reemplaza `cursor` singular por `cursors` con claves `{previous, current}`; `test_integration.py` usa `cursor_state` (schema 3).
- **`source.location`**: `test_smoke.py:353` y `1027` leen `source["location"]`; `test_content_wiring.py:191/596` usan `location` con fallback del doble de plugin.
- **`excluded_stores` retirado**: `test_smoke.py:419` ya no exige la clave; `test_integration.py:1436` y `test_content_wiring.py:715` usan `assertNotIn("excluded_stores", ...)`.
- **`--version` sin `backend` y con `drivers:`**: `version_line_regex` (`test_smoke.py:49-59`) quita `backend {backend}` y conserva `drivers: ...`; `assertRegex(out, version_line_regex(backend))` en L379 es coherente (pasa el nombre del driver). Nit #2 por el docstring/variable `backend` obsoletos.
- **Docstring `E_CLIENT_NOT_RUNNING`**: `test_smoke.py:1222` pasa de `E_OUTLOOK_NOT_RUNNING` a `E_CLIENT_NOT_RUNNING`. Correcto según AC-186 (`Reason.CLIENT_NOT_RUNNING` → `E_CLIENT_NOT_RUNNING`, exit 6). El cambio de código real de esos errores es M15 (fuera de ámbito, correctamente excluido en el brief L29).

### D. NO-MASKING — PASS

- **Baseline** (`evidencia/M14b.md` «Línea base»): en `5c3ba6f` los 5 módulos estaban en rojo/saltados por R-01/D-05 (imports retirados y aserciones de contrato legado); `test_smoke.py` ya estaba `Ran 0 / skipped=4` por configuración del host. Confirmado que el diff **no añade** ningún `skipIf`/`skipUnless` sobre la ruta del bug: los únicos `skipTest` son los preexistentes de condición externa (L626, 1175, 1195, 1218, 1222).
- **23 fallos = 20 `parse_native_id` + 3 `recipients`**, preexistentes. Verificado en `m14b-final-integration.log` (`Ran 103 tests`, `failures=22` = 19 `parse_native_id` + 3 `recipients`) + `test_content_wiring.py` `UT-CW-06.02` (1 `parse_native_id`). Las aserciones que fallan siguen exigiendo la expectativa **correcta**:
  - `TC-01.07` (`test_integration.py:840-841`): `message["to"] == [{"name": "Fixture User", ...}]` y `cc` poblados → el bug devuelve `[]`, la aserción falla sin debilitarse.
  - `TC-01.10` (`test_integration.py:914`): `assert_golden("show_smime_encrypted.json", payload)` con golden correcto no regenerado.
  - `TC-05.01` (`test_integration.py:1788`): `shown_message(payload)["cc"] and ...["attachments"]` poblados.
  - `UT-CW-06.02` (`test_content_wiring.py:1013`): `run_ok(["attachment", ...])` exige exit 0 (extracción correcta); falla con `E_PLUGIN_FAILED: invalid result for parse_native_id`.
- **Goldens afectados por bugs no regenerados**: los cambiados son `doctor.json`, `outlook/doctor.json`, `mailboxes.json`, `outlook/mailboxes.json`, `new_first_run.json`, `new_seeded.json`, `new_multidriver.json`, `outlook/new_first_run.json`, `show_not_in_scope_error.json`. **Ausentes** del diff: `show_2714.json`, `show_smime_encrypted.json`, `show_2714_with_cache.json`, `attachment_*.json` — conservan expectativas correctas.
- **`execution="direct"` (M14a)**: `apple_mail_entry` fuerza `"execution": "direct"` (`plugin_harness.py:26,30,43`). El validador `parse_native_id` se ejecuta en el runtime antes del despacho por hilo, por lo que el bug 1.2 alcanza `attachment` incluso en modo directo; esos fallos son bloqueo legítimo por bug, enrutado a M16 (D-05 difiere verde global). Correcto dejarlos fallando sin skip.
- **Bug 1.1 (SQLite)**: ruta real no ejecutable en este host (`test_smoke.py` `Ran 0, skipped=4`); reproducido vía sonda worker — `m14b-probe-worker.log` muestra `search --since 1y` → exit 3 `E_PLUGIN_FAILED` «SQLite objects created in a thread can only be used in that same thread» y `mailboxes` → «driver 'apple_mail' failed». Registrado, no silenciado.

### E. Límites NO-CRECEN — PASS (1 minor)

Conteo `wc -l` (actual ≤ límite del brief): `test_integration.py` 2922 (≤2927), `test_content_wiring.py` 2150 (≤2173), `test_smoke.py` 1316 (≤1317), `test_include_mailbox_policy.py` 330 (≤337), `test_harness_install.py` 265 (≤265), `make_fixtures.py` 1523 (=1523), `plugin_harness.py` 95 (≤1050). Longitud ≤120 salvo el hallazgo #1 (una línea modificada que creció 135→142). Anidamiento: sin nuevas funciones anidadas en el diff (0 métodos de test añadidos/eliminados); `verify-milestone` reportó PASS (no re-ejecutado). Sin IDs de test nuevos: `git diff` no añade ningún `def test_`; `UT-PL-12` queda libre para M16.

### F. Reglas de comentarios — PASS

Grep de `\bM1[0-9][ab]?\b`/`\bD-0[0-9]\b`/`\bbatch-[0-9]\b`/`\bR-01\b`/etc. sobre `tests/` solo devuelve `test_session_telemetry.py:372` («session: "M01"», un valor de cadena no relacionado y fuera del diff). Ningún archivo tocado cita milestones/planes; los comentarios usan solo IDs de PRD (`RF-*`, `AC-*`) y catálogo (`UT-*`, `TC-*`, `PKG-*`).

### G. Redacción — PASS (1 nit)

Fixtures/goldens con datos sintéticos (`fixture.example`, `fixture@icloud.com`, `fixture@gmail.com`, UUID `AAAAAAAA-...`/`BBBBBBBB-...`). Escaneo de direcciones reales en el diff: 0 coincidencias fuera de `fixture.*`. Sin asuntos/cuerpos reales en evidencia/propuestas/handoff. Nit #3: ruta absoluta de usuario en `work/M14b-handoff.md:42` (convención preexistente del plan, no dato de correo).

### H. Propuestas correctas — PASS

Verificado el análisis causa-raíz contra `src/` (sin cambios en M14b, = base):

- **1.1 SQLite**: Opción A (diferir apertura de conexión al worker, mantiene `worker_thread` y `UT-PL-09.01` verde) vs Opción B (`execution="direct"` en `apple_mail/backend.py:59`, rompe `UT-PL-09.01`). Confirmado `test_apple_mail_plugin.py:121-136` afirma `execution: "worker_thread"` y el backend lo declara (`backend.py:55-61`). D-09 correcto.
- **1.2 validador**: `runtime.py:591` (`"parse_native_id": _valid_str`, solo str) vs `base.py:277` (`-> int | str`) vs `apple_mail/backend.py:317` (retorna `int`). Ambas opciones + consecuencia registradas. Correcto.
- **1.3 recipients** (hallazgo nuevo): `_fetch_recipients` (`backend.py:590-597`) construye claves `int(uid)` y tipa `dict[int, ...]`; `_show_target` (`search.py:1062-1072`) devuelve `native_id` como `str`; `_show_command` llama `recipients([uid])` y `_recipient_lists(recipients, uid)` con `str` (`search.py:1128-1129`); en `search` las filas usan `row["uid"]` entero (`search.py:2072`) y por eso coincide. Opción A (plugin devuelve claves en la forma del uid pedido) vs Opción B (core tipa con `parse_native_id` en `show`, depende de 1.2). Correcto.
- **`PKG-02.03`** (`tests/test_packaging.py`): fuera de ámbito, enrutado a M16 (línea sintética `(backend ...)` incompatible con la regex nueva). Correcto.

### I. Propuestas a documentos compartidos — PASS

`work/M14b-proposals.md` §3 propone cambios a `docs/changes/...`, `docs/tests/acceptance-matrix.md` y catálogo, sin escribir fuera de `docs/plan/`. El diff confirma 0 cambios en `docs/changes/`, `docs/tests/`, `docs/prd/`. Acceptance-matrix `parcial` hasta M16 (correcto). No se proponen IDs nuevos (`UT-PL-12` libre).

## No verificado por inspección

- El valor exacto de `verify-milestone` (line-length/nesting por AST) no se re-ejecutó; se confía en su `status: PASS` registrado en evidencia y se corroboró la longitud de línea por inspección directa (hallazgo #1).
- La salida real de `_version_line()` para ambos drivers (la regex se validó contra ella según evidencia) no se re-generó aquí; la estructura de `version_line_regex` es consistente con AC-188/RF-117 por inspección.
