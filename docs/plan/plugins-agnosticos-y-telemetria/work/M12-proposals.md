# Propuestas M12 — motor de adjuntos agnóstico y `UT-RMT-06`

Documento de propuestas para documentos compartidos; no se modificó ningún documento fuera de `docs/plan/`. Evidencia de respaldo: `evidencia/M12.md` (rama `feature/plugins-agnosticos-y-telemetria-m12`, commit de código y tests `037b48e`).

## 1. Conciliación con el PRD (UC `docs/changes/arquitectura-plugins-agnostica.md`)

**Tabla: Propuestas de avance de RC para M12**

| RC | Documento / ancla | Propuesta | Evidencia |
|---|---|---|---|
| RC-26 | `docs/prd/12.11-attachment.md` (`**Tabla: Opciones de \`attachment\`**`; `**Tabla: Precedencia de validaciones y errores de \`attachment\`**`) | Avance: `attachments/engine.py` ya rechaza siempre un `uid` sin `<driver>:` con `E_USAGE` (vía `parse_uid`; sin cambios de comportamiento) y conserva intacto un `MailqueryError` mapeado con `plugin_code` al propagarlo (`_driver_error`). El motor ya no menciona `MailBackend` ni `legacy_uid`. La validación `check_compatibility()`/`BackendRegistry` se ejercita en `tests/test_attachment_plugins.py` con `open_for_uids(..., command="attachment")`; el fallo directo produce `PluginUnavailableError.to_payload("attachment")` con `ok:false`, `exit!=0` y `errors[]` con `plugin_code`. Queda para M13 cablear `cli.py` (`open_for_uids(..., command="attachment")`, `AttachmentsEngine` sobre el backend envuelto, `to_payload("attachment")` y línea de plugin para errores de extracción) y para M16 retirar la prosa de "uid legado del driver nativo del SO" de la tabla de opciones y alinear las filas 2 y 5 de la precedencia. | `src/mailquery/attachments/engine.py`, `tests/test_attachment_plugins.py` (`UT-RMT-06.01–.06`) |

## 2. Catálogo de pruebas: alta de `UT-RMT-06`

**Tabla: Propuesta de alta en `docs/tests/attachments-command.md`**

| Grupo / caso | Tipo | Verifica |
|---|---|---|
| UT-RMT-06 — Recuperación de adjuntos desde un plugin externo (AC-181, AC-183, AC-185 parcial) | — | Archivo: `tests/test_attachment_plugins.py`; sin `cli.main` (D-05). |
| UT-RMT-06.01 | P | Plugin externo con `PluginContext` (`short_id`, `native_ids`, `emit_warning`, `log_event`, `abort_on_timeout`), `Capabilities.execution="direct"` y `check_compatibility()` vía `BackendRegistry`: `engine.recover` produce los mismos registros que un driver nativo (mismos `index`, `original_name`, `sanitized_name`, `saved`, `cached`, `size_bytes`, `sha256`, nombre de archivo y bytes); las operaciones reciben el `native_id` sin prefijo y corren en el hilo llamador; el warning emitido por la sesión se conserva. |
| UT-RMT-06.02 | P | `Capabilities.execution="worker_thread"` ejecuta `parse_native_id`/`attachments` en un hilo trabajador; la segunda corrida devuelve `cached: true` igual que el nativo y no pide bytes al plugin. |
| UT-RMT-06.03 | N | `engine.recover("m1", [1])` y `parse_uid("m1")` sin prefijo `<driver>:` ⇒ `E_USAGE` (exit 2) con hint de forma `<driver>:<native_id>`, sin llamadas al driver ni artefactos en `attachments/` o `tmp/`. |
| UT-RMT-06.04 | N | `open_for_uids(..., command="attachment")` con plugin incompatible (`check_compatibility()` lanza `OS_INCOMPATIBLE`, `plugin_code="E_TEST_OS"`) ⇒ `PluginUnavailableError`; `to_payload("attachment")` con `ok: false`, `command: "attachment"`, `code: E_PLUGIN_INCOMPATIBLE`, `exit != 0`, `errors[0]` = `"bad [E_PLUGIN_INCOMPATIBLE|E_TEST_OS]: ..."` y `hint`; el plugin no se instancia y el sano declarado no se carga. |
| UT-RMT-06.05 | N | `open_for_uids(..., command="attachment")` con un driver no disponible (`CLIENT_NOT_RUNNING`, `plugin_code="E_TEST_NOT_RUNNING"`) y otro incompatible lista todas las líneas en `errors[]` en orden; `code` del primero `E_CLIENT_NOT_RUNNING` (exit 6), `ok: false`, `errors == error.errors`. |
| UT-RMT-06.06 | N | `engine.recover` con un doble cuyo `attachment_stream` lanza un `MailqueryError` con `plugin_code="E_TEST_STREAM"` propaga la misma instancia (`E_ATTACHMENT_UNAVAILABLE`, exit 3); `to_payload("attachment")` da `ok: false` y `exit != 0`, la línea de plugin `"ext [E_ATTACHMENT_UNAVAILABLE|E_TEST_STREAM]: ..."` se compone con `format_error_line`/`build_error_payload` y no se publica ningún archivo. |

