# Brief explorer-b4 — chequeos pre-oleada del lote 4 (M13–M16)

- **Rol:** explorer de SOLO LECTURA sobre código/tests. No implementas, no corres suites/cobertura, no merge/push, no tablero. Escribes ÚNICAMENTE tu fichero de hallazgos `work/explorer-b4-findings.md`.
- **Workdir:** `/Users/dayler/dev/github/mailquery/.worktrees/batch-4` (rama `feature/plugins-agnosticos-y-telemetria-batch-4`, punta `e5dca98`). NUNCA prefijar `cd`; usa el parámetro `workdir` de bash.
- **Log dir:** `/tmp/mplan-plugins-agnosticos-y-telemetria` (solo salida larga; no corres suites).
- **Retorno:** mensaje final ≤60 líneas (índice). El detalle va a `work/explorer-b4-findings.md`. Español en chat/hallazgos.

## Lectura obligatoria (completa)
1. `docs/plan/plugins-agnosticos-y-telemetria/REGLAS.md` (63 l.).
2. Este brief.
3. Los briefs de milestone del lote 4, COMPLETOS (cada uno ≤300 l.; si excede, lee por rangos ≤200): `M13-cli-doctor-version.md`, `M14a-mcp-server.md`, `M14b-integration-smoke-tests.md`, `M15a-legacy-tests-backends-outlook.md`, `M15b-legacy-tests-config-mailboxes.md`, `M15c-legacy-tests-search.md`, `M15d-legacy-tests-attachments-warnings.md`, `M15e-legacy-tests-cli-logging-state.md`, `M16-ast-version-docs-uc1.md`.
Los briefs se escribieron en la base `3b5b5f2`; tras M01–M12 el código cambió. Tu trabajo es REUBICAR por nombre/heading los puntos de entrada y rangos citados, confirmar IDs libres y la línea base, y reportar discrepancias. NO reescribas los briefs (eso lo hace el orquestador).

## Checklist (vuelca resultados a findings.md, agrupado por milestone)

### Transversal
- Conteos de líneas actuales (wc -l) de los ficheros NO-CRECEN y confirmar tope: `src/mailquery/cli.py` (≤3269), `search.py` (≤3124), `output.py` (≤1915), `attachments/engine.py` (≤975), `plugins/api.py` (≤876), `tests/test_cli.py` (≤4536), `tests/test_plugins.py` (≤1802), `tests/test_packaging.py` (≤1004). Reporta el conteo real de cada uno.
- IDs de test libres por área: consulta `docs/tests/TEST-CATALOG.md` y `docs/tests/retired.md` y el mayor ID activo en cada área relevante (UT-CLI, UT-DR, UT-CFG, UT-MD, UT-RMT, UT-ATT, UT-PL, UT-LOG, UT-ST). Confirma específicamente si `UT-CLI-28`, `UT-DR-11` y `UT-CFG-13` están libres (nota: `UT-CFG-12` ya está ocupado en `tests/test_config_cli_unit.py`; M17 debe usar `UT-CFG-13`). Lista el siguiente ID libre por área.
- Línea base de suite en la punta `e5dca98`: NO corras la suite. Reporta los skips/fallos conocidos documentados: guarda D-11 en `tests/test_packaging.py` (localiza las líneas reales del guard de import y de los `skipIf`; el brief M13/M16 citaba L31–34 y L393/L833, reubica). Confirma cuántos skips produce hoy `test_packaging.py` leyendo el código (no ejecutando).

