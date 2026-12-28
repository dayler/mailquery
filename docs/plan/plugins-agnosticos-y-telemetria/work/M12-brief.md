# Brief M12 — motor de adjuntos agnóstico y tests UT-RMT-06

**Workdir de todos los comandos (nunca prefijar `cd`):** `/Users/dayler/dev/github/mailquery/.worktrees/m12`
**Rama:** `feature/plugins-agnosticos-y-telemetria-m12` · **Base:** punta batch-3 `04e33dc` (ya incluye M10+M11 mergeados y este brief). Lote 3 / W8. Depende M11 (integrado; usa el contrato `search_plugins.py`). Serial tras W7.
**Logs:** `/tmp/mplan-plugins-agnosticos-y-telemetria`.

Leer primero: `REGLAS.md` + `M12-attachments-search-tests.md` + este brief (íntegros; AGENTS.md ya inyectado). Luego solo los rangos citados. Primer commit: rellenar placeholders del milestone (Fases).

## Objetivo
AC-181 (paridad plugin externo en `attachment`: PluginContext/load_headers/body_html/reply_evidence/excluded_reason/Capabilities.execution), AC-183 (fallo directo `attachment`: `ok:false`, `exit!=0`, línea con `plugin_code` en `errors[]`), AC-188. RF-114/115/118. Avance RC-26.

## Ámbito de escritura (6 archivos; nada más)
`src/mailquery/attachments/engine.py` (975, **NO CRECER**); `tests/test_attachment_plugins.py` (nuevo ≤1050); `docs/plan/plugins-agnosticos-y-telemetria/M12-attachments-search-tests.md`; `.../evidencia/M12.md`; `.../work/M12-handoff.md`; `.../work/M12-proposals.md`.
Fuera de ámbito → handoff nombrando archivo+cambio. Docs compartidos → solo propuestas. NO tocar `cli.py`/`cli_doctor.py`/`cli_help.py`/`mcp_server.py` (M13–M14a), `search.py`/`output.py`/`search_plugins.py` (M11 hecho), `tests/fakes/*` (read-only), `test_remote_attachments.py`/`test_attachments.py` (M15d).

## Especificación (UC `docs/changes/arquitectura-plugins-agnostica.md`, base 04e33dc; relocalizar por heading)
RF-114 L92–106 · RF-115 L108–121 · RF-118 L160–178 · AC-181 L336 · AC-183 L340 · AC-188 L350 · RC-26 L412.
Catálogo: `docs/tests/attachments-command.md` UT-RMT-01..05 L188–241 (**UT-RMT-06 libre**); `docs/tests/acceptance-matrix.md` AC-181 L186 (ya cita UT-RMT-06 como complemento). Interfaces: sección `attachment` de `docs/interfaces/12-cli.md` y `18-procesamiento-unico.md` (relocalizar por heading).

## IDs libres de test
Nuevo grupo **UT-RMT-06** (.01–.06) en `tests/test_attachment_plugins.py`: paridad plugin externo (AC-181), fallo directo con `plugin_code` en `errors[]` (AC-183), `uid` sin prefijo → `E_USAGE`. Proponer alta en `attachments-command.md` + `acceptance-matrix.md` y avance RC-26.

## Puntos de entrada (base 04e33dc; relocalizar por función)
`engine.py` (**NO CRECER**; L28–29: `attachments/**` **NO debe importar `mailquery.plugins`** ni `search_plugins`/registry transitivamente): docstring módulo L35 `MailBackend`→agnóstico; `AttachmentDriver` Protocol L200–209 (docstring L201 "Duck-typed MailBackend"→agnóstico; miembros `driver`/`parse_native_id`/`attachments`/`attachment_stream` se mantienen); `recover` L330 (L348 `parse_uid` ya rechaza sin prefijo con `E_USAGE` — confirmar/testear, no cambiar); **`_legacy_uid` L633–643 → renombrar a nativo** (p.ej. `_native_uid`), var `legacy_uid` L350/352/392/445/510/646/650 → `native_uid`; `_metadata` L645; `_driver_error` L659–680 (`MailqueryError` pasa intacto ⇒ `plugin_code` preservado; confirmar). Cambio funcional mínimo: terminología/rename + docstrings; **NO añadir imports de registry/plugins al engine**. La validación `check_compatibility()`/`BackendRegistry` se ejercita en el TEST, no en el engine.

