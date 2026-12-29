# M16 — Inventario consolidado de fixes de núcleo (entrada para los briefs M16-1/1a/1b/1c y M16-2)

- **Origen:** `work/M14b-proposals.md` (§1, §2, §3), `work/M15a-proposals.md` (§3, §6, §7), `work/M15c-proposals.md`, `work/M15d-proposals.md` (§1), `work/M15e-proposals.md` (§2) y D-12/D-13/D-14.
- **Base del inventario:** `49a4320` (punta de `feature/plugins-agnosticos-y-telemetria-batch-4`). Las líneas son orientativas en esa base; cada subagente relocaliza por función.
- **Alcance:** inventario y recomendación de split; no implementa ni toca `src/`, `tests/`, briefs ni documentos compartidos.
- **Regla:** ningún known-failure se enmascara (sin `skipIf` nuevos ni aserciones debilitadas). Cada fix se cierra con los tests que ya fallan o con casos nuevos registrados en `docs/tests/`.

## 1. Resumen

**Tabla: Inventario de fixes enrutados a M16**

| Fix | Área | Qué corrige | Cambio de `src/` |
|---|---|---|---|
| F-01 | Núcleo / contexto de plugins | Watchdog de timeout no aborta el proceso | Sí (`search_plugins._context`; `api.py`/`com_proxy` según contrato) |
| F-02 | Núcleo / runtime | `MessageNotFound` se convierte en `E_PLUGIN_FAILED` | Sí (`runtime._execute`, docstring de `base.py`, captura en `cli._run_attachment`) |
| F-03 | Núcleo / runtime | Validador `parse_native_id` solo acepta `str` | Sí (`runtime` validador `int \| str`) |
| F-04 | Núcleo / runtime + Outlook | `com_call_failed` → `E_PLUGIN_FAILED` vs `E_INTERNAL` | Decisión (recomendado: sin cambio; reconciliar tests/catálogo) |
| F-05 | Núcleo / `show` y `attachment` | No se valida el componente nativo con `parse_native_id` | Sí (`cli`, `search`, helper nuevo si hace falta) |
| F-06 | Plugin `apple_mail` | `recipients()` devuelve claves `int` frente a uids `str` | Sí (`apple_mail/backend.py`; opción B en el núcleo) |
| F-07 | Plugin `apple_mail` | Afinidad de hilo SQLite con `execution="worker_thread"` | Sí (`apple_mail/backend.py` y store/conexiones) |
| F-08 | Núcleo / adjuntos | `_reason_error` pierde `hint`/`detail` en `timeout` | Sí (`attachments/engine.py`) |
| F-09 | Plugin `outlook` | Fallback `HTMLBody` → `Body` no cae al texto plano | Sí (`outlook/body.py`) |
| F-10 | Núcleo / caché de ids | OL-32.06: `E_CLIENT_BUSY` vs `E_LOCKED` (razón de caché) | Decisión (recomendado: sin cambio; reconciliar test/catálogo) |

Total: 10 entradas; 8 con cambio de `src/` y 2 (F-04, F-10) son decisiones de contrato con reconciliación de tests/catálogo. Aparte van las reconciliaciones sin `src/` (goldens, `PKG-02.03`, expectativas obsoletas de `test_outlook.py`).

## 2. Inventario detallado

### F-01 — Watchdog de timeout no termina el proceso

- **Archivo/función:** `src/mailquery_plugins/outlook/com_proxy.py::default_on_expire` (~L598–612) y `Watchdog._run` (~L575–589); `src/mailquery/plugins/api.py::_default_abort_on_timeout` (~L189–203) y `PluginContext.abort_on_timeout` (~L228); `src/mailquery/search_plugins.py::_context` (~L166–178).
- **Actual:** `default_on_expire` llama `context.abort_on_timeout(seconds, timeout_detail(seconds))`. `_context` no inyecta `abort_on_timeout`, así que aplica `_default_abort_on_timeout`, que lanza `MailqueryError("E_CLIENT_TIMEOUT", ...)` en el hilo daemon del watchdog; `Watchdog._run` absorbe la excepción (log `watchdog_error`) y el proceso sigue esperando la llamada COM colgada. En los tests de subproceso (`OL-04.*`) el proceso espera la liberación del fake (~60 s) y falla `elapsed < 45`.
- **Requerido (contrato agnóstico):** el núcleo debe inyectar en `_context` un `abort_on_timeout` que, fuera de `doctor`, reporte `E_CLIENT_TIMEOUT` (exit 3) desde el hilo del watchdog: sobre plano JSON completo en `stdout` (indentado por defecto, compacto si `--compact`), `mailquery: core [E_CLIENT_TIMEOUT]: ...` y `mailquery: hint: ...` en `stderr`, `event=error command=<cmd> code=E_CLIENT_TIMEOUT` en el log con texto saneado, flush de stdio/log y `os._exit(3)`; sin resultados parciales y sin escribir `state.json` (`new`). En modo `doctor` sigue mandando el `doctor_handler` del plugin (exit 0). `_default_abort_on_timeout` conserva su semántica de lanzar para contextos sin servicios. Sin nombres de cliente en el núcleo: vale para cualquier plugin que use `context.abort_on_timeout` (AC-181).
- **Tests afectados:** `tests/test_outlook.py`: `OutlookTimeoutTests` (`test_ol_04_01`–`test_ol_04_06`), `OutlookDoctorFailuresTests` (`test_ut_dr_10_01`, `test_ut_dr_10_02`), `OutlookAttachmentErrorTests.test_ut_ol_att_03_03_hung_com_call_is_client_timeout`, `OutlookAbsentMessageTests.test_ol_35_12_com_timeout_keeps_the_row`. Ajuste mecánico pendiente: `test_ol_04_01` y `test_ol_04_02` aún exigen `stderr` `mailquery: E_CLIENT_TIMEOUT: ` (formato antiguo); el contrato plano emite `mailquery: core [E_CLIENT_TIMEOUT]: `.
- **Propuesta fuente:** M15a-proposals §6.1, §7; D-13.

