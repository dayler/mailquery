# Handoff M12 — motor de adjuntos agnóstico y tests `UT-RMT-06`

**Estado:** M12 completo en su ámbito y puerta de cierre en verde: gate 1 `Ran 6 tests in 0.078s` — `OK`; `verify-milestone.py` `status: PASS`, `functional_status: PASS`, árbol limpio, `python_files_checked: 2`; `attachments/engine.py` se mantiene en 975 líneas (no creció) y `tests/test_attachment_plugins.py` tiene 497 líneas (≤ 1.050). Sin archivos fuera del ámbito de escritura. Propuestas en `work/M12-proposals.md`; evidencia en `evidencia/M12.md`.

## 1. Hecho

- `src/mailquery/attachments/engine.py` (975 líneas, sin crecer): docstring del módulo y del protocolo `AttachmentDriver` sin `MailBackend` (`AttachmentDriver` ahora es el tipo citado); `_legacy_uid` → `_native_uid` y variable `legacy_uid` → `native_uid` en `recover`, `_recover_requested`, `driver_stream` y `_metadata`; sin imports nuevos (`attachments/**` sigue sin importar `mailquery.plugins`, `search_plugins` ni el registro). `parse_uid` ya rechazaba `uid` sin prefijo con `E_USAGE`: confirmado y cubierto por test sin cambiar código. `_driver_error` ya devuelve intacto un `MailqueryError` con `plugin_code`: confirmado con un error mapeado que el motor propaga como la misma instancia. La validación `check_compatibility()` y `BackendRegistry` se ejercita en el test mediante `open_for_uids(..., command="attachment")`.
- `tests/test_attachment_plugins.py` (nuevo, 497 líneas, 6 tests `UT-RMT-06.01–.06`): importa `attachments.engine`, `search_plugins`, `plugins`, `registry`, `errors`, `uid` y `config` directamente, nunca `cli` ni `cli.main`; dobles locales de plugin externo (`PluginContext`, `Capabilities.execution`, `check_compatibility()`, `PluginError`, `Reason`) y de driver nativo; sin tocar `tests/fakes/*`.
- `docs/plan/plugins-agnosticos-y-telemetria/M12-attachments-search-tests.md`: base y fases rellenadas y cerradas; registro de progreso actualizado.

## 2. Contrato y notas para M13/M15d

**Tabla: Puntos de contrato de M12**

| Punto | Detalle |
|---|---|
| `AttachmentDriver` | Se mantienen los miembros `driver`, `parse_native_id`, `attachments`, `attachment_stream`; solo cambian docstrings/renombre interno. El contrato público de `AttachmentsEngine.recover` no cambia. |
| `uid` sin prefijo | `engine.recover` y `parse_uid` fallan con `E_USAGE` (exit 2) antes de llamar al driver o crear caché/staging. |
| `plugin_code` en errores de extracción | El motor conserva `MailqueryError` y su atributo `plugin_code` (puesto por el runtime/registro), pero `MailqueryError.to_payload()` renderiza la línea de núcleo. Para AC-183, M13 debe construir la línea `<driver> [<CODE>|<PLUGIN_CODE>]: <message>` con `format_error_line`/`build_error_payload` (o envolver con `PluginUnavailableError`) al emitir el sobre. Los fallos de apertura ya salen con `PluginUnavailableError.to_payload("attachment")`. |
| Apertura directa | `open_for_uids(config, registry, drivers, command="attachment", home=...)`: cualquier driver incompatible/no disponible lanza `PluginUnavailableError` con todas las líneas en `errors[]`; el test verifica `ok:false`, `command:"attachment"`, `exit != 0` y `plugin_code`. |
| CLI `attachment` (M13) | `cli.py` (`_run_attachment`, `_attachment_instance`, `_resolved_scope`, `_config_for_driver`) aún usa la firma antigua y abre backends sin `open_for_uids(..., command="attachment")`; cablear con el backend envuelto de la sesión, `AttachmentsEngine(home, config.attachments, envuelto, stream_guard=AttachmentStreamGuard(driver))` y `to_payload("attachment")` para `PluginUnavailableError`. |

