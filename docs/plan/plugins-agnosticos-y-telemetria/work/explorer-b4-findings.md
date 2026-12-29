# Hallazgos pre-oleada del lote 4 (explorer-b4)

- **Rol:** explorer de solo lectura. Sin cambios en código/tests; sin suites ni cobertura (**suite: not run; cobertura: not run**).
- **Rama/punta inspeccionada:** `feature/plugins-agnosticos-y-telemetria-batch-4` @ `956e327` (el brief citaba `e5dca98`; `956e327` es un commit docs encima de `e5dca98`: «add explorer-b4 pre-wave brief»). El código es el mismo; todos los rangos se reubicaron sobre `956e327`.
- **Estado base relevante (R-01):** `mailquery.cli` no importa hoy. `cli.py` importa de `search` símbolos ya retirados (`_excluded_store_error`, `_store_excluded_warning`), llama con firmas obsoletas (`_config_for_driver` con 3 args, `_resolved_scope` con `native=`, `BackendRegistry().versions(platform=...)`) y los tests legados con contrato antiguo o que importan `cli` quedan rojos hasta M13/M15. Detalle por punto en cada sección.

## Transversal

**Tabla: Conteos NO-CRECEN y tope (wc -l real en 956e327)**

| Fichero | Líneas actuales | Tope del brief | Estado |
|---|---:|---:|---|
| `src/mailquery/cli.py` | 3269 | ≤ 3269 | En el tope exacto; no puede crecer |
| `src/mailquery/search.py` | 3124 | ≤ 3124 | En el tope exacto |
| `src/mailquery/output.py` | 1915 | ≤ 1915 | En el tope exacto |
| `src/mailquery/attachments/engine.py` | 975 | ≤ 975 | En el tope exacto |
| `src/mailquery/plugins/api.py` | 318 | ≤ 876 | Muy por debajo; el brief lo daba como 876 (cambió tras M02) |
| `tests/test_cli.py` | 4536 | ≤ 4536 | En el tope exacto |
| `tests/test_plugins.py` | 1802 | ≤ 1802 | En el tope exacto |
| `tests/test_packaging.py` | 1004 | ≤ 1004 | En el tope exacto |

**Tabla: IDs UT activos y siguientes libres por área**

| Área | Máx. activo en `tests/` | Máx. activo en `docs/tests/` | Retirados que afectan | Siguiente libre | Confirmación |
|---|---:|---:|---|---:|---|
| UT-CLI | 27 | 27 (headings 04–05, 08–16, 18–27) | 01, 02, 03, 06, 07 | **UT-CLI-28** | Libre: sin heading ni método; solo aparece como sustituto futuro en `acceptance-matrix.md` y `retired.md` L24 |
| UT-DR | 09 en `tests/test_doctor.py`; UT-DR-10 en `tests/test_outlook.py` L1207–1289 | 10 (headings 01–10) | ninguno | **UT-DR-11** | Libre: sin heading ni método; referenciado como pendiente en `acceptance-matrix.md` |
| UT-CFG | 12 | 12 (headings 01–12) | ninguno | **UT-CFG-13** | Libre. `UT-CFG-12` ocupado en `tests/test_config_cli_unit.py` (L1, 141, 181, 288, 373, 479) |
| UT-MD | 15 | 15 (headings 01–15) | ninguno | **UT-MD-16** | Libre |
| UT-RMT | 6 | 6 (headings 01–06) | ninguno | **UT-RMT-07** | Libre |
| UT-ATT | 12 | 12 (headings 01–12) | ninguno | **UT-ATT-13** | Libre |
| UT-PL | 11 | 11 (headings 01–11) | ninguno (UT-PL-08 está activo) | **UT-PL-12** | Libre |
| UT-LOG | 6 | 6 (headings 01–06) | ninguno | **UT-LOG-07** | Libre; UT-LOG-03 activo (.01–.04) |
| UT-ST | 9 | 9 (headings 01, 02, 04, 05, 07, 08, 09) | UT-ST-02.03–.05/.07, UT-ST-03, UT-ST-04.02, UT-ST-06 | **UT-ST-10** | Libre |
| UT-BE | 05 | 05 (headings 02–05) | UT-BE-01 completo | **UT-BE-06** | Libre; M16 lo propone para `tests/test_architecture.py` |
| UT-MCP | 27 | 27 (headings 01–27) | ninguno | **UT-MCP-28** | Libre; M14a no propone IDs nuevos |