### F-02 — `MessageNotFound` de plugin se convierte en `E_PLUGIN_FAILED`

- **Archivo/función:** `src/mailquery/plugins/runtime.py::_execute` (~L602–642, modos `direct` y `worker_thread`); `src/mailquery/backends/base.py::MessageNotFound` (~L25–35); `src/mailquery/cli.py::_run_attachment` (llamada `wrapped.find_message(native_uid)` ~L1619); `src/mailquery/search.py::_show_command` ya captura (`except MessageNotFound`, ~L1108).
- **Actual:** `MessageNotFound` (LookupError) cae en `except Exception` de `_execute` y se convierte en `_plugin_failed` (`E_PLUGIN_FAILED`, exit 3), perdiendo `hint` y el `E_USAGE` de no encontrado. `show` de un uid prefijado válido sin fila responde exit 3; `attachment` falla igual.
- **Requerido:** re-lanzar `MessageNotFound` antes de `map_plugin_error`/`except Exception` en `_execute` (ambos modos), sin validar el resultado. Actualizar el docstring de `MessageNotFound` (hoy dice que un plugin que la lanza se reporta como `E_PLUGIN_FAILED`) para describir que el núcleo la propaga como no encontrado. En `show`, `run_show`/`_show_command` la traduce a `E_USAGE` con `_message_not_found(show_uid, exc.hint)`; en `attachment`, `cli._run_attachment` debe capturar `MessageNotFound` alrededor de `find_message` y responder `_attachment_not_found(show_uid, exc.hint)` (exit 2, hint del plugin, fila de caché intacta). Cualquier otro fallo no mapeado sigue siendo `E_PLUGIN_FAILED` (AC-16).
- **Tests afectados:** `tests/test_outlook.py`: `OL-23` (grupo de `show`/no encontrado), `OL-31.06`, `OL-34.04`, `OL-35` (`test_ol_35_01`, `.04`–`.07`, `.13`, `.15`), `OL-36.03`, `OL-40.01`. La taxonomía de M15a es gruesa: fijar la lista exacta con la primera pasada de `suite`.
- **Propuesta fuente:** M15a-proposals §6.2, §7; D-13.

### F-03 — Validador `parse_native_id` acepta solo `str`

- **Archivo/función:** `src/mailquery/plugins/runtime.py::_RESULT_VALIDATORS["parse_native_id"]` (~L591) → `_valid_str` (~L511–513). Contrato en `src/mailquery/backends/base.py::MailBackend.parse_native_id` (~L277: `int | str`).
- **Actual:** el validador exige `str`; `AppleMailBackend.parse_native_id` devuelve `int`, por lo que todo `attachment` de Apple falla con exit 3 `E_PLUGIN_FAILED: driver 'apple_mail' returned an invalid result for parse_native_id`.
- **Requerido:** el validador debe aceptar `int | str` (rechazando `bool`, `None`, listas, etc. ⇒ `E_PLUGIN_FAILED`) según el contrato base. Mantener la opción A preferida (bug-fix sin cambiar el tipo del id nativo del plugin); no obligar a `apple_mail` a devolver `str`.
- **Tests afectados:** `tests/test_uid.py` `UT-UID-03.01`; `tests/test_integration.py` `UT-AM-03.01`–`.04`, `.06`–`.09`, `UT-AM-04.01`–`.03`, `TC-08.01`–`.06`, `TC-05.02`, `TC-04.02`; `tests/test_content_wiring.py` `UT-CW-06.02`; `tests/test_cli.py` `UT-CLI-22.04` (`attachment apple_mail:2714`); `tests/test_outlook.py` `OL-31.05` (rama attachment). Nuevo caso de validador recomendado en `tests/test_plugins_v1.py` (`UT-ERR-06`).
- **Propuesta fuente:** M14b-proposals §1.2; M15a-proposals §3.1; M15e-proposals §2.

### F-04 — `com_call_failed` sin mapa (`E_PLUGIN_FAILED` vs `E_INTERNAL`)

