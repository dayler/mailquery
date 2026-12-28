# M11 — Motor de consultas (`search_plugins`, `search`, `output`): degradación parcial, `body_html` y `cursors`

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 7 / 3. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-3`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m11`, creada desde la punta de la rama de lote.
- **Commit base:** `7585d5e` (punta batch-3 con brief M10/M11; contenido de código `3394fbf`). **Línea base de suite:** no ejecutada en el arranque; R-01 (import de `mailquery.cli`) documentado en el brief.
- **Depende de:** M03 (`uid.py` y `state.py` `schema: 3`), M09 (`config.py`, `registry.py`, `mailquery.plugins`). **Usado por:** M12, M13.
- **ACs:** AC-181 (paridad de plugin externo en `search`/`new`/`show`), AC-182 (degradación parcial con `W_PLUGIN_UNAVAILABLE`), AC-183 (fallo total y fallo directo en `show`), AC-185 (`cursors` por driver en `new`), AC-187 (consumo de warnings de sesión `PluginContext.emit_warning`), AC-188 (`source.location`, `mailboxes` sin `excluded_stores`).

## Objetivo

Actualizar `search.py` y `output.py` —extrayendo la nueva lógica multi-plugin a `src/mailquery/search_plugins.py` (≤ 800 líneas) para no hacer crecer archivos legados— con degradación parcial (`W_PLUGIN_UNAVAILABLE`), `cursors` por driver en `new`, procesamiento uniforme de `body_html`/`reply_evidence`/`load_headers()`, `source.location`, `dedupe_key` y `mailboxes` sin `excluded_stores`.

## Alcance

- Crear `src/mailquery/search_plugins.py` (≤ 800 líneas):
  - Apertura multi-plugin con degradación parcial: en `search`, `new` y `mailboxes`, un plugin instalado y declarado que falla en importación/`check_compatibility()`/apertura se registra en log, genera `W_PLUGIN_UNAVAILABLE` y se omite si queda al menos otro plugin sano (`exit 0`); si todos fallan, lanza fallo agregado con todas las líneas `errors[]` en orden determinista.
  - En `show`, fallo directo (`exit != 0`) con todos los drivers fallidos en `errors[]`.
  - Procesamiento uniforme de `BodyRow.body_html` (HTML→texto, `W_HTML_NO_TEXT`, `W_HIDDEN_CONTENT`), `reply_evidence`, `load_headers()` (A6) y corte de citas (RF-91) para cualquier plugin.
- Actualizar `src/mailquery/search.py` (sin crecer sobre 3.365 líneas) y `src/mailquery/output.py` (sin crecer sobre 1.915 líneas):
  - `new`: emitir `cursors: {"<driver>": {"previous", "current"}}` en lugar de `cursor`, avanzar solo cursores de plugins sanos y emitir `W_FIRST_RUN` indicando drivers en primera corrida.
  - `show --fields source`: emitir `source.location` (en lugar de `source.emlx_path`).
  - Usar `dedupe_key` (en lugar de `global_message_id`) y retirar referencias a `message_class`, `excluded_stores()`, `ExcludedStoreError`, `labels_available` y `apple_mail`/`outlook`.
  - `mailboxes`: eliminar campo `excluded_stores` del JSON; sin `[scope]` devolver `accounts: []` + `W_NO_ACCOUNTS` sin abrir plugins.
  - Consumir warnings de sesión emitidos vía `PluginContext.emit_warning(...)`.

## Fuera de alcance

- `attachments/engine.py` y tests secundarios de búsqueda/adjuntos (M12).
- `cli.py`, `cli_help.py`, `mcp_server.py` (M13–M14a).
- `write_json() -> str` para telemetría (M18, UC 2).

## Ámbito de escritura

- `src/mailquery/search_plugins.py` (nuevo, ≤ 800 líneas)
- `src/mailquery/search.py` (sin crecer)
- `src/mailquery/output.py` (sin crecer)
- `tests/test_multidriver_degradation.py` (nuevo, ≤ 1.050 líneas)
- `tests/test_output.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M11-search-degradacion-cursors.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M11.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M11-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M11-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-114` (líneas 92–107), `RF-115` (líneas 108–121), `RF-117` (líneas 147–159), `RF-118` (líneas 160–179).
- `ADR-61` (líneas 210–217) y ejemplos de `cursors` y `W_PLUGIN_UNAVAILABLE` (líneas 279–292).
- `AC-181`, `AC-182`, `AC-183`, `AC-185`, `AC-188` (líneas 336–351).