**Tabla: Skips D-11 reales en `tests/test_packaging.py` (lectura de código, sin ejecutar)**

| Elemento | Líneas reales en 956e327 | Cita del brief | Observación |
|---|---:|---|---|
| Guard `try: from mailquery import cli / except ImportError: cli = None` | L31–34 | L31–34 | Coincide exactamente |
| `@unittest.skipIf(cli is None, ...)` sobre `test_doc_17_03_no_six_command_wording` | L393 | L393 | Coincide exactamente |
| `@unittest.skipIf(cli is None, ...)` sobre `test_doc_28_01_search_help_documents_the_flag` | L833 | L833 | Coincide exactamente |
| `self.skipTest(...)` condicionales de `test_pkg_01_02` (metadata editable ausente / worktree) | L177–180 y L181–185 (cuerpo L158–186) | — | No es D-11; solo salta si la metadata instalada no cuadra |
| `test_tc_06_02` (L132–142) y `test_pkg_02_01` (L197–206) | sin guard de worktree | — | M16 añade el guard de versión de worktree; hoy no saltan por ese motivo |
| `test_pkg_02_03` (L208–221) | formato antiguo `backend {backend}` | — | Depende de `version_line_regex` (`tests/test_smoke.py` L48–59), que también codifica `backend`; habrá que actualizarlo en M14b/M16 |

- **Skips que produce hoy `test_packaging.py` leyendo el código:** exactamente **2** skips, DOC-17.03 (L393) y DOC-28.01 (L833), porque `cli` no importa en la base (R-01) y el guard D-11 lo deja en `None`. Coincide con `BITACORA.md` (D-11: «38 OK, skipped=2, PKG-01.02 SÍ corrió»). No hay `skipIf`/`skipTest` incondicionales; los condicionales de `test_pkg_01_02` pueden saltar en un worktree si la metadata difiere de `pyproject.toml` (L181–185).
- **No tocar en M13/M16:** el guard D-11 y los dos `skipIf` se retiran en M13 al arreglar los imports de `cli.py`; M16 actualiza `test_packaging.py` (worktree/versión y formato de `--version`).

## M13 (prioritario)

**Tabla: Puntos de entrada en `src/mailquery/cli.py` (reubicados en 956e327)**

| Símbolo | Línea | Nota |
|---|---:|---|
| `main` | 703 | Params `mail_root`/`accounts_db` en L707–708 |
| `_main` | 729 | Params `mail_root`/`accounts_db` en L733–734; `native_driver`/`backend` legado |
| `_version_line` | 274 | Formato `backend ...`; usa `sys.platform` en L278, 281, 289 |
| `build_parser` | 309 | Texto de ayuda de `<uid>` legado en L668–669 |
| `_native_driver_name` | 879 | Auxiliar del selector nativo (se retira) |
| `_platform_override` | 1311 | Se retira (L1311–1313) |
| `_make_backend` | 1316 | Firma con `mail_root`/`accounts_db`/`backend` |
| `_open_drivers` | 1384 | Apertura nativa a retirar |
| `_run_mcp` | 1459 | — |
| `_run_command` | 1498 | Incluye `event=start` en L1597–1606 |
| `_run_attachment` | 1974 | Llamadas obsoletas en L1999–2013 |
| `_run_doctor` | 2225 | Extraer a `cli_doctor.py`; bloque doctor en L2225–3117 |
| `_doctor_totals` | 2374 | — |
| `_report_error` | 3118 | Sobres planos; `_log_error` en L3133 |
| Auxiliares doctor | 2607–3117 | `_collect_doctor_checks` 2607, `_collect_plugin_sections` 2739, `_plugin_checks` 2768, `_record_driver_check` 2959, `_record_config_check` 3002 |