- **Archivo/función:** `src/mailquery/plugins/runtime.py::_BASE_REASON_CODES` (~L36–50) y `map_plugin_error` (~L260–294); `src/mailquery_plugins/outlook/com_proxy.py::UNEXPECTED_COM_REASON` (~L86), `ComCallError` (~L340–357) y `readonly_violation` (~L414–425).
- **Actual:** `ComCallError` (HRESULT desconocido) y `readonly_violation` lanzan `PluginError("com_call_failed", ...)` con un `reason` fuera del enum cerrado `Reason`; el runtime mapea motivo desconocido a `E_PLUGIN_FAILED` (exit 3) con `detail`/`hint` y `plugin_code` `E_OUTLOOK_COM_UNAVAILABLE`. Los tests de Outlook `OL-03.04`, `OL-35.11`, `OL-40.05` y `test_com_internal_error_is_logged_with_traceback` esperan `E_INTERNAL` (exit 1) y traceback en el log (comportamiento legado de Outlook).
- **Requerido (contrato agnóstico) — decisión necesaria:** PRD RF-50/AC-16 y `UT-ERR-01.03`/`UT-ERR-05.05` exigen que un `reason` desconocido o fallo no mapeado de plugin sea `E_PLUGIN_FAILED`, **nunca** `E_INTERNAL`; el plugin no elige `code`/`exit`. Por tanto no debe abrirse una vía de plugin hacia `E_INTERNAL` sin cambio de protocolo (enum `Reason` cerrado de 19 miembros en `UT-ERR-05.01`, cambiaría tests y catálogo). **Recomendación (opción A):** no cambiar `runtime`; reconciliar `OL-03.04`, `OL-35.11`, `OL-40.05` y `test_com_internal_error_is_logged_with_traceback` (y filas de `docs/tests/outlook-runtime.md`) a `E_PLUGIN_FAILED` (exit 3), `plugin_code` `E_OUTLOOK_COM_UNAVAILABLE`, hint no vacío, HRESULT en el mensaje y log `event=error code=E_PLUGIN_FAILED` con el `log_message` saneado del plugin (sin traceback; solo `E_INTERNAL` lo lleva). **Alternativa (opción B):** añadir un motivo conocido mapeado a `E_INTERNAL` (o un caso especial `com_call_failed`), lo que exige aprobación del dueño, cambiar AC-16/RF-50 y actualizar `UT-ERR-01.03`/`UT-ERR-01.04`/`UT-ERR-05.01`/`UT-ERR-05.05`, `test_plugins.py`, `test_plugins_v1.py` y el catálogo de plugin-runtime. No tratarlo como bug mecánico de F-02.
- **Tests afectados:** `tests/test_outlook.py` `OL-03.04`, `OL-35.11`, `OL-40.05`, `test_com_internal_error_is_logged_with_traceback`; contrato en `tests/test_plugins.py` (`UT-ERR-01.*`, `UT-ERR-05.*`) y `tests/test_plugins_v1.py` (`UT-ERR-05.01`, `.05`, `.06`).
- **Propuesta fuente:** M15a-proposals §6.4, §7; D-13.

### F-05 — `show`/`attachment` no validan el componente nativo con `parse_native_id`

- **Archivo/función:** `src/mailquery/cli.py::_show_selection`/`_parse_command_uid` (~L873–933) y `_run_attachment`; `src/mailquery/search.py::run_show`/`_show_command` (~L1025–1135); `src/mailquery/attachments/engine.py::AttachmentsEngine._native_uid` (~L634). Helper nuevo en `src/mailquery/` si hace falta (ver límites).
- **Actual:** el CLI solo valida sintaxis del uid prefijado y driver instalado; `run_show` nunca llama a `parse_native_id`. Un `outlook:<EntryID>` o formas inválidas de id corto llegan a `find_message`/caché y producen un código/mensaje erróneo (`E_PLUGIN_FAILED`, “was not found” o error de scope) y pueden crear home/caché. Los uids sin prefijo se rechazan con `invalid uid '<...>': expected '<driver>:<native_id>'` (contrato vigente), pero `OL-32.01`, `OL-32.02`, `OL-32.04` y `OL-32.05` aún esperan el mensaje del driver para uids sin prefijo.
- **Requerido (contrato agnóstico):**
  1. Validar la parte nativa con `parse_native_id` del driver instalado **antes de crear el home, leer config o abrir store**: en `cli._show_selection` (show) y `cli._parse_command_uid` (attachment), usando el `parse_native_id` puro/estático (`@staticmethod`) del plugin cargado por el registro. Si el driver lanza `invalid_uid`: `E_USAGE` (exit 2) con mensaje `invalid uid part '<native>': <detail>` (p. ej. `expected a short id`), `hint` del plugin y sin crear home/caché; `not_found` ⇒ `E_USAGE`; cualquier otro fallo ⇒ `E_PLUGIN_FAILED`.
  2. `run_show`/`_show_command` deben usar la parte nativa ya validada y tipada por `parse_native_id` para `find_message`, `recipients` y `_recipient_lists` (también para llamadas directas a la API), mostrando siempre el uid prefijado original en errores/mensajes.
  3. Reconciliar expectativas: los subcasos sin prefijo de `OL-32.01`/`OL-32.02`/`OL-32.04`/`OL-32.05` deben esperar el error de prefijo obligatorio (`expected '<driver>:<native_id>'`) o usar uids prefijados; `OL-32.03` (docstring/catálogo “uid legado sin prefijo”) se alinea con el prefijo obligatorio. `OL-32.06` es F-10 y no se mezcla aquí. (La fila de catálogo de `UT-ATC-02.08` ya fue propuesta a `N` en M15e §3.)
- **Tests afectados:** `tests/test_outlook.py`: `OL-32.01`, `OL-32.02`, `OL-32.04`, `OL-32.05` (parte prefijada), `OL-36.02`, `OL-36.03`, `OL-23.01`/`.02`/`.06`, `OL-35.01` (rama attachment), `OL-31.06` (parte de no-encontrado); `tests/test_cli.py` y `tests/test_uid.py` para la validación temprana; `tests/test_attachments.py`/`test_remote_attachments.py` si cambia el orden de validación.
- **Propuesta fuente:** M15a-proposals §6.3, §7; M15c-proposals; M15e-proposals §2; D-13. Nota: M15a lo denominó “en `run_show`”, pero el “sin crear home” de `OL-32.01` exige la validación pre-home en el CLI.

