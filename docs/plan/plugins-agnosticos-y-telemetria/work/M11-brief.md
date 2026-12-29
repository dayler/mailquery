# Brief M11 — degradación multi-plugin, cursors por driver y cuerpo genérico

**Workdir de todos los comandos (nunca prefijar `cd`):** `/Users/dayler/dev/github/mailquery/.worktrees/m11`
**Rama:** `feature/plugins-agnosticos-y-telemetria-m11` · **Base:** punta batch-3 (contenido `3394fbf`; worktree creado desde la punta que ya incluye este brief). Lote 3 / W7. Depende M09 (integrado); paralelo con M10 (ámbitos disjuntos; M11 NO depende de los cambios de M10, usa el contrato config.py de M09).
**Logs:** `/tmp/mplan-plugins-agnosticos-y-telemetria`.

Leer primero: `REGLAS.md` + `M11-search-degradacion-cursors.md` + este brief (íntegros; AGENTS.md ya inyectado). Luego solo los rangos citados. Primer commit: rellenar placeholders del milestone (Fases).

## Objetivo
AC-181 (paridad plugin externo), AC-182 (degradación parcial `W_PLUGIN_UNAVAILABLE`), AC-183 (fallo total + `show` directo), AC-185 (`cursors` por driver en `new`), AC-187 (consumo sink warnings), AC-188 (`source.location`, mailboxes sin `excluded_stores`). RF-112/114/115/116/118, ADR-61.

## Ámbito de escritura (9 archivos; nada más)
`src/mailquery/search_plugins.py` (nuevo ≤800); `src/mailquery/search.py` (3365, **NO CRECER**); `src/mailquery/output.py` (1915, **NO CRECER**); `tests/test_multidriver_degradation.py` (nuevo ≤1050); `tests/test_output.py` (109, actualizar aserciones); `docs/plan/plugins-agnosticos-y-telemetria/M11-search-degradacion-cursors.md`; `.../evidencia/M11.md`; `.../work/M11-handoff.md`; `.../work/M11-proposals.md`.
Fuera de ámbito → handoff nombrando archivo+cambio. Docs compartidos → solo propuestas. NO tocar attachments/engine.py (M12), cli.py/cli_help.py/mcp_server.py (M13–M14a), write_json (M18), test_multidriver.py/test_search.py/test_mailboxes.py/test_fields.py (M15b–c).

## Especificación (UC `docs/changes/arquitectura-plugins-agnostica.md`, base 3394fbf; relocalizar por heading)
RF-112 L65–90 · RF-114 L92–106 · RF-115 L108–120 · RF-116 (~L122–145) · RF-118 L160–178 · ADR-61 L210 · AC-181 L336 · AC-182 L338 · AC-183 L340 · AC-185 L344 · AC-187 L348 · AC-188 L350.
Catálogo: `docs/tests/plugin-runtime.md` UT-MD-10 L209 / UT-MD-11 L225 / UT-MD-12 L236 / UT-MD-13 L246; `docs/tests/output-shape.md` (grupos UT-OUT, test_output.py); `docs/tests/acceptance-matrix.md` AC-181 L186 / AC-182 L187 / AC-185 L188 / AC-187 L190 / AC-188 L191.
Interfaces: `docs/interfaces/18-procesamiento-unico.md` (cursors por driver RC-32, dedupe, corte de citas RF-91) y secciones show/new/mailboxes de 12-cli (relocalizar por heading).

## IDs libres de test
Nuevos grupos **UT-MD-14** (paridad plugin externo: PluginContext/load_headers/body_html/reply_evidence/excluded_reason/Capabilities.execution) y **UT-MD-15** (degradación parcial W_PLUGIN_UNAVAILABLE, fallo total errors[] completo, fallo directo show, new cursors por driver sin avanzar fallido + W_FIRST_RUN parcial) en `tests/test_multidriver_degradation.py`. Catálogo llega a UT-MD-13; UT-MD-14/15 libres (ya referenciados como "completa con" en matriz). Proponer alta en plugin-runtime.md + acceptance-matrix.md.