**Tabla: Comprobaciones citadas por M13 frente al código real**

| Cita del brief | Estado real en 956e327 | Resultado |
|---|---|---|
| `windows = sys.platform == "win32"` en `cli.py:2632` | Exactamente en `cli.py:2632` (dentro de `_collect_doctor_checks`) | Sin deriva |
| Campo `("backend", native_name or "-")` en `event=start` (`cli.py:1597–1606`) | `log_event(...)` del `event=start` en L1597–1606; campo en L1602 | Sin deriva |
| `--version` sin `backend` ni filtro por SO | `_version_line` (L274–295) emite `backend` y llama `BackendRegistry().versions(platform=sys.platform)` (L289) | Pendiente; además `versions()` (registry.py L169–174) ya no acepta `platform`: hoy L289 fallaría |
| `_platform.py` como sustituta de `sys.platform == "win32"` | `is_windows()` en `_platform.py:39–42` (existe también `supports_posix_permissions()` L45–47) | Primitiva disponible |
| `cli_help.py`: `backend`, `--version`, ejemplos sin `<driver>:`, `uid` legado | 234 líneas. No menciona `--version`; `backend` solo en frases neutras L207 y L231 («opens no mail backend»); ejemplos L113–115 ya llevan prefijo `apple_mail:` (no `<driver>:`); sin menciones a `uid` legado ni backend nativo | El texto legado real de `<uid>` está en `cli.py` L668–669 y en `tests/help_expectations.py` L8, no en `cli_help.py` |
| Parche `mailquery.cli.default_accounts_db_path` en `tests/mocks/__init__.py` | L90–91; el target legado es L91 | Limpiar L91 (L90 es del plugin Apple Mail) |
| `tests/help_expectations.py` | Existe, 36 líneas; `ATTACHMENT_HELP_EXPECTED` L5–36, texto legado en L8 y ejemplos L19–21; lo importa `tests/test_cli.py:65` | Actualizar |
| `tests/test_doctor.py` y `tests/test_cli_unified.py` | `test_doctor.py`: 905 líneas; `test_cli_unified.py`: no existe | Mayor UT-DR activo en `test_doctor.py`: UT-DR-09 (UT-DR-10 está en `test_outlook.py` L1207–1289) |
| `PluginContext` completo | Definido en `plugins/api.py:207–228`: `home`, `tmp_dir` (obligatorios), `driver=""`, `native_ids=None`, `short_id`, `emit_warning`, `log_event`, `abort_on_timeout` | Todos los campos que pide el brief existen |

**Tabla: Bloque de imports de `search` en `cli.py` (L95–110) y uso real**

| Símbolo | Línea import | Uso en `cli.py` | Estado en `search.py` |
|---|---:|---|---|
| `MAILBOX_FIELDS` | 96 | L139 | Existe (`search.py` L131) |
| `SEARCH_ROW_FIELDS` | 97 | L134 | Existe (L74) |
| `SHOW_FIELDS` | 98 | L135 | Existe (L105) |
| `Filters` | 99 | L1729, 2154, 2169 | Existe |
| `_config_for_driver` | 100 | L1999 y L2870 con **3 args** | Existe (L2448) pero con firma `(config, driver)` de 2 args: llamadas obsoletas |
| `_excluded_store_error` | 101 | L2010 | **No existe** en `search.py`: rompe el import de `cli` |
| `_resolved_scope` | 102 | L2001–2003 con `(target_config, wrapped, excluded, native=driver, with_mailboxes=False)` | Existe (L1402) con firma `(config, pool, *, with_mailboxes=True)`: llamada obsoleta |
| `_scope_account_uuid` | 103 | L2004 | Existe (L1425) |
| `_store_excluded_warning` | 104 | L3098 | **No existe** en `search.py`: rompe el import de `cli` |
| `parse_relative_time` | 105 | L2126, 2127, 2165, 2168 | Existe (L288) |
| `run_mailboxes` | 106 | L1753 | Existe (L1216) |
| `run_new` | 107 | L1774 | Existe (L778) |
| `run_search` | 108 | L1755 | Existe (L515) |
| `run_show` | 109 | L1227 | Existe (L1025) |

