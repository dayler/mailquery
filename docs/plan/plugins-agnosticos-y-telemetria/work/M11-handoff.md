# Handoff M11 — motor de consultas con degradación, `body_html` y `cursors` por driver

**Estado:** M11 completo en su ámbito y puerta de cierre en verde: gate 1 `Ran 30 tests in 0.098s` — `OK`; cobertura acotada de `search_plugins.py` 93.8 %; `verify-milestone.py` `status: PASS`, `functional_status: PASS`, árbol limpio; `search.py` bajó de 3365 a 3124 líneas y `output.py` no creció (1915). Sin archivos fuera del ámbito de escritura. Propuestas en `work/M11-proposals.md`; evidencia en `evidencia/M11.md`.

## 1. Hecho

- `src/mailquery/search_plugins.py` (nuevo, 537 líneas): apertura multi-plugin con degradación parcial (`open_for_command`, `open_for_uids`, `DriverSession`, `PluginUnavailableError`, `DriverFailure`), log `event=plugin_unavailable`, `W_PLUGIN_UNAVAILABLE`, fallo agregado con `errors[]` en orden determinista y `to_payload()`. Contexto por plugin con sink `emit_warning` (`"<code>: <detail>"` saneado; códigos `W_*` inválidos descartados), `log_event`, `PluginNativeIds` y `bind_command` best-effort. Normalización genérica de cuerpo: `body_from_row`, `load_body`, `cached_body`, `body_loader`, `headers_body` (`load_headers()`), `was_read`, `strip_body_quotes`, `build_body_matches`, `LoadedBody`, `HTML_NO_TEXT_WARNING`; `body_html` → texto visible + `hidden_chars` + citas + `W_HTML_NO_TEXT`; `reply_evidence` para cualquier plugin; `source.location`. Cursores: `cursor_entries`, `first_run_warning`, `config_for_drivers`.
- `src/mailquery/search.py` (3124 líneas): `run_search(config, filters, *, registry=None, ...)`, `run_new(config, state_store, *, registry=None, ...)`, `run_show(config, uid, *, driver=None, registry=None, session=None, ...)`, `run_mailboxes(config, *, registry=None, fields=None)` abren con `search_plugins`. `new` emite `cursors: {"<driver>": {"previous", "current"}}`, ventana/lookback por driver, avance solo de sanos, conservación de fallidos, `W_FIRST_RUN` parcial y `--peek` sin guardar. `show` emite `source.location`; `mailboxes` sin `excluded_stores` y sin `[scope]` devuelve `accounts: []` + `W_NO_ACCOUNTS` sin abrir plugins. Dedupe por `dedupe_key`. Retirados `_native_driver`, `_driver_pool`, `_activation_warnings`, `_labels_warnings`, `_store_excluded_warning`, `_store_where`, `_excluded_store_error`, `_INTERNAL_DRIVERS` y el bloque local de cuerpos. Helpers nuevos: `_resolved_scope(config, pool, *, with_mailboxes=True)`, `_include_entries(pool, resolved, refs)`, `_resolve_include_mailboxes(pool, resolved, refs)`, `_config_for_driver(config, driver)`, `_new_threshold`.
- `src/mailquery/output.py` y `tests/test_output.py`: sin cambios; `build_success_envelope` ya agrupa genéricamente los `W_*` de plugin y sanea warnings, y la normalización de cuerpo se extrajo a `search_plugins.py` (D-03). Los 9 tests de `test_output.py` siguen pasando.
- `tests/test_multidriver_degradation.py` (1045 líneas, 30 tests): `UT-MD-14` (.01–.06) y `UT-MD-15` (.01–.04). Importa `search`/`output`/`search_plugins`/registro directamente, nunca `cli`.

## 2. Contrato nuevo para M13 y M15

**Tabla: Cambios de contrato de M11**

| Punto | Antes | Ahora |
|---|---|---|
| `run_search` | `(backend, config, filters, *, drivers=, native=, ...)` | `(config, filters, *, registry=None, ...)` |
| `run_new` | `(backend, config, state_store, *, drivers=, native=, ...)` | `(config, state_store, *, registry=None, ...)` |
| `run_show` | `(backend, config, uid, *, driver=, drivers=, native=, ...)` | `(config, uid, *, driver=None, registry=None, session=None, ...)` |
| `run_mailboxes` | `(backend, config, *, drivers=, native=, fields=)` | `(config, *, registry=None, fields=None)` |
| Salida de `new` | `cursor: {previous, current}` | `cursors: {"<driver>": {"previous", "current"}}` |
| `show --fields source` | `source.emlx_path` | `source.location` |
| `mailboxes` | incluía `excluded_stores` | sin `excluded_stores`; sin `[scope]` ⇒ `accounts: []` + `W_NO_ACCOUNTS` sin abrir plugins |
| Dedupe | `global_message_id` | `dedupe_key` (clave de mensaje; sin clave, único por uid) |
| Helpers de `search.py` | `_resolved_scope(config, backend, excluded, drivers=, native=)`, `_include_entries(backend, ...)`, `_resolve_include_mailboxes(backend, ...)`, `_config_for_driver(config, driver, native)` | `_resolved_scope(config, pool, *, with_mailboxes=True)`, `_include_entries(pool, resolved, refs)`, `_resolve_include_mailboxes(pool, resolved, refs)`, `_config_for_driver(config, driver)` |
| Símbolos retirados de `search.py` | `_native_driver`, `_driver_pool`, `_activation_warnings`, `_labels_warnings`, `_store_excluded_warning`, `_store_where`, `_excluded_store_error`, `_INTERNAL_DRIVERS`, `_LoadedBody` local | No existen; usar `search_plugins` |
| Constantes conservadas | `LABELS_UNAVAILABLE_WARNING`, `NO_ACCOUNTS_WARNING`, `FIRST_RUN_WARNING_TEMPLATE` | Siguen en `search.py` (la última delega en `search_plugins`) |

