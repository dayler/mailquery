# Propuestas M02 — documentos compartidos y migraciones diferidas

Documento de propuestas para el orquestador; no modifica documentos compartidos.

## 1. `docs/tests/plugins.md`

**Tabla: Alta propuesta de UT-PL-07**

| Bloque | Contenido propuesto |
|---|---|
| Título | `#### UT-PL-07 — Superficie pública ampliada y ejecución declarativa` |
| Requisitos y archivo | `Requisitos: RF-116, RF-118, AC-181, AC-187 · Archivo: tests/test_plugins_v1.py` |
| `.01` | `mailquery.plugins` reexporta `MailBackend`, tipos de fila, `Uid`, `MessageNotFound`, `Capabilities`, `DriverMetadata`, `PluginContext`, `PluginError`, `Reason`, `short_id` y `SHORT_ID_ALPHABET`; `mailquery.plugins.api` reexporta el protocolo de `runtime`; `RESERVED_DRIVER_NAMES` queda fuera de `__all__`. `PluginContext` entrega `driver`, `home`, `tmp_dir`, `native_ids`, `short_id`, `emit_warning`, `log_event` y `abort_on_timeout`, con valores por defecto seguros. |
| `.02` | Modelo común limpio: `BodySource.location`, `MessageRow.dedupe_key` sin `global_message_id` ni `message_class`, `AccountRow.excluded_reason` sin `store_index`/`labelled`/`excluded`, `BodyRow.body_html`/`reply_evidence` opcionales; `MailBackend.check_compatibility()` no-op sobrescribible, `load_headers()` por defecto `None`, sin `labels_available`/`excluded_stores`/`parse_uid`, con `ExcludedStoreError` y `MessageNotFound` operativos; `METADATA_OPERATIONS` sin operaciones de cliente retiradas. |
| `.03` | `Capabilities.execution`: `worker_thread` por defecto ejecuta en hilo `mailquery-driver-call`; `direct` ejecuta en el hilo llamador, mapea `PluginError` con `plugin_code`, convierte fallos no mapeados y resultados inválidos en `E_PLUGIN_FAILED`, comprueba el plazo al volver ⇒ `E_CLIENT_TIMEOUT`, y conserva el paso inline legado de `internal=True`. `wrap_driver` es idempotente y deja crudos los streams de plugins; `display_native_id` valida nativos de plugins y no de drivers legados. |
| `.04` | (si se divide `.03`) `call_driver`/`call_optional_operation` aceptan `execution` explícito y `internal` legado; `printed_messages` se ejecuta por el protocolo. |

## 2. `docs/tests/plugin-runtime.md`

**Tabla: Alta propuesta de UT-ERR-05**

| Bloque | Contenido propuesto |
|---|---|
| Título | `#### UT-ERR-05 — Catálogo extensible de razones y códigos de plugin` |
| Requisitos y archivo | `Requisitos: RF-116, AC-186 · Archivo: tests/test_plugins_v1.py` |
| `.01` | `Reason` tiene 19 miembros; `OS_INCOMPATIBLE` ⇒ `E_PLUGIN_INCOMPATIBLE` (3), `CLIENT_NOT_RUNNING` ⇒ `E_CLIENT_NOT_RUNNING` (6), `CLIENT_UNSUPPORTED` ⇒ `E_CLIENT_UNSUPPORTED` (3), `DEPENDENCY_MISSING` ⇒ `E_DEPENDENCY_MISSING` (3), `STORE_NOT_FOUND` ⇒ `E_STORE_NOT_FOUND` (3), `SCHEMA_UNSUPPORTED` ⇒ `E_SCHEMA_UNSUPPORTED` (3), en contexto genérico y de adjuntos. |
| `.02` | `BUSY` ⇒ `E_CLIENT_BUSY` (exit 5); `CLIENT_NOT_RUNNING` ⇒ `E_CLIENT_NOT_RUNNING` (exit 6) con `plugin_code` válido propagado; la línea plana es `driver [E_CLIENT_NOT_RUNNING\|<PLUGIN_CODE>]: ...`. |
| `.03` | `PluginError.plugin_code` válido (1–64, `[A-Z0-9_]`) se conserva y propaga al error mapeado; valores inválidos (vacío, minúsculas, guion, espacio, símbolo, 65 caracteres, no string) se descartan y la línea omite `\|`; motivo desconocido con `plugin_code` válido ⇒ `E_PLUGIN_FAILED` con el código de plugin. |
| `.04` | Hints por defecto de las 6 razones nuevas; saneado y truncado de `hint`/`detail`/`log_message`; `sanitize_error_field` con no strings, controles C0/C1/bidi, UTF-8 multibyte y sustitutos sueltos. |
| `.05` | `map_plugin_error` directo conserva el contexto de adjuntos y hint del motivo; motivo desconocido ⇒ `E_PLUGIN_FAILED`. |
| `.06` | Fallo no mapeado ⇒ `E_PLUGIN_FAILED` (3) sin texto del plugin; 25 retornos inválidos ⇒ `E_PLUGIN_FAILED`; 19 retornos válidos pasan los validadores. |
| `.07` | `METADATA_TIMEOUT_SECONDS` se lee de `mailquery.plugins.api` en cada llamada; plazo inyectado superado ⇒ `E_CLIENT_TIMEOUT` (3) con hint. |
| `.08` | `AttachmentStreamGuard`: stream sin política, presupuesto agotado (`TimeoutError`), `PluginError` preservado, fallo inesperado ⇒ `E_PLUGIN_FAILED`, bloque lento cortado y cierre limpio. |