### F-06 — `apple_mail`: claves `int` en `recipients()` frente a uid `str` en `show`

- **Archivo/función:** `src/mailquery_plugins/apple_mail/backend.py::AppleMailBackend.recipients` (~L223–225) y `_fetch_recipients` (~L590–620); alternativa en `src/mailquery/search.py::_show_command`/`_recipient_lists` (~L1128–1129).
- **Actual:** `_fetch_recipients` indexa por `int(uid)`; `run_show` pasa el uid nativo como `str` y `_recipient_lists` hace `recipients.get(uid)` con `str` ⇒ `to`/`cc` salen vacíos. En `search` las filas llevan el uid nativo `int` y coincide. Explica `TC-01.07`, `TC-01.10` (golden `show_smime_encrypted.json`), `TC-05.01` y `UT-SR-11.01`.
- **Requerido (contrato agnóstico):** `recipients(uids)` debe devolver claves en la misma representación del uid solicitado (eco del uid pedido, consultando internamente con `int`) **o** el núcleo debe entregar siempre el uid nativo tipado por `parse_native_id` y buscar con esa misma clave. Opción A (preferida en M14b, local al plugin): eco de claves en `AppleMailBackend.recipients`; añade ~4 líneas al backend (795 → ≤800) y no cambia el contrato. Opción B: tipado en el núcleo en `_show_command` (depende de F-03/F-05). Si se elige A, la búsqueda en el núcleo queda intacta; si se elige B, `recipients` no necesita cambio.
- **Tests afectados:** `tests/test_integration.py` `TC-01.07`, `TC-01.10`, `TC-05.01`; `tests/test_search.py::ShowTest::test_ut_sr_11_01_declared_account_folder_in_scope_returns_the_fields_in_order`; regresión recomendada en `tests/test_apple_mail_plugin.py` (`UT-PL-12`) con peticiones `int` y `str`.
- **Propuesta fuente:** M14b-proposals §1.3; M15c-proposals (known-failure); M15e-proposals §2.

### F-07 — `apple_mail`: afinidad de hilo SQLite con `execution="worker_thread"`

- **Archivo/función:** `src/mailquery_plugins/apple_mail/backend.py::store`/`connection`/`labels` (~L94–115), `src/mailquery_plugins/apple_mail/store.py::open_store`/`EnvelopeStore` (~L597–626), `src/mailquery_plugins/apple_mail/accounts.py`. Declaración en `backend.py` ~L59 (`"execution": "worker_thread"`).
- **Actual:** con el backend real y `execution="worker_thread"`, el runtime ejecuta cada operación en un hilo daemon nuevo (`runtime._run_with_deadline`); una conexión SQLite abierta en la primera operación se reutiliza en otro hilo y falla `SQLite objects created in a thread can only be used in that same thread` ⇒ `E_PLUGIN_FAILED` en `search`/`mailboxes`. En este host la ruta real no se ejecuta: `tests/test_smoke.py` salta 4 clases (skip de host).
- **Requerido:** mantener `capabilities["execution"]="worker_thread"` (lo afirma `UT-PL-09.01`) y hacer que las conexiones del store/cuentas/etiquetas sean seguras entre llamadas de hilo distintas: abrir/cerrar conexión por operación en el hilo actual, conexión por hilo, o `check_same_thread=False` con serialización; ninguna conexión puede usarse en un hilo distinto del que la creó. Sin cambios de capacidad ni de contrato de solo lectura. Opción B (declarar `execution="direct"`): no recomendada; cambia la capacidad declarada, exige aprobación del dueño (D-09) y actualizar `UT-PL-09.01`, `test_apple_mail_plugin.py` y el catálogo.
- **Tests afectados:** no hay fallo de gate en este host; regresión obligatoria nueva `UT-PL-12` (store real bajo `worker_thread`: `search`/`mailboxes` sobre fixture) en `tests/test_apple_mail_plugin.py`; mantener `UT-PL-09.01`. Si se puede exponer una cuenta real, `UT-SMOKE` correspondiente (hoy 4 skips de host).
- **Propuesta fuente:** M14b-proposals §1.1; M15e-proposals §2 (nota de afinidad de parámetros SQLite).

### F-08 — `attachments/engine.py::_reason_error` pierde `hint`/`detail` en `timeout`

- **Archivo/función:** `src/mailquery/attachments/engine.py::_driver_error` (~L659–681), `_reason_error` (~L850–876), `_REASON_RULES["timeout"]` (~L158–162).
- **Actual:** `_reason_error` construye el mensaje/hint genéricos de `_REASON_RULES["timeout"]` (`_TIMEOUT_HINT`) y descarta `hint`/`detail` del `PluginError(Reason.TIMEOUT)` del plugin Outlook. `UT-RMT-05.05` espera `"Outlook did not respond within 0.05 s"` en el mensaje y el hint del plugin con `"security prompt"` (distinto de `_TIMEOUT_HINT`).
- **Requerido (contrato agnóstico):** en `_driver_error`/`_reason_error`, cuando `reason == "timeout"` y la excepción exponga `hint`/`detail` no vacíos (duck typing, **sin** importar `mailquery.plugins`, que el test de frontera prohíbe), construir `MailqueryError("E_CLIENT_TIMEOUT", ...)` (exit 3) conservando el `hint` del plugin y el `detail` en el mensaje (p. ej. el `detail`, o plantilla + `": " + detail`); fallback a `_REASON_RULES["timeout"]`/`_TIMEOUT_HINT` si el plugin no aporta nada. Mantener `log_message` saneado y sin PII.
- **Tests afectados:** `tests/test_remote_attachments.py::...test_ut_rmt_05_05_the_outlook_com_timeout_keeps_its_message_and_hint` (único fallo de M15d; tras el fix: 24/24 OK). No se debilita ninguna aserción.
- **Propuesta fuente:** M15d-proposals §1; D-12.