## Puntos de entrada en código

En `3b5b5f2` (buscar por nombre):

- `src/mailquery/search.py`: `_run_backends`, `run_search`, `run_new`, `run_show`, `run_mailboxes`.
- `src/mailquery/output.py`: `html_body_to_text`, `strip_quoted_text`, `build_success_envelope`.

## Refactors previos

- **Compensatorio (D-03):** extraer helpers multi-plugin y normalización de cuerpo a `src/mailquery/search_plugins.py` para que `search.py` y `output.py` no superen su conteo de líneas actual.

## Decisiones aplicables

- **D-03, D-04, D-05:** nuevos tests unitarios no-CLI van en `tests/test_multidriver_degradation.py` (`test_multidriver.py`, `test_search.py`, `test_mailboxes.py`, `test_fields.py`, que invocan `cli.main`, se migran en M15b–M15c tras M13); cobertura acotada `-- <tests>`.

## Fases

**Tabla: Fases de M11**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Crear `search_plugins.py`: apertura multi-plugin con degradación (`W_PLUGIN_UNAVAILABLE`), fallo agregado determinista, fallo directo en `show`, `body_html`/`reply_evidence`/`load_headers()`/citas genéricos y sink de warnings | ✅ |
| 2 | Actualizar `search.py` y `output.py` sin crecer (`cursors` por driver, `source.location`, `dedupe_key`, sin `excluded_stores`, `mailboxes` sin `[scope]`, sink de warnings) | ✅ |
| 3 | Crear `tests/test_multidriver_degradation.py` (`UT-MD-14`, `UT-MD-15`), actualizar `test_output.py`, evidencia, propuestas y cierre | ✅ |

## Pruebas

- Nuevos grupos en `tests/test_multidriver_degradation.py`:
  - `UT-MD-14`: paridad de plugin externo (`PluginContext`, `load_headers`, `body_html`, `reply_evidence`, `excluded_reason`, `Capabilities.execution`).
  - `UT-MD-15`: degradación parcial con `W_PLUGIN_UNAVAILABLE`, fallo total con `errors[]` completo, fallo directo en `show`, `new` con `cursors` por driver sin avanzar el plugin fallido y `W_FIRST_RUN` parcial.
- Actualizar `tests/test_output.py`.
- Comando: `python3 scripts/run-test.py one tests/test_multidriver_degradation.py tests/test_output.py`

## Documentación

Ninguna (M16 actualiza documentos consumidores).

## Actualizaciones de especificación

Proponer en `work/M11-proposals.md`: avance de `RC-14`, `RC-15`, `RC-16`, `RC-17`, `RC-19`, `RC-32` y alta de `UT-MD-14` / `UT-MD-15` en `docs/tests/plugin-runtime.md` y `acceptance-matrix.md`.

## Puertas

- `python3 scripts/run-test.py one tests/test_multidriver_degradation.py tests/test_output.py`
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m11-cov.log --include="src/mailquery/search_plugins.py" -- tests/test_multidriver_degradation.py tests/test_output.py` *(la cobertura global de `search.py` y `output.py` se mide en M16 con la suite completa).*
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-3 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de que `search.py` y `output.py` no crecieron y `search_plugins.py` ≤ 800 líneas.

## Definición de Hecho

- Degradación parcial, `cursors` por driver, `body_html`/citas genéricas y `source.location` implementados.
- Tests del ámbito y verificación de cierre en verde.

## Registro de progreso

**Tabla: Registro de progreso de M11**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–3 | `search_plugins.py` (537 líneas): apertura multi-plugin con degradación parcial, fallo agregado determinista y directo en `show`, sink de warnings (`emit_warning`/`log_event`), cuerpos genéricos con `body_html`/`reply_evidence`/`load_headers()`/citas y `source.location`, `cursors` por driver y `W_FIRST_RUN` parcial. `search.py` baja a 3124 líneas (dedupe por `dedupe_key`, `mailboxes` sin `excluded_stores` y sin `[scope]` sin abrir plugins); `output.py` (1915) y `test_output.py` (109) sin cambios por D-03. `test_multidriver_degradation.py` (1045 líneas, 30 tests: UT-MD-14/UT-MD-15). Puertas: gate 1 `Ran 30 tests OK`; cobertura `search_plugins.py` 93.8 %; `verify-milestone.py` PASS (clean, 3 archivos Python comprobados). Propuestas RC-14/15/16/17/19/32 y alta UT-MD-14/15 en `work/M11-proposals.md`. |
