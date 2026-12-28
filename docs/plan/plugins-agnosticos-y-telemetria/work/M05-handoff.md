# Handoff M05 — módulos base de `apple_mail` para M06

- **Estado:** M05 implementado y en verde en `feature/plugins-agnosticos-y-telemetria-m05` (commits `dc839e8`, `a32a974`; evidencia, propuestas y este handoff en el commit posterior de documentación).
- **Hecho:** `src/mailquery_plugins/__init__.py`, `src/mailquery_plugins/apple_mail/{store,store_query,emlx,emlx_parse,accounts}.py`; `tests/test_store.py`, `tests/test_emlx.py` y `tests/test_accounts.py` migrados a los módulos nuevos y ampliados; `run-test.py one` (121 tests) OK; `verify-milestone.py` PASS.
- **Pendiente (M06):** crear `src/mailquery_plugins/apple_mail/{__init__,backend}.py`, eliminar los 4 legados de `src/mailquery/` (`backends/apple_mail.py`, `store.py`, `emlx.py`, `accounts.py`), actualizar `tests/mocks/__init__.py` y crear `tests/test_apple_mail_plugin.py`.
- **Siguiente comando (M06):** `python3 scripts/run-test.py one tests/test_apple_mail_plugin.py tests/test_store.py tests/test_emlx.py tests/test_accounts.py`.
- **Fallos abiertos:** ninguno en el ámbito de M05. Los fallos de tests/CLI legados que dependen de módulos fuera de alcance (R-01/D-05) no son de M05.
- **Nota:** `src/mailquery_plugins/apple_mail/__init__.py` no existe (M06 lo crea); los imports `mailquery_plugins.apple_mail.<módulo>` funcionan como paquete de namespace.

## 1. Superficie para `AppleMailBackend` (M06)

**Tabla: Símbolos importables desde los módulos de M05**

| Módulo | Símbolos | Contrato |
|---|---|---|
| `apple_mail.store` | `open_store(mail_root=None, tmp_root=None)`, `detect_version(mail_root=None)`, `probe_envelope_index(version, tmp_root=None)`, `EnvelopeStore`, `StoreVersion`, `Mailbox`, `SUPPORTED_VERSIONS`, `REQUIRED_COLUMNS`, `STRATEGY_LIVE`, `STRATEGY_COPY`, `run_query` | Misma superficie que el `mailquery.store` legado. `EnvelopeStore`: `version`, `connection`, `strategy`, `tmp_dir`, `mailboxes`, `mailboxes_with_counters()`, `mailbox(rowid)`, `resolve_mailbox(account_uuid, ref)`, `mailbox_dir(mailbox)`, `fingerprint()`, `missing_columns()`, `close()`, gestor de contexto. M06 debe pasar `tmp_root` desde `PluginContext.tmp_dir` (el valor por defecto `~/.mailquery/tmp` se conserva solo para uso aislado). |
| `apple_mail.store_query` | `REQUIRED_COLUMNS`, `STRATEGY_LIVE`, `STRATEGY_COPY`, `run_query`, y helpers privados | Separación de la capa SQLite (conexión de solo lectura, reintento ante bloqueo, huella de esquema, contadores). Los tests parchean `_connect_readonly`/`time.sleep` en este módulo. |
| `apple_mail.emlx` | `resolve_path`, `parse_emlx`, `parse_emlx_headers`, `parse_attachments`, `attachment_stream`, `external_attachment_path`, `EmlxMessage`, `EmlxHeaders`, `EmlxAttachment`, `EmlxAttachments`, `AttachmentReadError`, `HEADER_NAMES`, `AUTHENTICATION_RESULTS_HEADER`, `REPLY_TO_HEADER`, `HEADER_READ_LIMIT`, `ATTACHMENT_CHUNK_SIZE`, `W_EMLX_MISSING`, `W_EMLX_CORRUPT`, `W_BODY_UNREADABLE` | `emlx.py` resuelve rutas y expone el parseo; `emlx_parse.py` contiene los internals y modelos. `resolve_path(store, mailbox, uid)` acepta cualquier objeto con `.version.version_uuid` y `.mailbox_dir(mailbox)` como antes. |
| `apple_mail.accounts` | `AccountLabel`, `AccountLabels`, `default_accounts_db_path`, `REQUIRED_COLUMNS`, `W_ACCOUNT_LABELS_UNAVAILABLE`, `AccountLabels.unavailable_warning()` | Constructor `AccountLabels(db_path=None, tmp_dir=None)`; `available`, `warning`, `label_for`, `all`, `get` sin cambios. No define `AccountRow` ni campos `store_index`/`labelled`. |

## 2. Errores que debe esperar M06

**Tabla: `PluginError` emitidos por los módulos de M05**

