# Propuestas M11 — degradación multi-plugin, `cursors` por driver y cuerpo genérico

Documento de propuestas para documentos compartidos; no se modificó ningún documento fuera de `docs/plan/`. Evidencia de respaldo: `evidencia/M11.md` (rama `feature/plugins-agnosticos-y-telemetria-m11`, commit de código y tests `5ab354e`).

## 1. Conciliación con el PRD (UC `docs/changes/arquitectura-plugins-agnostica.md`)

**Tabla: Propuestas de avance de RC para M11**

| RC | Documento / ancla | Propuesta | Evidencia |
|---|---|---|---|
| RC-14 | `docs/prd/12-cli.md` (`**Tabla: Comandos**`) | Avance: `mailboxes` ya no emite `excluded_stores` en JSON ni en texto; un plugin que excluye stores lo reporta por `W_STORE_EXCLUDED` en `warnings` y sin `[scope]` devuelve `accounts: []` + `W_NO_ACCOUNTS` sin abrir plugins. Queda actualizar la prosa de `12-cli.md` y el render `--text` (`mailboxes_text.py`, M13) en M13/M16. | `search.py` (`_mailboxes_command`, `run_mailboxes`), `UT-MD-14.05`, `UT-MD-14.06`, `UT-MD-15.04` |
| RC-15 | `docs/prd/12.03-new.md` (`### 12.3`) | Avance: `new` emite `cursors: {"<driver>": {"previous", "current"}}`; cada driver sano avanza su cursor con su lookback y los fallidos conservan el suyo; `W_FIRST_RUN` nombra solo los drivers sin cursor. Pendiente de redacción en `12.03-new.md` y del consumidor CLI (M13). | `search.py` (`_new_command`, `_new_threshold`), `search_plugins.py` (`cursor_entries`, `first_run_warning`), `UT-MD-15.03` |
| RC-16 | `docs/prd/12.04-show.md` (`### 12.4`) | Avance: `show --fields source` emite `source.location` (y `source.partial`) en lugar de `source.emlx_path`. Pendiente de prosa en `12.04-show.md` y del consumidor CLI (M13). | `search.py` (`_show_command`), `UT-MD-14.03` |
| RC-17 | `docs/prd/12.05-1-contrato-json.md` (`### 12.5 Contrato de salida (JSON)`) | Avance: el motor ya agrega `PluginUnavailableError.to_payload()` con sobre plano `ok`, `command`, `code`, `errors`, `hint`; `new` usa `cursors`; `mailboxes` carece de `excluded_stores`; los warnings de sesión de plugin entran por el sink y se agrupan genéricamente. Pendiente de prosa del contrato y cableado del sobre/exit en `cli.py` (M13). | `search_plugins.py` (`PluginUnavailableError`, `_append_warning`), `output.py` (`build_success_envelope`), `UT-MD-15.01–.02` |
| RC-19 | `docs/prd/12.05-3-ejemplos-contenido-salida.md` | Avance: ejemplos de `mailboxes` sin `excluded_stores` y del error plano disponibles en el código; pendiente de actualizar los ejemplos del PRD en M16. | `UT-MD-15.02`, `UT-MD-15.04` |
| RC-32 | `docs/prd/18-procesamiento-unico.md` (`## 18`) | Avance: `state.json` (`schema: 3`) guarda `cursors["<driver>"]` y `new` procesa cada driver con su propio umbral/lookback sin perder mensajes de los sanos cuando otro plugin falla; `--peek` no guarda. Pendiente de prosa en `18-procesamiento-unico.md` (M16). | `UT-MD-15.03` |

## 2. Catálogo de pruebas: alta de UT-MD-14 y UT-MD-15

**Tabla: Propuesta de alta en `docs/tests/plugin-runtime.md`**

| Grupo / caso | Tipo | Verifica |
|---|---|---|
| UT-MD-14.01 | P | Plugin externo: `PluginContext` (driver, home, tmp_dir, short_id, native_ids, emit_warning, log_event, abort_on_timeout) y `Capabilities.execution="direct"` corre en el hilo llamador; `worker_thread` por defecto no. |
| UT-MD-14.02 | P | `load_headers()` alimenta `show --fields headers` (`From`, `To`, `Cc`, `Subject`, `Date`, `Message-ID`) y los avisos `W_SENDER_AUTH_FAILED`/`W_REPLY_TO_MISMATCH`; sin hook o con retorno `None` no hay avisos ni lectura de cuerpo. |
| UT-MD-14.03 | P | `body_html` legible → texto visible, `hidden_chars` y `W_HIDDEN_CONTENT`; HTML sin texto visible → `W_HTML_NO_TEXT` y snippet vacío; citas HTML (`gmail_quote`) se cortan como en nativos. |
| UT-MD-14.04 | P | `reply_evidence=True` corta citas de texto plano de cualquier plugin (`quoted_chars`), `--keep-quoted` las conserva y las ventanas de coincidencia respetan las citas; `scan.messages_read` cuenta lecturas. |
| UT-MD-14.05 | P | `AccountRow.excluded_reason` omite la cuenta con el warning del plugin (`W_STORE_EXCLUDED`) sin fallar; `mailboxes` conserva la cuenta y no emite `excluded_stores`; `dedupe_key` colapsa copias con `duplicate_count` y las claves nulas quedan únicas. |
| UT-MD-14.06 | P | `bind_command` recibe cada comando; sesión de warnings `emit_warning` saneada (sin ANSI, códigos inválidos descartados) y agrupación genérica de códigos de plugin en el sobre. |
| UT-MD-15.01 | P | Degradación parcial en `search`, `new` y `mailboxes`: plugin incompatible por SO (`E_PLUGIN_INCOMPATIBLE|E_TEST_OS`) y fallo de importación (`E_PLUGIN_INCOMPATIBLE` sin `plugin_code`) se omiten con `W_PLUGIN_UNAVAILABLE`, resultados del sano y log `event=plugin_unavailable` sin PII. |
| UT-MD-15.02 | P/N | Fallo total: `PluginUnavailableError` con `code` del primer fallo en orden de declaración, todas las líneas en `errors[]`, sobre plano; fallo directo en `show`; `open_for_uids` con varios fallidos lista todos; driver no declarado ⇒ `E_ACCOUNT_NOT_IN_SCOPE` sin cargar; no instalado o ausente del registro ⇒ `E_DRIVER_UNKNOWN`. |
| UT-MD-15.03 | P | `new` con `cursors` por driver: avance solo de sanos, cursor fallido preservado y `W_FIRST_RUN` parcial; primera corrida con todos los drivers, `--peek` sin guardar, segunda corrida sin `W_FIRST_RUN`, primera corrida sin mensajes, y ámbito solo con cuentas excluidas ⇒ `W_NO_ACCOUNTS` y sin cursores. |
| UT-MD-15.04 | P | `mailboxes` sin `[scope]` devuelve `accounts: []` + `W_NO_ACCOUNTS` sin abrir ni cargar plugins; `search` en el mismo ámbito tampoco los abre. |