## 3. `docs/tests/acceptance-matrix.md`

**Tabla: Cobertura parcial propuesta para AC-181, AC-186 y AC-187**

| AC | Propuesta |
|---|---|
| AC-181 | Añadir `UT-PL-07` como cobertura parcial de M02 (reexportaciones, `PluginContext`, modelo común limpio, `check_compatibility`, `load_headers`, `body_html`/`excluded_reason`, `Capabilities.execution`); conservar `UT-MD-14`, `UT-RMT-06`, `UT-DR-11` y los tests de plugins de M05–M13 para la paridad funcional completa en comandos. |
| AC-186 | Añadir `UT-ERR-05` como cobertura parcial de M02 (6 razones nuevas, `plugin_code`, `E_CLIENT_BUSY`, `E_CLIENT_NOT_RUNNING`, saneado y mapeo directo); conservar `UT-OUT-07`, `UT-CLI-28` y `test_mcp_server` para el sobre plano en CLI/MCP (M13/M14a/M15a–M15e). |
| AC-187 | Añadir `UT-PL-07.01` como cobertura parcial de `PluginContext.emit_warning`; la emisión y agrupación genérica en comandos se cierra en M05–M08/M11 y M16. |

## 4. `docs/changes/arquitectura-plugins-agnostica.md`

**Tabla: Avance parcial propuesto de RC-06, RC-09, RC-13 y RC-20**

| RC | Propuesta |
|---|---|
| RC-06 | Anotar avance parcial en M02: `mailquery.plugins` reexporta la superficie completa de RF-118; `PluginContext` ampliado; `Capabilities.execution`; `MailBackend.check_compatibility()` y `load_headers`; catálogo de `Reason` ampliado y `plugin_code`; sin rama nominal en el runtime (el respaldo de nombres reservados es temporal hasta M05/M06/M08). El registro dinámico y la degradación uniforme se cierran en M04/M07/M09/M11/M13. |
| RC-09 | Anotar avance parcial en M02: el protocolo de plugin en `plugins/api.py` + `plugins/runtime.py` sustituye `RESERVED_DRIVER_NAMES` por `Capabilities.execution` para elegir hilo trabajador o ejecución directa; `METADATA_OPERATIONS` y validadores limpios de operaciones de cliente. El registro y `doctor` sin bloque nativo se cierran en M04/M13/M16. |
| RC-13 | Anotar avance parcial en M02: `BodySource.location`, `MessageRow.dedupe_key` sin `message_class`, `AccountRow.excluded_reason`, `BodyRow.body_html`/`reply_evidence` y `ExcludedStoreError` como shim hasta M13. La migración de `apple_mail`/`outlook`/`store`/`search`/`output` y `state.json schema 3` se cierra en M05–M13. |
| RC-20 | Anotar avance parcial en M02: `Reason` con las 6 razones nuevas y mapeo cerrado, `BUSY` ⇒ `E_CLIENT_BUSY`, `CLIENT_NOT_RUNNING` ⇒ `E_CLIENT_NOT_RUNNING`; `PluginError.plugin_code` validado y propagado como atributo del error mapeado. El diccionario del PRD, el renderizado en CLI/MCP y la retirada de consumidores de códigos retirados se cierran en M13/M14a/M16. |

## 5. `TRAZABILIDAD.md`, `MASTER-PLAN.md` y `BITACORA.md`

- Marcar M02 como completado tras el merge del lote 1 y registrar el commit de cierre.
- Anotar que AC-181, AC-186 y AC-187 reciben cobertura parcial en M02 (`UT-PL-07`, `UT-ERR-05`) y se cierran en M11–M16.
- El brief de M02 tiene actualizadas sus fases y su registro de progreso; la evidencia está en `evidencia/M02.md`.

## 6. Migraciones diferidas de consumidores (fuera del ámbito de M02)

**Tabla: Consumidores pendientes de migrar**