## Contrato M11 consumido (YA en base; no modificar)
`search_plugins.py` (537): `open_for_uids(config, registry, drivers, *, command="show", home=None) -> DriverSession` L272 (usar `command="attachment"`); `PluginUnavailableError(MailqueryError)` L62 con `to_payload(command)` L80; `DriverFailure` L50; `DriverSession` L86. `errors.py`: `MailqueryError.to_payload(command)` L186; `failure_envelope(...)` L117 (`plugin_code` → `<code>|<plugin_code>` en `errors[]`, L100–108); `sanitize_plugin_code` L79. `uid.py`: `parse_uid(text, *, is_installed=None)` L93 (`E_USAGE` sin prefijo; `E_DRIVER_UNKNOWN` si `is_installed` falla).

## Test UT-RMT-06 (sin `cli.main`, D-05)
Doble local de plugin (como M11 en `tests/test_multidriver_degradation.py`, 1045 líneas, referencia de estilo) con `PluginContext` + `Capabilities.execution` + `check_compatibility`; `BackendRegistry` para registrar/validar. (1) AC-181: `engine.recover` con doble externo produce los mismos records que el nativo. (2) AC-183: `open_for_uids(..., command="attachment")` con driver incompatible/no disponible → `PluginUnavailableError` → `to_payload("attachment")` (`ok:false`, `exit!=0`, `errors[]` con `plugin_code`); y `engine.recover` con doble que lanza `MailqueryError(plugin_code=...)` → `_driver_error` lo deja pasar → `to_payload`. (3) `uid` sin prefijo → `E_USAGE`. NO modificar `tests/fakes/*` (read-only; importables si encajan, pero doble local preferido). Importar `attachments.engine`/`search_plugins`/`plugins`/`registry`/`errors`/`uid` directo, NUNCA `cli`.

## Baseline y fallos conocidos (R-01)
Base `04e33dc`. `mailquery.cli` no importa (config_cli/init_wizard importan `platform_native_driver`, borrado M09) ⇒ tests que coleccionan cli ROJOS por diseño. **VERIFICADO:** `engine.py` no importa cli; el gate de M12 es independiente de R-01. Legados rojos hasta M13/M15 (test_config_cli/test_init_wizard/test_mailboxes_cli + claves viejas). `test_packaging` 38 OK skipped=1 (R-01 transitorio). Registrar la línea de resumen del gate al inicio.

## Decisiones aplicables
D-05 (1 src + 1 test nuevo no-CLI), D-07 (alias `RESERVED_DRIVER_NAMES` hasta M13/M15), R-01, R-02. Límites/lectura/retorno: REGLAS.md (~100 calls, final ≤60 líneas, sin merge/push/tags, handoff si fuera de ámbito). **Presupuesto: al llegar a ~100 calls terminar la edición actual y hacer handoff (M11 excedió a 197; M12 es más acotado).** src/comments NUNCA citan IDs plan/AC/milestone; tests sí PRD/catálogo, nunca milestones.

## Puertas (workdir = worktree; logs a /tmp/mplan-…)
1. `python3 scripts/run-test.py one tests/test_attachment_plugins.py`
2. `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-3 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`
Sin puerta de cov global de `engine.py` (diferida a M16 por el doc). Confirmar `engine.py` ≤975 (NO creció) y test ≤1050. Propuestas: avance RC-26 + alta UT-RMT-06.

## Relanzamiento
Mismo worktree/rama; leer brief actualizado + `work/M12-handoff.md`; primer paso verificar estado git.