- Además `cli.py:1168` hace un import local de `SHOW_BODY_TOTAL_CHARS`; `cli.py:30–32` importa `backend_class, get_backend` del shim `mailquery.backends`, y `ExcludedStoreError, MessageNotFound` de `backends.base`.

**Tabla: API de `src/mailquery/search_plugins.py`**

| Elemento | Línea | Detalle |
|---|---:|---|
| `PluginUnavailableError` | 62 | Clase de error; expuesta en `__all__` |
| `PluginUnavailableError.to_payload(command)` | 80 | Método de instancia; **no** hay `to_payload` a nivel de módulo |
| `open_for_command` | 254 | Exportada |
| `open_for_uids` | 272–279 | Firma: `open_for_uids(config, registry, drivers, *, command="show", home=None) -> DriverSession` |
| `body_from_row` | 338 | Exportada |
| `__all__` | 516–536 | Incluye `PluginUnavailableError`, `body_from_row`, `open_for_command`, `open_for_uids` (no `to_payload`) |

**Tabla: Shims D-06 y consumidores de `backends`/`ExcludedStoreError`**

| Elemento | Ubicación | Estado |
|---|---|---|
| `ExcludedStoreError` | `src/mailquery/backends/base.py:25–33` | Presente (shim a retirar en M13) |
| `src/mailquery/backends/__init__.py` | Existe | Shim de `backend_class`/`get_backend` que lanzan `RuntimeError`; a eliminar en M13 |
| `src/mailquery/backends/base.py:272` | Docstring de `find_message` menciona `ExcludedStoreError` | Revisar al retirar el shim |
| Consumidores de `ExcludedStoreError` | `src/mailquery/cli.py:31, 2009`; `tests/test_plugins_v1.py:23, 310`; `tests/test_outlook.py:2640, 2645` | Cli y tests legados |
| Imports de `mailquery.backends` en `src/` | `cli.py:30–32` (shim, base, registry); `search.py:30–31, 53` (base, registry); `search_plugins.py:30`; `config.py:109–110`; `config_schema.py:25, 247`; `config_cli.py:20`; `init_wizard.py:22`; `plugins/__init__.py:58` | Solo `cli.py` usa el shim de selección; el resto usa `base`/`registry` |
| Imports legados en tests | `test_integration.py:34, 35, 1369, 1386, 1487, 1596, 1636, 1667`; `test_content_wiring.py:30`; `test_doctor.py:27–28`; `test_search.py:36, 2205`; `test_multidriver.py:32`; `test_group_count.py:31`; `test_logging.py:388`; `test_plugins.py:31–32`; `test_packaging.py:26`; `test_config_reorg.py:14`; `test_config_writer.py:22`; `test_warnings_integration.py:27`; `test_multidriver_degradation.py:24` | Varios apuntan a `mailquery.backends.apple_mail`/`outlook`, módulos que ya no existen |

**Tabla: Discrepancias principales de M13**