## 3. Matriz de aceptación

**Tabla: Propuesta de actualización de `docs/tests/acceptance-matrix.md`**

| AC | Cobertura propuesta | Nota |
|---|---|---|
| AC-181 | `UT-MD-14.01–.06`, `UT-RMT-06.01–.02` | Ya cita `UT-RMT-06` como complemento; añadir que la ruta `attachment` queda cubierta por `tests/test_attachment_plugins.py` (PluginContext, `Capabilities.execution`, `check_compatibility()`/`BackendRegistry`, paridad con nativo). `doctor` sigue en M13/M14a. |
| AC-183 | Alta de fila: `UT-MD-15.02`, `UT-RMT-06.04–.06` | Parcial: el motor de adjuntos ya produce fallo directo con `ok:false`, `exit!=0` y `errors[]` con `plugin_code`; el cableado CLI/exit y el sobre plano completo se verifican en M13 (`UT-CLI-28`). |
| AC-185 | `UT-UID-04`, `UT-ST-09`, `UT-RMT-06.03` | Parcial: el `uid` sin prefijo se rechaza con `E_USAGE` también en el motor de adjuntos; `state.json`/CLI en M03/M10/M13. |
| AC-188 | Sin cambio por M12 | `source.location`, `--version` y `mailboxes` se cubren en `UT-MD-14`/`UT-MD-15` (M11) y M13; `UT-RMT-06` usa ya el contrato de `uid` prefijado y registros de `attachment` actuales. |

## 4. Coordinación con milestones consumidores

**Tabla: Propuestas de coordinación de M12**

| Tema | Propuesta | Hitos afectados |
|---|---|---|
| `MailqueryError.plugin_code` | El constructor de `MailqueryError` no acepta `plugin_code`; el runtime (`_attach_plugin_code`) y el registro (`_structured`) lo adjuntan como atributo. El test construye el error mapeado y fija `plugin_code` como atributo, igual que el runtime, y comprueba que `_driver_error` lo pasa intacto. Mantener esa convención en el cableado CLI. | M13 |
| Línea de error de plugin en `attachment` | `MailqueryError.to_payload()` renderiza la gramática de núcleo (`core [CODE]: ...`), sin driver ni `plugin_code`. Para que AC-183 liste `<driver> [<CODE>|<PLUGIN_CODE>]: <message>` en fallos de extracción, M13 debe envolver el error del motor con el driver del `uid` (p. ej. `format_error_line` + `build_error_payload` o `PluginUnavailableError`) al construir el sobre; los fallos de apertura ya salen con `PluginUnavailableError.to_payload("attachment")`. | M13 |
| Cableado de `attachment` en `cli.py` | Abrir con `open_for_uids(config, registry, (driver,), command="attachment", home=home)`, capturar `PluginUnavailableError` y emitir `to_payload("attachment")` con su exit; construir `AttachmentsEngine(home, config.attachments, backend_envuelto, stream_guard=AttachmentStreamGuard(driver))`. Retirar la apertura/alcance antiguos de `_run_attachment` y `_resolved_scope`. | M13 |
| Renombre interno del motor | `_legacy_uid` pasa a `_native_uid` y la variable `legacy_uid` a `native_uid`; no hay referencias externas en `src/` ni en `tests/` (verificado con búsqueda). El contrato público (`recover`, `AttachmentsEngine`, `AttachmentDriver`) no cambia. | M13, M15d, M16 |
| Tests legados de adjuntos | `tests/test_attachments.py` y `tests/test_remote_attachments.py` no se tocan en M12 (M15d); sus dobles usan el contrato antiguo y la cobertura global de `engine.py` se mide en M16. | M15d, M16 |
| Documentación consumidora | Actualizar `12.11-attachment.md` (tabla de opciones sin uid legado y precedencia 2/5) y la prosa de `rc-26`; catálogo y matriz según las secciones 2 y 3. | M16 |
