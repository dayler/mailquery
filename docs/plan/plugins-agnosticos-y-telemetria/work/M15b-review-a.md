# Review A M15b — código/tests/ACs

- **Revisor:** reviewer-m15b (Pass A). **Veredicto:** **APPROVE**.
- **Rama:** `feature/plugins-agnosticos-y-telemetria-m15b`; base `feature/plugins-agnosticos-y-telemetria-batch-4` (`9935d6e`).
- **Diff revisado:** `git diff feature/plugins-agnosticos-y-telemetria-batch-4...HEAD` (10 archivos: 6 de tests + brief/evidencia/handoff/propuestas).

## Veredicto por criterio

**Tabla: Veredicto por criterio de M15b**

| Criterio | Resultado |
|---|---|
| ACs del brief (AC-185, AC-186, AC-188) | Cumple: scopes/args prefijados `E_CONFIG_INVALID`/`E_USAGE` (exit 2), error plano `ok/command/code/errors/hint`, `E_CLIENT_NOT_RUNNING` exit 6, `cursors` schema 3, `excluded_reason` + `W_STORE_EXCLUDED`, `source.location`. |
| NO-ENMASCARAR | Cumple: 0 `skipIf`/`skipTest`/`expectedFailure` añadidos ni retirados; ninguna aserción debilitada sobre bug de `apple_mail`. |
| Límites NO-CRECEN | Cumple: `test_config.py` 1662 (≤1699, −37), `test_fields.py` 1480 (≤1483, −3); otros 4 ≤1050. |
| 0 cambios en `src/`/`scripts/` | Cumple: `git diff --name-only ...HEAD -- src/ scripts/` vacío. |
| Migración mecánica (sin tests nuevos) | Cumple: 5 métodos renombrados/repurposed 1:1, sin métodos netos nuevos; clases añadidas son dobles (`_OutlookMixedPlugin`, `_ExcludedPlugin`). |

## Observaciones (no bloqueantes)

- **O-01 — reconciliación de catálogo pendiente (fuera de alcance, correcto).** Las 9 filas de `work/M15b-proposals.md` son coherentes con el diff (UT-MBX-01.01/04.06/06.05, UT-CLI-25.04/25.05, UT-DRV-01.02/02.04, `cursor`→`cursors` UT-FLD). Son documento compartido: aplazarlas a `scribe`/M16 es correcto.
- **O-02 — `UT-MBX-04.05` re-apuntado al nivel de store.** Pasa de `search.run_mailboxes(backend, config, fields=...)` a `backend.mailboxes()`×2; la invariante (contadores calculados una vez, `call_count==1`) se conserva sin debilitar. Aceptable.
- **O-03 — `UT-MBX-04.06` cambia de contrato, no enmascara.** `E_INTERNAL` exit 1 → `E_PLUGIN_FAILED` exit 3 con `errors` nombrando al driver; alineado a AC-183/186 y documentado en propuestas. No es skip ni aserción debilitada.

Sin issues bloqueantes.