| # | Discrepancia | Evidencia |
|---:|---|---|
| 1 | `cli.py` sigue importando dos símbolos retirados de `search` y usando firmas viejas; no importa hoy | `cli.py:101,104` (`_excluded_store_error`, `_store_excluded_warning` ausentes en `search.py`); `cli.py:1999,2870` vs `search.py:2448`; `cli.py:2001–2003` vs `search.py:1402`; `cli.py:289` vs `registry.py:169` |
| 2 | El texto de `uid` legado que M13 atribuye a `cli_help.py` está en `cli.py` y `tests/help_expectations.py` | `cli.py:668–669`; `tests/help_expectations.py:8`; `cli_help.py` no menciona `--version` ni `uid` legado |
| 3 | `test_doctor.py` importa `mailquery.backends.apple_mail`, módulo inexistente; UT-DR-10 no vive en `test_doctor.py` | `tests/test_doctor.py:27–28`; `tests/test_outlook.py:1207–1289`; `test_doctor.py` llega a UT-DR-09 |
| 4 | `plugins/api.py` tiene 318 líneas, no 876 | `wc -l src/mailquery/plugins/api.py` |
| 5 | La punta real de la rama es `956e327`, no `e5dca98` (commit docs encima) | `git rev-parse HEAD` |
| 6 | Los rangos `cli.py:2632` y `cli.py:1597–1606` **sí** coinciden; el guard/skipIf de `test_packaging.py` (L31–34, L393, L833) también | ver tablas anteriores |

## M14a / M14b

### M14a — `mcp_server.py` y tests MCP

**Tabla: Puntos de entrada de M14a en `src/mailquery/mcp_server.py` (637 líneas)**

| Elemento | Línea | Nota |
|---|---:|---|
| `SubprocessToolRunner` | 98 | `sys.platform == "win32"` en L114 (creationflags) |
| `_check_argv_length` | 390 | `sys.platform == "win32"` en L393; `_MAX_WINDOWS_COMMAND_LINE` en L72 |
| `_arg_max` | 418 | Ya existe en `mcp_server.py`; candidato a delegar en `_platform` |
| `_usage` | 426 | Construye `MailqueryError("E_USAGE", ...)` |
| `_tools_call` | 500–547 | Errores de validación → `_error_result`; errores del hijo → texto del hijo |
| `_internal_result` | 563 | `E_INTERNAL` |
| `_error_result` | 569–574 | Usa `error.to_payload(tool)` y `dumps_json`; `errors.py:114–145` ya construye el sobre plano, `to_payload` en `errors.py:186–194` |
| `_rpc_error` | 581 | Error JSON-RPC `{-326xx}` (protocolo, no sobre plano) |

- **`E_OUTLOOK_NOT_RUNNING`:** no aparece en `mcp_server.py`. Sí en `tests/test_platform_errors.py:223` (rechazo), `tests/test_doctor.py:267`, `tests/test_smoke.py:1222` (nombre de caso) y `src/mailquery/data/SKILL.md:36, 457`. `E_CLIENT_NOT_RUNNING` ya existe (`errors.py:58`, `plugins/runtime.py:44, 119`).
- **Tests y IDs:** existen `tests/test_mcp_server.py` (1979 líneas, tope 1979), `tests/test_mcp_matches.py` (302), `tests/test_mcp_max_bytes.py` (364) y `tests/test_mcp_text_any.py` (316). UT-MCP máximo activo: 27 (docs y tests) ⇒ siguiente libre UT-MCP-28; M14a no propone IDs nuevos.
- **Desajuste de contrato en tests:** `tests/test_mcp_server.py:30` importa `cli as cli_mod` (rojo hoy por R-01). Los cuatro módulos MCP aún esperan el sobre anidado `payload["error"]["code"]`: `test_mcp_server.py` 33 ocurrencias, `test_mcp_matches.py` 3, `test_mcp_max_bytes.py` 2, `test_mcp_text_any.py` 3. `mcp_server._error_result` ya emite el sobre plano; hay que sincronizar esas aserciones.
- **Primitivas `_platform` disponibles:** `subprocess_window_kwargs()` L258, `command_line_length()` L183 y `command_line_fits()` L205.

### M14b — integración, contenido, harness y humo

**Tabla: Ficheros de M14b, tamaños y puntos de entrada citados**