## 3. Pendientes por archivo y milestone

**Tabla: Migraciones fuera del ámbito de M12**

| Archivo | Punto | Cambio requerido | Milestone |
|---|---|---|---|
| `src/mailquery/cli.py` | `_run_attachment`, `_attachment_instance`, `_resolved_scope`, `_config_for_driver`, `_report_error` | Abrir el driver del `uid` con `open_for_uids(..., command="attachment")`, capturar `PluginUnavailableError` y emitir `to_payload("attachment")` con su exit; construir el motor con el backend envuelto y `AttachmentStreamGuard`; para errores de extracción con `plugin_code`, generar la línea de plugin con el driver del `uid` (AC-183) y retirar las firmas/rutas antiguas (`_resolved_scope` con `native=`, `_config_for_driver` con tres argumentos, `ExcludedStoreError`). | M13 |
| `src/mailquery/cli_help.py`, `src/mailquery/cli.py` | Ayuda de `attachment` con mención a uid legado | Retirar la mención a uid legado del driver nativo del SO y alinear con `12.11-attachment.md`. | M13 |
| `tests/test_attachments.py`, `tests/test_remote_attachments.py` | Tests legados con dobles y contrato antiguo | Migrar a los dobles y contrato agnósticos (prefijo obligatorio, sin `emlx_path`/`legacy_uid`), conservando UT-RMT-01..05. | M15d |
| `docs/prd/12.11-attachment.md` | `**Tabla: Opciones de \`attachment\`**`, `**Tabla: Precedencia de validaciones y errores de \`attachment\`**`, filas 2 y 5 | Aplicar propuesta RC-26 de `work/M12-proposals.md`: retirar "uid legado del driver nativo del SO" y reflejar `check_compatibility()`/`plugins[]`. | M16 |
| `docs/tests/attachments-command.md`, `docs/tests/acceptance-matrix.md` | Alta de `UT-RMT-06` y filas AC-181/AC-183/AC-185 | Aplicar propuestas de las secciones 2 y 3 de `work/M12-proposals.md`. | Orquestador / M16 |
| Cobertura de `attachments/engine.py` | Sin cobertura acotada en M12 | Medir cobertura global en M16 con la suite completa tras M15d, como indica el doc de M12. | M16 |

## 4. Fallos abiertos y notas

- Ninguno dentro del ámbito de M12: `tests/test_attachment_plugins.py` en verde (6 tests, 0 skips); el gate no depende de R-01 porque no importa `cli`.
- Fuera del ámbito y por diseño: `mailquery.cli` sigue sin importar en la base (R-01, M10/M13) y los tests legados que usan `cli` o el contrato antiguo quedan rojos hasta M13/M15; no se ejecutó la suite completa en M12.
- **Nota de API (no bloqueante):** el brief menciona `MailqueryError(plugin_code=...)`, pero el constructor de `MailqueryError` en la base no acepta `plugin_code`; el runtime y el registro lo adjuntan como atributo (`_attach_plugin_code`/`_structured`). El test replica esa convención fijando `stream_error.plugin_code = "E_TEST_STREAM"` y comprueba que `_driver_error` lo conserva. Si se quiere uniformar el constructor, es un cambio fuera de M12 (`src/mailquery/errors.py`).
- **AC-188:** `source.location`, `--version` y `mailboxes` no pertenecen al motor de adjuntos; se cubren en M11 y M13. `UT-RMT-06` usa ya el contrato de `uid` prefijado y los campos actuales de los registros de `attachment`.

## 5. Siguiente comando

- Reproducir la puerta en `.worktrees/m12`:
  - `python3 scripts/run-test.py one tests/test_attachment_plugins.py` → `Ran 6 tests`, `OK`
  - `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-3 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`
- Al integrar en la rama de lote, continuar con M13 (`cli.py`/`cli_help.py` y cableado de `attachment`), luego M15d y M16.