| Razón | `plugin_code` | Código del núcleo al mapear | Origen típico |
|---|---|---|---|
| `Reason.PERMISSION` | `E_APPLE_MAIL_STORE_PERMISSION` | `E_PERMISSION` (exit 3) | Permiso denegado/TCC, directorio temporal dentro del store |
| `Reason.STORE_NOT_FOUND` | `E_APPLE_MAIL_STORE_NOT_FOUND` | `E_STORE_NOT_FOUND` (exit 3) | Store ausente, Envelope Index ausente/ilegible |
| `Reason.SCHEMA_UNSUPPORTED` | `E_APPLE_MAIL_SCHEMA_UNSUPPORTED` | `E_SCHEMA_UNSUPPORTED` (exit 3) | Versión V* no soportada o columnas faltantes |
| `Reason.BUSY` | `E_APPLE_MAIL_STORE_BUSY` | `E_CLIENT_BUSY` (exit 5) | Envelope Index bloqueado tras un reintento |
| `Reason.UNREADABLE` | `E_APPLE_MAIL_STORE_INTERNAL` | `E_PLUGIN_FAILED` (exit 3) | Fallo inesperado de E/S o SQLite no clasificado |

`open_store`, `detect_version`, `probe_envelope_index` y `run_query` lanzan `PluginError` directamente; M06 no debe capturarlos como `MailqueryError`. `AttachmentReadError` (de `emlx`) conserva su atributo `reason` de cadena (`not_local`, `unsupported`, `corrupt`, `unreadable`, `smime`) porque el motor de adjuntos del núcleo lo duck-typea.

## 3. Contrato de cuerpo y cabeceras para `load_body`/`load_headers`

**Tabla: Campos de `EmlxMessage` y su traslado a `BodyRow`/`HeaderRow`**

| `EmlxMessage` | Traslado en M06 |
|---|---|
| `headers`, `authentication_results`, `reply_to`, `readable` | `BodyRow.headers`, `authentication_results`, `reply_to`, `readable`; en `load_headers`, `HeaderRow` desde `parse_emlx_headers` (incluye `read`). |
| `body_text`, `body_html` | `BodyRow.body_text` y `BodyRow.body_html` (opcional): cuando hay partes HTML, `body_text=""` y `body_html` trae las partes unidas por `\n`; sin HTML, `body_text` trae el texto plano y `body_html=None`. El núcleo aplica HTML→texto, `W_HTML_NO_TEXT` y `W_HIDDEN_CONTENT` (M11/M12/M13); `emlx` ya no importa `mailquery.output`. |
| `reply_evidence` | `BodyRow.reply_evidence`. |
| `warnings` | `BodyRow.warnings`: `W_EMLX_CORRUPT`/`W_BODY_UNREADABLE` ya vienen en `EmlxMessage.warnings`; `W_EMLX_MISSING` lo añade el backend cuando `resolve_path` devuelve `None`; recuerda el formato con uid completo que espera el catálogo. |
| `path` | `BodySource.location = str(path)` y `BodySource.partial = parsed.partial`. |
| `attachments`, `available`, `partial` | `BodyRow.attachments`, `BodyRow.available`, `BodyRow.partial`. `parse_attachments`/`attachment_stream` se usan para `attachments`/`attachment_stream` del backend tal como en el legado. |
| `parse_emlx_headers` | `load_headers` debe devolver `None` para mensajes sin `.emlx` resoluble (el backend decide) y `HeaderRow` con `read=False` cuando el archivo no se puede leer. |

## 4. Etiquetas de cuenta (`W_ACCOUNT_LABELS_UNAVAILABLE`)

- `AccountLabels.available` sigue indicando si `Accounts4.sqlite` se pudo leer; `AccountLabels.unavailable_warning()` devuelve `"W_ACCOUNT_LABELS_UNAVAILABLE: <motivo>"` o `None`.
- M06 debe emitir `context.emit_warning("W_ACCOUNT_LABELS_UNAVAILABLE", detail)` cuando `unavailable_warning()` no sea `None` y retirar `labels_available`/`E_ACCOUNT_LABELS_UNAVAILABLE`; una etiqueta no resuelta devuelve `E_CONFIG_ACCOUNT_UNKNOWN` (config.py, M09).
- `label_for(uuid)` devuelve la etiqueta conocida o el UUID; el registro de avisos usa el logger del módulo con `NullHandler` (sin ruido en stderr; el backend debe usar `context.log_event`/`emit_warning` para su logging estructurado).

## 5. Puntos de atención

- **Cobertura (M09):** añadir `src/mailquery_plugins` a `[tool.coverage.run].source`; hoy `run-test.py cov --include="src/mailquery_plugins/*"` no encuentra datos.
- **Legados:** `src/mailquery/store.py`, `emlx.py`, `accounts.py` y `backends/apple_mail.py` siguen presentes hasta M06; `tests/mocks/__init__.py` sigue apuntando a los legados. No borrar tests/mocks en M05.
- **Tests legados que importan `mailquery.emlx`/`mailquery.store`:** `test_backends.py`, `test_body_sources.py`, `test_integration.py`, etc. se migran en M15a; `test_store.py`, `test_emlx.py` y `test_accounts.py` ya no ejercitan los legados.
- **`html_to_text`:** sigue disponible en `mailquery.output`; se retiró del módulo `emlx` extraído (y sus tests se movieron fuera de `test_emlx.py`; `tests/test_content.py` cubre el helper).
