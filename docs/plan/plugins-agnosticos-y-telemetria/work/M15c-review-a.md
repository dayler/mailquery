# Revisión M15c — Pass A (código/tests/ACs)

**Veredicto: APPROVE** — sin issues blocking.

## Alcance revisado

- Diff `feature/plugins-agnosticos-y-telemetria-batch-4...HEAD` (merge-base `8afb3db`): 12 archivos, +914/−781; **0 cambios en `src/` y `scripts/`**.
- 8 módulos de test + 4 archivos de plan (brief, evidencia, handoff, proposals).

## Verificaciones

- **AC-185 (prefijo `<driver>:`, `cursors` schema 3):** `[scope]` y `uid` prefijados (`prefixed_uid`), `state.json` schema 3, `cursors[driver]={previous,current}`. Sin `get_backend`/`native=`/`drivers=` residuales (solo `drivers=` en el nuevo formato `event=start`). ✓
- **AC-186 (errores planos):** `payload["error"]["code"]` → `payload["code"]` en los 8 módulos; 0 residuales. `E_CLIENT_BUSY`/`E_CLIENT_NOT_RUNNING` presentes. ✓
- **AC-188 (sin `excluded_stores`, `source.location`):** `excluded_stores` solo como `assertNotIn`; `emlx_path` 0 residuales; `source.location` en `show`. ✓
- **NO-ENMASCARAR:** 0 `skipIf`/`skipUnless`/`expectedFailure`/`TODO`/`FIXME` en el diff. Aserción de `test_ut_sr_11_01` (L1476-1478) intacta: espera `[{name,address}]` completo y falla con `[]` real (bug `recipients()` int vs str), sin relajar. ✓
- **Límites NO-CRECEN:** `test_search.py` 3876→3873, `test_group_count.py` 1830→1829, `test_multidriver.py` 1596→1591; resto ≤1050 (`test_search_matches.py` 783, `test_search_text_any.py` 519). `git diff --check` limpio. ✓
- **Gate:** `m15c-current.log` — 371 tests, 21.044s, `FAILED (failures=1)`; único fallo `test_ut_sr_11_01`, 0 skips. Coincide con evidencia y handoff. ✓
- **Known-failure enrutado a M16:** `evidencia/M15c.md` y `work/M15c-proposals.md` (fix propuesto en `recipients()`); sync de catálogo `plugin-runtime.md` (UT-MD-01/03/04/06) queda en proposals, sin editar documento compartido. ✓
- **Sin edición de compartidos:** ningún `MASTER-PLAN.md`/`REGLAS.md`/`TRAZABILIDAD.md`/`DECISIONES.md`/`BITACORA.md`/`execution-log.jsonl`/`docs/tests`/`docs/prd` en el diff. ✓

## Observaciones menores (no blocking)

- `evidencia/M15c.md` L4: "base `a1e4f9b`" es inexacta; el merge-base real es `8afb3db` (el propio paréntesis lo aclara). Alinear el sha en la consolidación de M16.
- `M15c-legacy-tests-search.md` L111-113: tabla de fases sin marcar (⚪) pese a estar completo; cosmético.

## Conclusión

Migración mecánica correcta y consistente con AC-185/186/188; sin enmascaramiento del bug `apple_mail`, sin crecimiento de archivos legados y 0 cambios en `src/`. Listo para M16.

**Paths:**

- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15c.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15c-proposals.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15c-handoff.md`