### F-09 — `outlook/body.py`: fallback `HTMLBody` → `Body` no cae al texto plano

- **Archivo/función:** `src/mailquery_plugins/outlook/body.py::_body_parts` (~L60–81).
- **Actual:** el docstring promete caer al `Body` plano si falla la lectura de `BodyFormat` **o** de `HTMLBody`; el `except (AttributeError, ComCallError)` de `HTMLBody` deja `html=""` y devuelve `("", "")`, así que `UT-BOD-02.06` obtiene `body_text` vacío en vez de `"Texto plano de reserva."`.
- **Requerido:** cuando la lectura de `HTMLBody` falle, devolver `text(item.Body).strip(), None` (con guarda si también falla `Body`), o bien reconciliar docstring y contrato con la expectativa; se prefiere el fallback descrito, sin cambios en el núcleo.
- **Tests afectados:** `tests/test_body_sources.py::...test_ut_bod_02_06_html_read_errors_fall_back_to_the_plain_body` (el archivo está en 1047/1050: 3 líneas de margen; modificar sin crecer o extraer el caso a un módulo nuevo). No romper los demás casos `UT-BOD-02.*`/`UT-BOD-03`.
- **Propuesta fuente:** M15a-proposals §3.2.

### F-10 — OL-32.06: razón de caché (`E_CLIENT_BUSY` vs `E_LOCKED`) — distinto de F-05/F-02

- **Archivo/función:** test `tests/test_outlook.py::OutlookUidValidationTests.test_ol_32_06_cache_failures_propagate` (~L6377); mapeo del plugin en `src/mailquery/native_ids.py::PluginNativeIds` (~L579–637) y `_plugin_error_from` (~L560–577).
- **Actual:** al bloquear `cache.db` en `search` el error que llega es `E_CLIENT_BUSY` (exit 5): `PluginNativeIds` traduce `E_LOCKED` → `PluginError(Reason.BUSY)`; sin permiso → `E_PERMISSION`; caché inválida → `E_PLUGIN_FAILED`. `test_ol_32_06` espera `E_LOCKED` (exit 5), `E_PERMISSION` y `E_IO` (exit 3), con los hints de la caché. Causa raíz distinta de `parse_native_id`: es el mapeo de razón de la caché para plugins.
- **Requerido (contrato agnóstico) — decisión necesaria:** el contrato vigente (AC-181/RF-50; `docs/tests/native-ids.md` `UT-NID-04.01`; `docs/tests/plugins.md` `.06`; `UT-PL-05.06` en `tests/test_plugins.py`; `tests/test_native_ids.py` `UT-NID-04`) define para el acceso de un plugin a la caché: bloqueada ⇒ `E_CLIENT_BUSY` (exit 5), sin permiso ⇒ `E_PERMISSION` (3), inválida/conflicto ⇒ `E_PLUGIN_FAILED` (3), con `_LOCKED_HINT`/`_PERMISSION_HINT`. **Recomendación (opción A):** no tocar `native_ids.py`; reconciliar `test_ol_32_06` y la fila `OL-32.06` de `docs/tests/outlook-runtime.md` a ese mapeo (los hints de locked/denied no cambian; la caché inválida pasa a `E_PLUGIN_FAILED`). **Alternativa (opción B):** preservar `E_LOCKED`/`E_IO` para toda caché usada desde un plugin, lo que exige cambio de protocolo (motivo `locked` o paso de `MailqueryError` en `_execute`) y actualizar `UT-NID-04`, `UT-PL-05.06`, `plugins.md` y catálogo; decisión del dueño. No se resuelve con F-05.
- **Tests afectados:** `tests/test_outlook.py::...test_ol_32_06_cache_failures_propagate`; contrato en `UT-NID-04.01`, `UT-PL-05.06`, `tests/test_native_ids.py`.
- **Propuesta fuente:** M15a-review-a observación 3; M15a-proposals §7; M15e-proposals §2.

## 3. Reconciliaciones sin cambio de `src/`

