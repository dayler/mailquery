# Review A — M15d (código / tests / ACs)

- **Revisor:** reviewer-m15d · **Pass:** A · **Veredicto:** APPROVE
- **Rama:** `feature/plugins-agnosticos-y-telemetria-m15d` · **Base:** `8afb3db` (tip actual de `batch-4`)
- **Delta:** `bdbea34` (brief) + `b80d91a` (3 tests) + `4b3e2b1` (evidencia/propuestas/handoff) + merges de seguimiento.

## Veredicto

**APPROVE.** Migración mecánica correcta, 0 cambios en `src/`/`scripts/`, `test_attachments.py` sin crecer, y el único fallo (UT-RMT-05.05) es una regresión de núcleo registrada como conocida y enrutada a M16 sin enmascarar. Issues no bloqueantes al final.

## Known-failure UT-RMT-05.05 — regresión de núcleo, sin enmascarar

- Confirmado en `src/mailquery/attachments/engine.py`: `_driver_error` (L659) llama `_reason_error(...)` pasando solo `reason` (string), no la excepción. `_reason_of` (L841) lee `exc.reason` por duck typing (sin importar `mailquery.plugins`), devuelve `"timeout"`, y `_reason_error` (L850) mapea con `_REASON_RULES["timeout"]` (L158) a la plantilla genérica RF-49 + `_TIMEOUT_HINT`, descartando `hint`/`detail`.
- `mailquery_plugins/outlook/com_proxy.py::client_timeout` (L412) devuelve `PluginError(Reason.TIMEOUT, hint=HINT_TIMEOUT, detail="Outlook did not respond within 0.05 s (possible security prompt)")`; el motor lo sustituye por la plantilla genérica. Causa de `src/`, preexistente, NO de `apple_mail`.
- Test `test_ut_rmt_05_05_...` (L934) conserva intactas las aserciones de RF-31 (`"Outlook did not respond within 0.05 s"`, `"security prompt"`, `hint != _TIMEOUT_HINT`); NO se debilitó ni se añadió `skipIf`. Registrado en `evidencia/M15d.md` y enrutado a M16 (D-05) en `work/M15d-proposals.md` §1; el fix propuesto es correcto (preservar hint/detail por duck typing en `_driver_error`).

## ACs del brief (AC-186, AC-188) y contrato agnóstico

- **AC-186** (sobre de error plano): tests migrados a `payload["code"]`, `payload["hint"]`, `payload["errors"][0]` (helper `error_message`).
- **AC-187** (W_* extensible): `excluded_stores` → `excluded_reason` + `PluginContext.emit_warning("W_STORE_EXCLUDED", ...)`; `W_FIRST_RUN ... for graph`.
- **AC-188** (sin `excluded_stores`, `source.location`): scope con prefijo `outlook:`, `BackendRegistry` sin `platform=`, `excluded_stores` eliminado.
- Migración mecánica: 0 `src/`, 0 `scripts/`, `test_attachments.py` 2130→2130 (sin crecer); los otros 3 módulos 988→1002 / 560→574 / 763→810 (≤1050).

## Sync UT-OUT-06.02/.05 (propuesta)

- Coherente: `W_FIRST_RUN` con driver (`first run for graph`) y `W_STORE_EXCLUDED (<N>): <store> is excluded: <reason>`. Propuesto en `work/M15d-proposals.md` §2 para `docs/tests/log-output.md`; fuera de alcance de M15d, correctamente diferido.

## Issues (no bloqueantes)

1. `evidencia/M15d.md` = 88 líneas, supera el límite `evidence-max-lines: 35` (REGLAS.md §Evidencia). La puerta del brief omitió `--evidence`, por lo que no se validó. Compactar antes del cierre de lote.
2. Falta el campo obligatorio `- **ACs -> tests:**` (1 línea por AC) en la evidencia.
3. Falta el campo `- **suite:**` (debería indicar «no ejecutada (reservada a M16/M18)»).
4. Brief: «imports viejos×3» de `test_attachments.py` era inexacto (0 símbolos retirados, módulo ya verde); autocorregido por el implementador; corregir el brief para futuros relaunches.

## Paths

- `tests/test_remote_attachments.py`, `tests/test_warnings_search.py`, `tests/test_warnings_integration.py`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15d.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15d-proposals.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15d-handoff.md`
