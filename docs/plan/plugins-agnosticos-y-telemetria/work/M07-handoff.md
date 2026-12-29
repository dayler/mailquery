# Handoff M07 → M08 — wiring de los módulos auxiliares de `outlook`

**Estado:** M07 completo y en verde; no hay fallos abiertos. Los 6 módulos están commiteados en la rama `feature/plugins-agnosticos-y-telemetria-m07`.

## Contrato de composición

**Tabla: Constructores y dependencias de los servicios**

| Módulo | Pieza | Constructor / uso |
|---|---|---|
| `com_proxy` | `Watchdog`, `ReadOnlyCom`, `call_com` | `Watchdog(context=context)` (o `timeout=...`, `on_expire=...`); `connect` usa `WATCHDOG` si no se pasa uno |
| `com_client` | `connect`, `default_gen_path`, `import_pywin32`, `check_registration`, `WinRegistry`, `pywin32_gen_path`, `oom_policy`, `active_antivirus`, `WmiSecurityCenter`, `get_drive_type` | `connect(context=context, outlook_app=..., registry=..., pywin32=..., gen_path=..., watchdog=self._watchdog)` |
| `mailboxes` | `MailboxesService(context, app)` | `app` es un callable sin argumentos que devuelve el proxy `ReadOnlyCom` de `Application` (tu `_app()` perezoso) |
| `messages` | `MessagesService(context, app, mailboxes)` | `mailboxes` satisface `FolderProvider` (incluye `entry_address` y `recipient_entry_address`) |
| `body` | `BodyService(messages)` | — |
| `attachments` | `AttachmentsService(context, messages)` | usa `context.tmp_dir` para el staging |

`OutlookBackend` (M08) debe crear, en orden: watchdog (`Watchdog(context=context)`), `MailboxesService`, `MessagesService`, `BodyService`, `AttachmentsService`; el método `_app()` llama a `com_client.connect(context=self._context, outlook_app=..., ...)` y guarda el resultado para `describe()`/`doctor`.

## Métodos a delegar

**Tabla: Operaciones del backend y servicio que las implementa**

| Operación / hook | Servicio | Método |
|---|---|---|
| `accounts()` | mailboxes | `accounts()` (ya incluye `excluded_reason`; el aviso `W_STORE_EXCLUDED` se emite al clasificar el perfil) |
| `mailboxes()` | mailboxes | `mailboxes()` |
| `mailboxes_without_counters(account_uuids=None)` | mailboxes | `mailboxes_without_counters(...)` |
| `resolve_mailbox(account_uuid, ref)` | mailboxes | `resolve_mailbox(...)` |
| `query(...)` | messages | `query(...)` |
| `membership(uids)` | messages | `membership(...)` |
| `duplicate_counts(mailbox_ids)` | messages | `duplicate_counts(...)` |
| `recipients(uids)` | messages | `recipients(...)` |
| `find_message(uid)` | messages | `find_message(...)` (devuelve `None` para stores excluidos; `MessageNotFound` si el item ya no existe) |
| `load_body(row)` / `load_snippet(row)` | body | `load_body(row)` / `load_snippet(row)` |
| `load_headers(row)` | body | `load_headers(row)` |
| `unreadable_attachments(row)` | attachments | `unreadable_attachments(row)` |
| `attachment_names(uid)` / `attachments(uid)` / `attachment_stream(uid, index)` | attachments | homónimos |
| `printed_messages(native_ids)` / `display_native_id(native_id)` | messages | homónimos |
| `parse_native_id(native_id)` | messages | función de módulo `messages.parse_native_id(native_id)` |
| `items_opened` | messages | propiedad `MessagesService.items_opened` |
| `not_found_hint` | messages | constante `messages.NOT_FOUND_HINT` |

## Cierre y doctor

- `OutlookBackend.close()`: llama a `mailboxes.close()`, `messages.close()`, `attachments.close()` y cierra `context.native_ids` si existe (`context.native_ids.close()`).
- `doctor_checks()` es de M08: usa `com_client.import_pywin32`, `com_client.pywin32_gen_path`, `com_client.oom_policy`, `com_client.active_antivirus`, `com_client.WmiSecurityCenter` y `mailboxes.profile()` para el chequeo `stores`. El detalle de timeout para doctor es `com_proxy.DOCTOR_TIMEOUT_DETAIL`.
- `bind_doctor_timeout(finish)`: M08 asigna `self._watchdog.doctor_handler = lambda _seconds: finish(...)`; el handler debe completar el informe y terminar el proceso con exit 0 (el watchdog solo lo invoca y retorna).
- `bind_command(command)`: `self._watchdog.command = command` (el watchdog lo usa para `doctor_mode`).

## Notas de comportamiento

- **Errores:** todo fallo es `PluginError`. `ComCallError` (subclase de `PluginError`, con `.hresult`) mapea a `E_PLUGIN_FAILED` con `plugin_code="E_OUTLOOK_COM_UNAVAILABLE"` si no se captura; `outlook_not_running()` es `Reason.CLIENT_NOT_RUNNING` + `E_OUTLOOK_COM_UNAVAILABLE`; `dependency_missing()` es `Reason.DEPENDENCY_MISSING` + `E_OUTLOOK_PYWIN32_MISSING`. Los código de error propios se documentan en `evidencia/M07.md`.
- **Watchdog:** `Watchdog(context=context)` usa `context.abort_on_timeout(seconds, detail)` y `context.log_event("watchdog_error", exc_info=True)`. Nunca importa `cli` ni `logging_setup`.
- **Test seams esperados:** `outlook_app`, `registry`, `security_center`, `pywin32`, `gen_path`/`tmp_root` y `watchdog` se quedan en M08; inyéctalos en `_app()`/`doctor_checks` y pasa solo `app` a los servicios. Para tests sin pywin32, `_check_pywin32` puede usar `import_pywin32` con un `gen_path` temporal.
- **Fallo de `GetItemFromID`:** `com_proxy.MAPI_E_NOT_FOUND`, `MAPI_E_INVALID_ENTRYID` (ausencia) y `E_FAIL` (no abrible) ya están capturados dentro de `MessagesService.open_item`.
- **S/MIME:** la clase de mensaje se recuerda por EntryID al construir filas (`message_class_of`), por lo que `load_body`, `load_headers` y `unreadable_attachments` no dependen de `MessageRow.message_class`.

## Comando siguiente

`python3 -m py_compile src/mailquery_plugins/outlook/*.py` y, tras escribir `backend.py`, la puerta de M08 (`verify-milestone.py` con base `feature/plugins-agnosticos-y-telemetria-batch-2`).