- **G-01 — Goldens TC-09.03/TC-09.04.** `tests/fixtures/expected/outlook/attachment_unavailable.json` y `attachment_blocked.json` conservan el sobre antiguo `{"ok", "command", "error": {code, message, hint}}`; el payload real ya es plano: `{"ok", "command", "code", "errors": ["<fuente> [<code>]: <mensaje>"], "hint"}`. Actualizar ambos goldens (preferible con `MAILQUERY_UPDATE_GOLDENS=1 python3 scripts/run-test.py one tests/test_outlook.py` acotado a las clases TC-09) y verificar `test_tc_09_03_attachment_unavailable_not_downloaded` y `test_tc_09_04_attachment_blocked_executable_content`. Fuente: M15a-proposals §6.5, §7.
- **G-02 — `PKG-02.03`.** `tests/test_packaging.py::test_pkg_02_03_smoke_install_version_regex_is_derived_from_the_package` construye la línea sintética con `(backend {backend}; ...)`; el formato nuevo es `mailquery {v} (Python ...; ...; drivers: ...)`. Actualizar la línea y añadir un caso de dos drivers; usar `version_line_regex` de `tests/test_smoke.py`. Fuente: M14b-proposals §2.
- **G-03 — Expectativas de test obsoletas de `test_outlook.py`.** (a) `OL-04.01`/`OL-04.02` stderr plano (ver F-01). (b) uids sin prefijo en `OL-32.01/.02/.04/.05` y descripción de `OL-32.03` (ver F-05). (c) `OL-32.06` según F-10. (d) `OL-03.04`/`OL-35.11`/`OL-40.05`/`test_com_internal_error_is_logged_with_traceback` según F-04. (e) `OL-35.13`: espera `E_USAGE` con el nombre del store excluido en el mensaje, mientras el catálogo `outlook-runtime.md` dice `E_ACCOUNT_NOT_IN_SCOPE` y el código actual devuelve un “was not found” genérico; triage en M16-2 (test o plugin, no enmascarar). `OL-35.15` se cubre con F-02.
- **G-04 — Propuestas de catálogo/documentos ya registradas** (las consume el orquestador/scribe; no son `src/`): M15a §6/§7, M15c (§ `docs/tests/plugin-runtime.md`, marcas de búsqueda), M15d §2 (`log-output.md` UT-OUT-06.02/.05), M15e §1, §3–§6 (`log-output.md`, `attachments-command.md`, `cli-config.md`, `plugins.md`, `retired.md`), M14b §3. `docs/tests/` no se edita por subagentes.

## 4. Baseline de known-failures y skips (por gate, base `49a4320`)

**Tabla: Baseline de known-failures y skips por gate**

| Gate / módulo | Resultado base | Known-failures | Skips |
|---|---|---|---|
| M14b: `test_integration.py` + `test_content_wiring.py` + `test_include_mailbox_policy.py` + `test_harness_install.py` + `test_smoke.py` | `Ran 181`, `FAILED (failures=23, skipped=4)` | 20× F-03 (`UT-AM-03.01–.04/.06–.09`, `UT-AM-04.01–.03`, `TC-08.01–.06`, `TC-05.02`, `TC-04.02`, `UT-CW-06.02`); 3× F-06 (`TC-01.07`, `TC-01.10`, `TC-05.01`) | 4 de host en `test_smoke.py` |
| M15a: `test_outlook.py`, `test_plugins.py`, `test_backends.py`, `test_body_sources.py`, `test_uid.py` | `Ran 456`, `FAILED (failures=82, skipped=1)` | F-01 (~10), F-02 (OL-23, OL-35.01/.04–.07/.13/.15, OL-34.04, OL-31.06, OL-40.01), F-05 (OL-32.01/.02/.04–.06, OL-36.02/.03), F-04 (OL-03.04, OL-35.11, OL-40.05, `test_com_internal_error_*`), G-01 (TC-09.03/.04), apple preexistentes F-03 (`UT-UID-03.01` + 18 UT-AM + `OL-31.05`) y F-09 (`UT-BOD-02.06`) | 1 de host (`OL-05.02`, `skipUnless(win32)`) |
| M15b: `test_config.py`, `test_config_cli.py`, `test_mailboxes_cli.py`, `test_init_wizard.py`, `test_fields.py`, `test_mailboxes.py` | `Ran 226`, OK | ninguno | 0 |
| M15c: 8 módulos (incl. `test_search.py`, `test_group_count.py`, `test_multidriver.py`) | `Ran 371`, 370 OK + 1 fallo | `test_search.py::ShowTest::test_ut_sr_11_01...` (F-06) | 0 |
| M15d: `test_attachments.py` (81), `test_remote_attachments.py` (24), `test_warnings_search.py` (14), `test_warnings_integration.py` (12) | `Ran 131`, 130 OK + 1 fallo | `test_remote_attachments.py::...test_ut_rmt_05_05...` (F-08) | 0 |
| M15e: `test_cli.py`, `test_logging.py`, `test_state.py` | `Ran 284`, 283 OK + 1 fallo | `test_cli.py::...test_ut_cli_22_04_other_commands_do_not_require_since` (F-03) | 0 |

- **Total por gates:** 108 fallos conocidos y 5 skips de host (no incluye la suite completa, que no se ejecutó en batch-4; `M01` registra la línea base de plan `Ran 2333, OK (skipped=9)`, no de esta punta). Capturar la lista completa e íntegra con la primera pasada de `suite` al iniciar M16 (la salida de `one` trunca; observación 2 de M15a-review-a).
- `tests/test_smoke.py` no valida la ruta real en este host (F-07): la regresión no puede depender de esos 4 skips.

## 5. Próximos IDs libres y tests nuevos

- **Preflight oleada 11 (vigente):** `RF-113`, `AC-190`, `UT-08` (grupo genérico `UT-NN`), `PKG-05`. No crear RF/AC nuevos salvo necesidad aprobada; `AC-190` ya es el AC de M16-2 (no se usa en fixes).
- **Siguientes libres por grupo existente** (para casos nuevos dentro de un grupo del catálogo): `UT-PL-12`, `UT-ERR-06`, `UT-BE-07` (tras reservar `UT-BE-06` al AST de M16-2), `UT-AM-05`, `UT-BOD-07`, `UT-CW-16`, `UT-SR-33`, `UT-CLI-29`, `UT-RMT-07`, `UT-NID-05`, `UT-UID-05`.
- **Mínimo recomendado de tests nuevos:**
  - `UT-PL-12` en `tests/test_apple_mail_plugin.py` (590 líneas): F-07 (store real en `worker_thread`), F-06 (eco de claves `int`/`str`) y F-03 (el `int` de `parse_native_id` cruza el validador). M14b ya reservaba `UT-PL-12` para la unidad de fix de `apple_mail`.
  - `UT-ERR-06` en `tests/test_plugins_v1.py` (914 líneas): validador `parse_native_id` (`int`/`str` válidos; `bool`/`None`/otros ⇒ `E_PLUGIN_FAILED`) y, opcionalmente, propagación de `MessageNotFound` en un plugin genérico.
  - No se requieren IDs nuevos para F-01, F-02 (Outlook ya lo prueba), F-05, F-08, F-09, G-01, G-02; si se añade un caso AST extra usar `UT-BE-07`. Nuevos IDs se proponen en `work/M16-proposals.md` y los registra el orquestador/scribe en `docs/tests/`.