| Archivo | Punto | Cambio requerido | Milestone previsto |
|---|---|---|---|
| `src/mailquery/backends/registry.py` | import de `RESERVED_DRIVER_NAMES` (~L42) y uso (~L238) | Retirar el uso de nombres reservados; validar/registrar `Capabilities.execution` y la compatibilidad mediante `check_compatibility()`. | M04 |
| `src/mailquery/cli.py` | import `AttachmentStreamGuard, RESERVED_DRIVER_NAMES` (~L94) y `_attachment_stream_guard` (~L1926-1935) | Importar `AttachmentStreamGuard` desde `mailquery.plugins`/`runtime`; sustituir el filtro por nombre por `Capabilities.execution`; retirar `RESERVED_DRIVER_NAMES`. | M09/M13 |
| `src/mailquery/search.py` | `wrap_driver(..., internal=...)` (~L361-368), `call_optional_operation(..., internal=...)` (~L565-570, L1234-1239), `_INTERNAL_DRIVERS` | Usar `Capabilities.execution` (o dejar que `wrap_driver` lo lea del backend) y retirar el parámetro `internal`. | M11 |
| `src/mailquery/backends/apple_mail.py` | `capabilities` (~L84-90) | Declarar `"execution": "direct"`; retirar `labels_available`, `excluded_stores()`, `parse_uid()`, `store_index`/`labelled`/`excluded` de `accounts()` y `message_class` de filas; usar `dedupe_key`, `location`, `body_html`, `excluded_reason`. | M05/M06 |
| `src/mailquery/backends/outlook.py` | `capabilities` (~L393-399) | Declarar `"execution": "direct"`; retirar `labels_available`, `excluded_stores()`, `parse_uid()`, `message_class` de filas y `excluded`; usar `dedupe_key`, `location`, `body_html`, `excluded_reason`; `check_compatibility()`. | M07/M08 |
| `src/mailquery/cli.py`, `config_cli.py`, `init_wizard.py` | construcciones de `PluginContext` (~L1417, L2774; ~L680; ~L345) | Pasar `driver`, `tmp_dir = home/"tmp"/"plugin-<driver>"`?, `short_id`, `emit_warning`, `log_event` y `abort_on_timeout` con los servicios del núcleo; `native_ids` según corresponda. | M04–M10/M13 |
| `src/mailquery/cli.py`, `mcp_server.py` | `MailqueryError.to_payload` / renderizado | Renderizar `plugin_code` en la línea `driver [CODE\|PLUGIN_CODE]` a partir del atributo `plugin_code` que adjunta `map_plugin_error`; adaptar el sobre plano y múltiples fallos. | M13/M14a |
| `src/mailquery/search.py` | `_headers_body` (~L2941-2961) | Tratar `load_headers(row) -> None` como gancho ausente cuando la base lo expone. | M11 |
| `src/mailquery/search.py`, `config.py`, `cli.py` | `excluded_stores()` (~L1357), `labels_available` (~L334), `ExcludedStoreError` (~L2009; search ~L1149) | Migrar a `AccountRow.excluded_reason`, `W_STORE_EXCLUDED` y retirar `excluded_stores()`; retirar `ExcludedStoreError` al migrar `cli.py` (D-06). | M09/M11/M13 |
| `tests/test_plugins.py`, `tests/test_backends.py`, `tests/test_doctor.py` | aserciones de `len(Reason) == 13`, conjunto exacto de operaciones de `MailBackend`, `E_OUTLOOK_NOT_RUNNING` | Actualizar a `Reason` de 19 miembros, protocolo limpio y códigos generalizados. | M05/M06/M15a |
| `tests/test_remote_attachments.py`, `tests/test_multidriver.py`, `tests/test_show_native_id.py`, `tests/test_plugins.py` | CLI con errores (`KeyError: 'error'`) y `RESERVED_DRIVER_NAMES` | Migrar al sobre plano y a `Capabilities.execution`; retirar `RESERVED_DRIVER_NAMES` del import. | M13/M15d/M15e |
| `docs/INTERFACES.md`, `README*`, `skills/mailquery/SKILL.md`, `docs/prd/*` | contrato de plugin, modelo común, errores planos y `excluded_reason` | Actualizar la documentación consumidora. | M16 |

## 7. Notas para el orquestador

- No hay contradicciones bloqueantes.
- **`RESERVED_DRIVER_NAMES`:** se mantiene como alias de compatibilidad fuera de `__all__` porque `backends/registry.py`, `cli.py` y `tests/test_remote_attachments.py` (fuera de alcance) lo importan a nivel de módulo; el runtime lo usa solo como respaldo de ejecución para drivers legados sin `Capabilities.execution` declarado. Al migrar M05/M06/M08 (backends nativos con `"execution": "direct"`) y M09/M11/M13 (consumidores), el alias y el respaldo deben retirarse por completo. Si el orquestador prefiere retirarlo ya en M02, requiere ampliar el alcance a `registry.py`, `cli.py` y `test_remote_attachments.py` en el mismo lote o aceptar la rotura temporal de importación.
- **Línea base de suite:** en la base `167be65` se observa que `cli.py::_report_error` lee `payload["error"]` mientras `errors.py::to_payload` devuelve el sobre plano de M01; por eso los módulos legados de CLI que provocan errores fallan con `KeyError: 'error'` (ver triaje en `evidencia/M02.md`). No lo introdujo M02 y lo resuelve M13/M15.
- **`tests/test_plugins.py`:** sus fallos de `len(Reason) == 13` y del sobre de error antiguo son aserciones obsoletas tras M01/M02; se migran en M15a (D-03/D-05). No se tocó el archivo ni creció.
- **`PluginContext`:** los campos nuevos tienen valores por defecto para no romper las construcciones fuera de alcance; el cableado real de los servicios (`emit_warning` hacia `warnings.py`, `log_event` hacia `logging_setup`, `abort_on_timeout` con vaciado y salida limpia) corresponde a M04–M13.