| Fichero | Líneas | Tope | Punto citado | Estado real |
|---|---:|---:|---|---|
| `tests/test_integration.py` | 2927 | ≤ 2927 | — | En tope; imports legados en L34–35, 1369, 1386, 1487, 1596, 1636, 1667 |
| `tests/test_content_wiring.py` | 2173 | ≤ 2173 | — | En tope; import legado en L30 (`get_backend, outlook_com`) |
| `tests/test_include_mailbox_policy.py` | 337 | — | — | Existe |
| `tests/test_harness_install.py` | 265 | — | L222 | Exacto: `payload["error"]["code"]` en L222 |
| `tests/test_smoke.py` | 1317 | ≤ 1317 | L354, L420, L1028, L1297 | Exactos: `source.emlx_path` L354; `excluded_stores` L420; `["source"]["emlx_path"]` L1028; `payload["error"]["code"]` L1297 |
| `tests/fixtures/*` | — | — | — | Existe el directorio de fixtures |

- **IDs que propone:** ninguno nuevo; sincroniza aserciones existentes. Siguientes libres de áreas tocadas: UT-CW/TC/SMOKE no requieren altas.
- **Hallazgo adicional:** `version_line_regex` en `tests/test_smoke.py:48–59` sigue codificando `backend {backend}`; debe actualizarse al nuevo `--version` (M14b/M16) o `test_pkg_02_03` fallará. El nombre `test_smoke_mcp_05` (L1222) menciona `E_OUTLOOK_NOT_RUNNING` solo en docstring. `test_integration.py` y `test_content_wiring.py` importan módulos/harness retirados (`backends.apple_mail`, `outlook`, `get_backend`, `outlook_com`), no solo aserciones de contrato.

## M15a–M15e

Todos los destinos son **ficheros existentes** (no hay ficheros nuevos de test en M15a–M15e). Los conteos «sin crecer» coinciden exactamente con el tope actual. La tabla de patrones legados es orientativa (regex amplia: `mail_root=|accounts_db=|_platform_override`; `["error"]["code"]`; `excluded_stores|emlx_path`; imports/símbolos retirados).

**Tabla: Ficheros y conteos de M15a–M15e**

| Brief | Fichero | Líneas | Tope / estado | Patrones legados (params / error anidado / excluded+emlx / imports viejos) |
|---|---|---:|---|---|
| M15a | `tests/test_outlook.py` | 7769 | ≤ 7769 | 1 / 14 / 27 / 4 |
| M15a | `tests/test_plugins.py` | 1802 | ≤ 1802 | 4 / 14 / 2 / 3 |
| M15a | `tests/test_backends.py` | 901 | — | 8 / 0 / 3 / 10 |
| M15a | `tests/test_body_sources.py` | 998 | — | 2 / 0 / 0 / 4 |
| M15a | `tests/test_uid.py` | 433 | — | 15 / 4 / 0 / 8 |
| M15b | `tests/test_config.py` | 1699 | ≤ 1699 | 6 / 2 / 3 / 7 |
| M15b | `tests/test_config_cli.py` | 435 | — | 2 / 1 / 0 / 0 |
| M15b | `tests/test_mailboxes_cli.py` | 230 | — | 2 / 1 / 2 / 0 |
| M15b | `tests/test_init_wizard.py` | 724 | — | 4 / 0 / 1 / 0 |
| M15b | `tests/test_fields.py` | 1483 | ≤ 1483 | 3 / 3 / 0 / 5 |
| M15b | `tests/test_mailboxes.py` | 586 | — | 3 / 2 / 2 / 4 |
| M15c | `tests/test_search.py` | 3876 | ≤ 3876 | 8 / 5 / 7 / 8 |
| M15c | `tests/test_group_count.py` | 1830 | ≤ 1830 | 2 / 6 / 0 / 2 |
| M15c | `tests/test_multidriver.py` | 1596 | ≤ 1596 | 4 / 7 / 4 / 3 |
| M15c | `tests/test_search_matches.py` | 755 | — | 3 / 1 / 0 / 4 |
| M15c | `tests/test_show_native_id.py` | 306 | — | 5 / 3 / 0 / 0 |
| M15c | `tests/test_search_cursor.py` | 581 | — | 0 / 6 / 0 / 0 |
| M15c | `tests/test_search_limits.py` | 266 | — | 0 / 3 / 0 / 0 |
| M15c | `tests/test_search_text_any.py` | 487 | — | 1 / 0 / 0 / 4 |
| M15d | `tests/test_attachments.py` | 2130 | ≤ 2130 | 0 / 0 / 0 / 2 |
| M15d | `tests/test_remote_attachments.py` | 988 | — | 2 / 2 / 0 / 3 |
| M15d | `tests/test_warnings_search.py` | 560 | — | 0 / 1 / 0 / 1 |
| M15d | `tests/test_warnings_integration.py` | 763 | — | 0 / 0 / 3 / 0 |
| M15e | `tests/test_cli.py` | 4536 | ≤ 4536 | 21 / 23 / 1 / 4 |
| M15e | `tests/test_logging.py` | 919 | — | 15 / 0 / 0 / 1 |
| M15e | `tests/test_state.py` | 1176 | ≤ 1176 | 1 / 0 / 0 / 6 |