## 3. Pendientes por archivo y milestone

**Tabla: Migraciones fuera del ámbito de M11**

| Archivo | Punto | Cambio requerido | Milestone |
|---|---|---|---|
| `src/mailquery/cli.py` | Imports de `search` (`_config_for_driver`, `_excluded_store_error`, `_resolved_scope`, `_scope_account_uuid`, `_store_excluded_warning`), llamadas `run_search(backend, ...)`, `run_new(backend, ...)`, `run_show(backend, ...)`, `run_mailboxes(backend, ...)`, `_config_for_driver(config, driver, native)`, `_resolved_scope(..., excluded=, drivers=, native=)`, `ExcludedStoreError`, `source.emlx_path`, `cursor` en `new` | Abrir con `BackendRegistry()`, construir `PluginContext` con sink, consumir `PluginUnavailableError`/`to_payload()` con exit != 0, imprimir `cursors` y `source.location`, retirar `excluded_stores` del JSON y del texto | M13 |
| `src/mailquery/mailboxes_text.py` | Render `--text` con `excluded_stores` | Eliminar el bloque de stores excluidos; usar `warnings` y `accounts` | M13 |
| `src/mailquery/config_cli.py`, `src/mailquery/init_wizard.py` | Import roto de `platform_native_driver` (R-01) | Ya corresponde a M10; mientras siga, `mailquery.cli` no importa | M10/M13 |
| `tests/test_search.py` | `_resolved_scope(config, backend)`, `_resolve_include_mailboxes(backend, ...)`, `search.LABELS_UNAVAILABLE_WARNING`, claves `cursor`/`emlx_path`/`global_message_id` | Migrar a las firmas nuevas y al contrato de salida | M15c |
| `tests/test_multidriver.py`, `test_integration.py`, `test_content_wiring.py`, `test_warnings_integration.py`, `test_fields.py`, `test_mailboxes.py`, `test_mailboxes_cli.py`, `test_group_count.py`, `test_search*.py`, `test_cli.py`, `test_mcp_server.py`, `test_smoke.py`, `test_config.py`, `test_outlook*.py`, `test_apple_mail_plugin.py`, `test_plugins*.py`, `test_state.py`, `test_backends.py`, `test_init_wizard.py` | Usan `cli` o el contrato antiguo (`backend` posicional, `cursor`, `emlx_path`, `excluded_stores`, `global_message_id`, `platform_native_driver`, etc.) | Migrar por lotes tras M13/M10 | M15a–M15e |
| `src/mailquery/attachments/engine.py` y `search.py` en lo relativo a adjuntos | Consume el pool/envío de `search_plugins`; `run_show`/`run_search` ya pasan el backend envuelto | Revisar al abrir `attachment` con `open_for_uids(..., command="attachment")` | M12 |
| `tests/fakes/plugin.py` | Doble con contrato antiguo (`emlx_path`, `excluded_stores`, sin `load_headers`/`body_html`) | Migrar si lo requieren M12–M15; M11 usa un doble local | M12–M15 |
| `docs/prd/*`, `docs/tests/plugin-runtime.md`, `docs/tests/acceptance-matrix.md`, `docs/changes/arquitectura-plugins-agnostica.md` | Documentación y catálogo | Aplicar propuestas de `work/M11-proposals.md` | M16 (catálogo/matriz: orquestador) |

## 4. Fallos abiertos y skips

- Ninguno dentro del ámbito de M11: `tests/test_multidriver_degradation.py` y `tests/test_output.py` en verde (30 tests, 0 skips).
- Fuera del ámbito y por diseño (R-01/D-05): `mailquery.cli` no importa en la base por `config_cli.py`/`init_wizard.py` (M10/M13); los tests legados que importan `cli` o usan firmas/claves antiguas quedan rojos hasta M13/M15. No se ejecutó la suite completa en M11.
- `tests/test_output.py` no se modificó: sus 9 aserciones siguen vigentes y no había aserciones obsoletas (D-03: no crecer archivos legados).

## 5. Siguiente comando

- Reproducir la puerta en `.worktrees/m11`:
  - `python3 scripts/run-test.py one tests/test_multidriver_degradation.py tests/test_output.py` → `Ran 30 tests`, `OK`
  - `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m11-cov.log --include="src/mailquery/search_plugins.py" -- tests/test_multidriver_degradation.py tests/test_output.py` → 93.8 %
  - `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-3 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`
- Al integrar en la rama de lote, ejecutar M13 (`cli.py`/`mailboxes_text.py`) y después M15b–M15c para los tests legados.