### M13 (prioritario — primer milestone)
- Reubica en `src/mailquery/cli.py` por nombre: `main`, `_run_mcp`, `_run_command`, `_run_attachment`, `_run_doctor`, `_doctor_totals`, `_report_error`. Da línea actual de cada uno.
- Verifica los rangos obsoletos del brief: comprobación `windows = sys.platform == "win32"` (citaba `cli.py:2632`) y campo `("backend", ...)` en `event=start` (citaba `cli.py:1597–1606`). Da líneas reales o indica si ya no existen.
- ¿`cli.py` sigue importando símbolos de `search` (p.ej. `MAILBOX_FIELDS`, `SEARCH_ROW_FIELDS`, `SHOW_FIELDS`, `Filters`, `_config_for_driver`, `_excluded_store_error`, `_resolved_scope`, `_scope_account_uuid`, `_store_excluded_warning`, `parse_relative_time`, `run_*`)? Lista el bloque de imports actual (líneas) y qué símbolos de `search` usa. Indica si `search_plugins.py` expone `open_for_command`/`open_for_uids`/`body_from_row`/`to_payload`/`PluginUnavailableError` (da líneas) y la firma de `open_for_uids`.
- Localiza los shims D-06: `ExcludedStoreError` en `src/mailquery/backends/base.py` (línea) y existencia de `src/mailquery/backends/__init__.py`. ¿Qué otros módulos importan aún `backends` o `ExcludedStoreError`? (grep acotado).
- `src/mailquery/cli_help.py`: menciones a `backend`, `--version`, ejemplos sin `<driver>:`, `uid` legado (líneas).
- `tests/mocks/__init__.py`: parche `mailquery.cli.default_accounts_db_path` (línea). `tests/help_expectations.py`: existencia y tamaño.
- `src/mailquery/_platform.py`: primitiva disponible para sustituir `sys.platform == "win32"` (nombre/línea).
- `tests/test_doctor.py` y `tests/test_cli_unified.py`: ¿existe este último? Tamaños actuales; mayor ID UT-DR activo en `test_doctor.py`.
- `PluginContext`: campos que exige hoy (grep en `plugins/api.py` o donde se defina) para confirmar el ctor completo que pide el brief.

### M14a / M14b (ligero)
- M14a: puntos de entrada en `src/mailquery/mcp_server.py` que cita el brief (reubica por nombre); IDs libres que propone; ¿existe `tests/test_mcp_server.py` o similar? tamaño.
- M14b: ficheros de tests de integración/humo que cita el brief; ¿existen ya? IDs libres.

### M15a–M15e (ligero)
- Por cada brief M15x: lista los ficheros de test legados que migra y su conteo de líneas actual; confirma el destino (fichero nuevo o existente) y los IDs que propone. Nota especial M15d: `tests/test_attachments.py` y `tests/test_remote_attachments.py` (tamaños). M15e: `test_cli.py`, `test_logging.py`, `test_state.py` (tamaños; `test_cli.py` NO-CRECEN 4536).

### M16 (ligero)
- Localiza `__version__` (valor actual, fichero/línea; debe ser `3.0.0a8` antes de M16).
- `docs/prd/12*.md` (PRD 12.11): heading/líneas relevantes que cita el brief.
- Test AST que cita el brief (nombre/fichero si existe).
- Lista de documentos consumidores DOC-01…DOC-32 que cita el brief (solo confirma que el rango/lista existe; no los leas enteros).

## Restricciones
- Solo lectura sobre código/tests/docs. Escribe ÚNICAMENTE `work/explorer-b4-findings.md`. Si algo requiere escribir fuera → handoff nombrando archivo y cambio (no escribas fuera).
- Presupuesto ~100 calls. Sé eficiente: grep acotado por símbolo/glob, lee rangos ≤200 (≤300 fichero completo). No leas ficheros enteros >300 l. ni la suite.
- Sin datos reales de buzón.

## Retorno (≤60 líneas)
Estado, calls usados, path de `work/explorer-b4-findings.md`, y un resumen compacto: conteos NO-CRECEN, siguientes IDs libres por área, skips D-11 reales, y las 3–5 discrepancias más importantes de rangos obsoletos (especialmente M13). Suite «not run», cobertura «not run». Sin logs crudos ni ficheros completos.