- **IDs que proponen:** M15a, M15b, M15c y M15d no proponen IDs nuevos (migración mecánica). M15e añade/actualiza la aserción `UT-LOG-03` (caso `.02`) en `tests/test_logging.py`: hoy `test_ut_log_03_02_start_line_names_command_and_backend` está en `tests/test_logging.py:153–167` y exige `backend=...`; el catálogo (`docs/tests/log-output.md:22–32`) mantiene `.02` como `event=start command=… backend=apple_mail` (L31) y `.04` «`event=end`» vive en `tests/test_cli.py` (docstring de `test_logging.py:5`). No se propone ID de grupo nuevo; el siguiente libre de UT-LOG es UT-LOG-07.

## M16

**Tabla: Versión y test AST**

| Elemento | Estado en 956e327 | Debe quedar en M16 |
|---|---|---|
| `src/mailquery/__init__.py` | `__version__ = "3.0.0a8"` en L11; `__all__` L13 | `"3.0.0a9"` |
| Docstring de `__init__.py` | L1–8 específico de Apple Mail (`Envelope Index`, `.emlx`, `~/.mailquery`) | Docstring neutro agnóstico |
| Test AST `tests/test_architecture.py` | No existe | Créalo (grupo `UT-BE-06`, ≤ 1.050 líneas) |
| `UT-BE-06` en catálogo | Libre (UT-BE activo máx. 05; UT-BE-01 retirado) | Alta propuesta en `state-backends.md`/`acceptance-matrix.md` |

**Tabla: `docs/prd/12.11-attachment.md` y PRD de versión**

| Elemento | Línea | Contenido/observación |
|---|---:|---|
| `### 12.11 \`attachment\`` | 6 | Heading de la sección (archivo de 58 líneas) |
| `**Tabla: Opciones de \`attachment\`**` | 14 | Fila `<uid>` en L18 con «uid legado del driver nativo del SO» |
| `**Tabla: Precedencia de validaciones y errores de \`attachment\`**` | 27 | Fila 2 en L32; fila 5 en L35 (menciona `parse_native_id` y capacidades) |
| `docs/prd/12.09-version.md` | 12, 15, 18, 25, 36–37 | Aún documenta `backend <backend>` y filtro por SO; conciliación en lote 5 (fuera de M16) |

**Tabla: Rangos de `docs/changes/arquitectura-plugins-agnostica.md` (461 líneas)**