## 6. Sub-split recomendado de M16-1

M16-1 toca ≥4 archivos `src/` (F-01..F-09): dividir por área en tres partes secuenciales, cada una con brief propio y write scope acotado. Orden: **1a → 1b → 1c** (mismo worktree/rama por D-14; sin ediciones paralelas).

**Tabla: Sub-split propuesto de M16-1**

| Parte | Fixes | Archivos `src/` (write scope) | Tests/puertas (una llamada `one` por parte) | Límites duros |
|---|---|---|---|---|
| **M16-1a** — Runtime de plugins y watchdog | F-01, F-02, F-03, F-04 | `src/mailquery/plugins/runtime.py`, `src/mailquery/plugins/api.py`, `src/mailquery/search_plugins.py`, `src/mailquery/backends/base.py` | `tests/test_outlook.py` (timeout/doctor, `OL-03.04`, `OL-35.11`, `OL-40.05`, `test_com_internal_error`, `MessageNotFound`), `tests/test_plugins.py`, `tests/test_plugins_v1.py`, `tests/test_multidriver.py` | `runtime.py` 790 → **≤800** (≤10 líneas netas; si no, extraer helper a módulo nuevo); `search_plugins.py` 537, `api.py` 318, `base.py` por debajo de 800; línea ≤120, anidamiento ≤4 |
| **M16-1b** — Validación de uid y errores de adjuntos | F-05, F-08 (y captura de F-02 en `cli._run_attachment`) | `src/mailquery/cli.py`, `src/mailquery/search.py`, `src/mailquery/attachments/engine.py`; opcional helper nuevo `src/mailquery/<helper>.py` | `tests/test_outlook.py` (`OL-32.01/.02/.04/.05`, `OL-36.02/.03`, `OL-23`, `OL-35.01`, etc.), `tests/test_remote_attachments.py` (`UT-RMT-05.05`), `tests/test_cli.py`, `tests/test_uid.py`, `tests/test_search.py`, `tests/test_attachments.py` | `cli.py` 1947, `search.py` 3124, `engine.py` 975: **no crecer** (>800) y no añadir violaciones; extraer helpers a módulo nuevo ≤800; `test_outlook.py` 7767, `test_search.py` 3873: no crecer |
| **M16-1c** — Plugins `apple_mail`/`outlook` | F-06, F-07, F-09 (+ reconciliación de F-10 si el dueño la asigna aquí) | `src/mailquery_plugins/apple_mail/backend.py`, `src/mailquery_plugins/apple_mail/store.py` (o `store_query.py`/módulo nuevo), `src/mailquery_plugins/outlook/body.py`; `outlook/com_proxy.py` solo si D-A elige opción B | `tests/test_apple_mail_plugin.py` (`UT-PL-09.01`, nueva `UT-PL-12`), `tests/test_body_sources.py` (`UT-BOD-02.06`), `tests/test_integration.py` (`TC-01.07/.10`, `TC-05.01`, `UT-AM-*`, `TC-08.*`, `TC-05.02`), `tests/test_search.py` (`UT-SR-11.01`), `tests/test_outlook.py` (`OL-31.05`, `OL-32.06` si aplica) | `apple_mail/backend.py` 795 → **≤800** (≤5 líneas netas; extraer a `store_query.py`/módulo nuevo si más); `store.py` 643; `body.py` 320; `test_body_sources.py` 1047/1050 (3 líneas); `test_integration.py` 2922, `test_content_wiring.py` 2150, `test_outlook.py` 7767: no crecer |
| **M16-2** — AST, versión, docs UC1 y suite/cov | G-01, G-02, G-03/G-04 y brief original de M16 | `src/mailquery/__init__.py`, `src/mailquery/data/SKILL.md`, `src/mailquery/data/config.example.toml`, docs/scripts del brief M16, `tests/test_architecture.py` (nuevo), `tests/test_packaging.py`, `tests/test_install_scripts.py`, `tests/test_harness_docs.py`, `tests/test_readonly.py`, `tests/test_warnings_docs.py`, `tests/test_docs_paginacion_config.py`, `tests/fixtures/expected/outlook/attachment_unavailable.json`, `attachment_blocked.json` | `one tests/test_architecture.py tests/test_packaging.py ...`, `suite`, `cov` global ≥85 % | `test_architecture.py` nuevo ≤1050; resto de tests: no crecer si >1050; `src/mailquery/__init__.py` versión `3.0.0a9` y docstring neutro; línea ≤120, anidamiento ≤4 |