## Puntos de entrada (base 3394fbf; relocalizar por función)
`search.py` (NO CRECER): `_native_driver` L336 (L341 `uid_module.platform_native_driver()` runtime → retirar) · `_driver_pool` L344 · `_run_backends` L434 · `_activation_warnings` L451 · `run_search` L574 · `run_new` L841 (→ `cursors: {"<driver>": {"previous","current"}}`, avanza solo sanos, W_FIRST_RUN por drivers) · `run_show` L1089 (L1149 `except ExcludedStoreError` → retirar; `source` L1225–1226 `emlx_path`→`location`, también L1849/L2888/L2908) · `run_mailboxes` L1259 (L1297/1357/1361 `excluded_stores` → retirar clave; sin `[scope]` → `accounts: []` + `W_NO_ACCOUNTS` sin abrir plugins) · `_resolved_scope` L1425 · dedupe `global_message_id` L1864–1889 → `dedupe_key` · `_store_excluded_warning` L2817 (retirar) · `_labels_warnings` L2830–2832 (labels_available → sink plugin) · import `ExcludedStoreError` L30 · hint L3347.
`output.py` (NO CRECER): `strip_quoted_text` L1067 · `html_body_to_text` L1222 · `W_HIDDEN_CONTENT` L1758/1790 · `build_success_envelope` L1861 (consumir sink). `W_HTML_NO_TEXT` catálogo en warnings.py L52.
`search_plugins.py` (nuevo): apertura multi-plugin con degradación (import/check_compatibility/apertura fallan → log + `W_PLUGIN_UNAVAILABLE` + omitir si queda otro sano exit 0; todos fallan → `ok:false` exit!=0 `errors[]` determinista primer fallo); `show`/`attachment` uid driver fallido = fallo directo; procesamiento uniforme `BodyRow.body_html` (HTML→texto, W_HTML_NO_TEXT, W_HIDDEN_CONTENT), `reply_evidence`, `load_headers()` (A6), corte de citas RF-91. Extraer aquí la lógica multi-plugin/normalización para que search.py/output.py NO crezcan (D-03 compensatorio).

## Contrato M09 consumido
`ScopeEntry.driver/account: str`; `resolve_scope(...)` sin native=; `_resolve_account(key,accounts,*,opaque=False)`; `AccountRow.excluded_reason`; `RESERVED_DRIVER_NAMES`; `state.py` schema:3 `cursors[<driver>]` (M03). Sink §4: cablear `PluginContext(emit_warning=...)` en la apertura de search; `emit_warning(code,detail)` → `"<code>: <detail>"` sanitizado a warnings. Retirar `message_class`, `excluded_stores()`, `ExcludedStoreError`, `labels_available`, refs apple_mail/outlook.

## Baseline y fallos conocidos (R-01)
Base `3394fbf`. `mailquery.cli` no importa (config_cli L36/init_wizard L35 importan `platform_native_driver`, borrado M09) ⇒ tests que coleccionan cli ROJOS por diseño. **VERIFICADO:** `test_output.py` importa `mailquery.output` directo (no cli); `search.py`/`output.py` no importan cli/config_cli/init_wizard ⇒ el gate de M11 es independiente de R-01. `search.py` L341 llama `uid_module.platform_native_driver()` solo en runtime (import OK; M11 retira `_native_driver`). El nuevo `test_multidriver_degradation.py` debe importar search/output/plugins directo, NUNCA cli. Registrar la línea de resumen del gate al inicio.

## Decisiones aplicables
D-03, D-04, D-05, D-07, R-01, R-02. Límites/lectura/retorno: REGLAS.md (~100 calls, final ≤60 líneas, sin merge/push/tags, handoff si fuera de ámbito). src/comments NUNCA citan IDs plan/AC/milestone; tests sí PRD/catálogo, nunca milestones.

## Puertas (workdir = worktree; logs a /tmp/mplan-…)
1. `python3 scripts/run-test.py one tests/test_multidriver_degradation.py tests/test_output.py`
2. `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m11-cov.log --include="src/mailquery/search_plugins.py" -- tests/test_multidriver_degradation.py tests/test_output.py`
3. `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-3 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`
Confirmar search.py/output.py NO crecieron y search_plugins.py ≤800. Propuestas RC-14/15/16/17/19/32 + alta UT-MD-14/15.

## Relanzamiento
Mismo worktree/rama; leer brief actualizado + work/M11-handoff.md; primer paso verificar estado git.