| Referencia del brief | Real en 956e327 | Estado |
|---|---|---|
| `RF-112` 65–78; `RF-114` 92–107; `RF-116` 122–146; `RF-117` 147–159 | Comienzan en L65, 92, 122 y 147 | Coincide |
| `RNF-23` 180–191 | L180 | Coincide |
| RF-84 (`### Cambios en elementos existentes del PRD`, 306–310) | Sección en L299; viñeta `RF-84, RF-104, RF-105, RF-106` en L307 | Desfase de 1 línea (306→307) |
| `### Elementos que se eliminan` / `### Riesgos` 314–329 | L314–324 y L325–328 | Coincide |
| AC-179…AC-190 (332–355) | AC-179 L332, AC-180 L334, AC-183 L340, AC-184 L342, AC-186 L346, AC-188 L350, AC-189 L352, AC-190 L354 | Coincide |
| `## Documentos consumidores` y CL-06/CL-10/CL-11 (429–457) | Heading en L426; 12 viñetas en L428–439; CL-06 L452; CL-10 L456; CL-11 L457 | Empieza 2 líneas antes (426) y termina en 457 |
| `## Checklist de conciliación` | L441; CL-01…CL-11 en L447–457 | Coincide |

**Tabla: Documentos consumidores y scripts (M16)**

| Documento | Líneas | Observación |
|---|---:|---|
| `docs/INTERFACES.md` | 3042 | Existe |
| `README.md` | 1586 | Existe |
| `README.es.md` | 1618 | Existe (contenido equivalente al inglés) |
| `skills/mailquery/SKILL.md` | 505 | Existe |
| `src/mailquery/data/SKILL.md` | 505 | Existe (copia byte a byte) |
| `docs/config.example.toml` | 149 | Existe |
| `src/mailquery/data/config.example.toml` | 149 | Existe (copia byte a byte) |
| `docs/recipes/01-new-mail-digest.md` | 277 | Existe |
| `docs/recipes/02-search-invoices.md` | 344 | Existe |
| `docs/security/threat-model.md` | 340 | Existe |
| `scripts/install.ps1` | 394 | Comprueba `-v` en L375–382 (condición `-notmatch "backend outlook"` en L378); menciones en L21, L253, L360 |

- **Tests de docs/empaquetado/scripts de M16 (existentes):** `tests/test_packaging.py` 1004 (tope), `tests/test_install_scripts.py` 634, `tests/test_harness_docs.py` 215, `tests/test_readonly.py` 400, `tests/test_warnings_docs.py` 146, `tests/test_docs_paginacion_config.py` 259.
- **DOC-01…DOC-32:** la lista de consumidores de la especificación tiene 12 viñetas (L428–439). Los grupos DOC viven en `docs/tests/`: `docs/tests/docs-packaging.md` tiene 30 headings DOC-01…DOC-13 y DOC-16…DOC-32; DOC-14 y DOC-15 están en `docs/tests/docs-structure.md:3` y `:24` (`Documentos consumidores` de la especificación no numera DOC-01…DOC-32).
- **Riesgo para M16:** `test_pkg_02_03` (`tests/test_packaging.py:208–221`) y `version_line_regex` (`tests/test_smoke.py:48–59`) todavía esperan `backend`; si M14b no actualiza `version_line_regex`, M16 heredará el fallo. `test_tc_06_02` y `test_pkg_02_01` necesitan el guard de worktree que indica el brief; `test_pkg_01_02` ya lo tiene (L181–185).
- **Suite/cobertura:** no ejecutadas por este explorer; la línea base de fallos/skips de la punta `956e327` queda documentada en `BITACORA.md` (D-11: `test_packaging.py`, 38 OK, skipped=2) y los tests legados rojos por R-01 hasta M13/M15.

## Nota de cierre

- Sin escrituras fuera de `work/explorer-b4-findings.md`. Sin cambios en código, tests ni otros docs.
- Discrepancias más relevantes para el orquestador: (1) `cli.py` no importa hoy por símbolos retirados/firmas viejas (M13); (2) texto de `uid` legado está en `cli.py`/`tests/help_expectations.py`, no en `cli_help.py`; (3) `test_doctor.py` importa `mailquery.backends.apple_mail` (inexistente) y UT-DR-10 vive en `test_outlook.py`; (4) M14a/M14b/M15e: tests con sobre `error` anidado y `version_line_regex` con `backend`; (5) punta real `956e327` vs `e5dca98` del brief.