- **Dependencias internas:** 1b depende de F-03 (1a) para uids de Apple devueltos como `int`. 1c (F-06) es independiente de 1b si se elige la opción A; si se elige la opción B en 1b, F-06 puede quedar solo como test. F-10 no bloquea 1b.
- **Reservas:** la captura de `MessageNotFound` en `cli._run_attachment` puede vivir en 1b aunque F-02 se implemente en 1a; el brief de 1b debe incluirlo explícitamente. Si D-A (F-04) elige opción B, añadir `runtime.py` y los tests de contrato a 1a y actualizar el brief; si D-B (F-10) elige opción B, añadir `native_ids.py` a 1a y el cambio de contrato a 1a (afecta tests `UT-NID-04`, `UT-PL-05.06`).
- **Puertas comunes:** `verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`; evidencia ≤35 líneas, proposals y handoff por parte. La suite completa y `cov` global solo en M16-2.

## 7. Alcance de M16-2 (cierre de UC 1)

1. **Brief original de M16 sin cambios de fondo:** `tests/test_architecture.py` (grupo `UT-BE-06`, AC-179/AC-180: imports, `sys.platform`/`platform.system` salvo `_platform.py`, `init_wizard.py` y lectura informativa de `--version`, y constantes de cliente; `event=start` sin `backend=`), `src/mailquery/__init__.py` con `__version__ = "3.0.0a9"` y docstring neutro, documentos consumidores de UC 1 y `scripts/install.ps1` (comprobar `drivers:` en `--version`), tests de documentación/empaquetado/scripts/solo-lectura/warnings/docs de paginación, y `CL-06`/`CL-10`/`CL-11`.
2. **Añadir a su write scope:** `tests/fixtures/expected/outlook/attachment_unavailable.json` y `attachment_blocked.json` (G-01) y los ajustes mecánicos de `tests/test_outlook.py` que no se hayan cerrado en 1a/1b/1c (G-03, sin crecer los 7767).
3. **PKG-02.03 + `test_packaging.py`:** línea sintética nueva (G-02) y omisión de la comprobación contra metadatos editables desactualizados de `.venv` cuando el worktree tiene `__version__` distinta; el orquestador refresca `.venv` en el checkout principal y repite `test_packaging.py` tras integrar M16.
4. **Suite y cobertura:** ejecutar `suite` completa y `cov` global (`--include` no; `source` de `pyproject.toml`) ≥85 %; 0 fallos nuevos y solo los skips de host registrados. Antes de editar: capturar la lista completa de fallos/skips con `suite` para fijar el baseline real (hoy no existe uno único).
5. **Propuestas en `work/M16-proposals.md`:** marcar `RC-01…RC-38` implementados, documentos consumidores actualizados, UC 1 → implementado, alta de `UT-BE-06` en `docs/tests/state-backends.md` y `acceptance-matrix.md`, y absorber las propuestas de catálogo G-04 que correspondan (sin editar `docs/tests/` desde el subagente).

## 8. Decisiones abiertas para el orquestador/dueño

**Tabla: Decisiones abiertas**

| ID | Pregunta | Recomendación | Impacto si se elige la alternativa |
|---|---|---|---|
| D-A (F-04) | ¿`com_call_failed` sigue siendo `E_PLUGIN_FAILED` o se preserva `E_INTERNAL` para Outlook? | Mantener `E_PLUGIN_FAILED` (AC-16/RF-50) y reconciliar tests/catálogo | Cambio de protocolo/`Reason`, actualizar UT-ERR-01/05, test_plugins(_v1), catálogo y PRD; no hacerlo mecánicamente |
| D-B (F-10) | ¿OL-32.06 espera `E_CLIENT_BUSY` (contrato de plugin) o `E_LOCKED`/`E_IO` (legado)? | Reconciliar test y catálogo a `E_CLIENT_BUSY`/`E_PERMISSION`/`E_PLUGIN_FAILED` | Cambiar `native_ids.py` y el contrato de caché de plugins; actualizar UT-NID-04.01, UT-PL-05.06, plugins.md |
| D-C (F-07) | ¿Opción A (conexión segura entre hilos, `worker_thread`) u opción B (`execution="direct"`)? | Opción A, conservar `worker_thread` | Opción B cambia capacidad (D-09), rompe/actualiza `UT-PL-09.01` y catálogo |
| D-D (F-06) | ¿Eco de claves en `apple_mail.recipients` (A) o tipado del uid en el núcleo (B)? | A (local, ≤4 líneas) o B si F-05 ya tipa; ambas son válidas | Si B, no cambiar el plugin; verificar `_recipient_lists` con el uid tipado |

## 9. Riesgos y límites a vigilar por los briefs

- Archivos `src/` sobre límite que **no pueden crecer**: `cli.py` (1947), `search.py` (3124), `attachments/engine.py` (975). Archivos al borde: `plugins/runtime.py` (790/800), `apple_mail/backend.py` (795/800), `outlook/com_proxy.py` (780/800). Extraer helpers a módulos nuevos ≤800 antes de pasarse.
- Tests legacy sobre límite que no pueden crecer: `test_outlook.py` (7767), `test_search.py` (3873), `test_integration.py` (2922), `test_content_wiring.py` (2150), `test_plugins.py` (1767); `test_body_sources.py` está en 1047/1050 (3 líneas de margen).
- Reconocer 1a antes de 1b (validador `int|str`); la salida de `one` trunca (usar `suite` con log para la lista completa al inicio de M16-2).
- F-04 y F-10 pueden impedir el verde de la suite si se asumen como “arreglar código” sin decidir el contrato; resolver D-A/D-B antes de lanzar M16-2.
- `tests/test_smoke.py` salta la ruta real en este host: F-07 necesita `UT-PL-12` para no quedar sin cobertura.