**Tabla: Propuesta de actualización de `docs/tests/acceptance-matrix.md`**

| AC | Cobertura propuesta | Nota |
|---|---|---|
| AC-181 | UT-MD-14.01–.06 | Parcial: `attachment` y `doctor` se cubren en M12–M14a. |
| AC-182 | UT-MD-15.01 | Parcial: exit 0 y `W_PLUGIN_UNAVAILABLE` en CLI se verifican en M13; el motor ya devuelve el payload y el warning. |
| AC-183 | UT-MD-15.02 | Parcial: exit != 0 y sobre plano en CLI se verifican en M13; el error agregado y `to_payload` ya están cubiertos. |
| AC-185 | UT-MD-15.03 | Parcial: `config`/`state` en M09/M03; `new` en el motor cubierto aquí; CLI en M13. |
| AC-187 | UT-MD-14.05, .06; UT-MD-15.01–.03 | Motor cubierto; emisión de plugins internos por sink en M05–M08/M15. |
| AC-188 | UT-MD-14.03, .05, .06; UT-MD-15.01, .04 | Parcial: `--version` y `mailboxes --text` en M13. |

## 3. Coordinación con milestones consumidores

**Tabla: Propuestas de coordinación de M11**

| Tema | Propuesta | Hitos afectados |
|---|---|---|
| Firma de `search.py` | `run_search(config, filters, *, registry=None, ...)`; `run_new(config, state_store, *, registry=None, ...)`; `run_show(config, uid, *, driver=None, registry=None, session=None, ...)`; `run_mailboxes(config, *, registry=None, fields=None)`. El CLI deja de pasar `backend`/`drivers`/`native` y abre con `BackendRegistry()`. | M13 |
| Claves de salida | `new` cambia `cursor` por `cursors` (`{"<driver>": {"previous", "current"}}`); `show --fields source` cambia `source.emlx_path` por `source.location`; `mailboxes` pierde `excluded_stores`; dedupe por `dedupe_key`. Actualizar `cli.py`, `mailboxes_text.py` y tests legados. | M13, M15b–M15e |
| Helpers internos de `search.py` | `_resolved_scope(config, pool, *, with_mailboxes=True)`; `_include_entries(pool, resolved, refs)`; `_resolve_include_mailboxes(pool, resolved, refs)`; `_config_for_driver(config, driver)`; retirados `_native_driver`, `_driver_pool`, `_activation_warnings`, `_labels_warnings`, `_store_excluded_warning`, `_excluded_store_error`, `_INTERNAL_DRIVERS`. Los tests que llamaban a esas firmas se migran en M15c. | M13, M15c |
| `cli.py` y `config_cli.py` | `cli.py` aún importa símbolos retirados (`_excluded_store_error`, `_store_excluded_warning`) y llama las firmas antiguas; `config_cli.py` mantiene el import roto de `platform_native_driver` (R-01, M10). | M13, M10 |
| `mailboxes_text.py` | Aún espera `excluded_stores`; ajustar el render `--text` al contrato sin esa clave y a `source.location`. | M13 |
| `tests/fakes/plugin.py` | El doble conserva el contrato antiguo (`emlx_path`, `excluded_stores`, `load_body` sin `body_html`/`load_headers`); M11 usa su propio doble en `test_multidriver_degradation.py`. Migrar el doble compartido si M12–M15 lo requieren. | M12–M15 |
| `tests/test_output.py` / `output.py` | Sin cambios en M11: las 9 aserciones siguen vigentes y `build_success_envelope` ya agrupa genéricamente los `W_*` de plugin; la normalización genérica se prueba en `tests/test_multidriver_degradation.py` (D-03). | M16 (revisión documental) |
| Documentación de ejemplo | Actualizar ejemplos de `new` (`cursors`), `show` (`source.location`), `mailboxes` (sin `excluded_stores`) y sobre plano de errores en PRD/INTERFACES. | M16 |
