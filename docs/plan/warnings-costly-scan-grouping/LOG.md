# Registro de ejecución — warnings-costly-scan-grouping

Se completa al cerrar cada milestone y lote, en cada relanzamiento y al validar o aprobar el plan.

**Tabla: Registro de ejecución**

| Fecha | Milestone o lote | Estado anterior → nuevo | Resultado de suite | Evidencia | HITL / notas |
|---|---|---|---|---|---|
| 2026-12-02 | Plan inicial | — → ⚪ (Fase 0 🔴) | Línea base `4dcb1a4`: 2.012 tests (fallos solo en `test_smoke.py` por Outlook cerrado; `doc_15` 13/13 OK) | — | Plan redactado; pendiente `--check`, `--approve` y desbloqueo de D-01 |
| 2026-12-02 | Validación ronda 1 | sin validar → en corrección | — | Revisión independiente (`V-01`…`V-05`) | Corregidos 2 bloqueantes (`V-01` líneas de `search.py` 3.507 + helper en `warnings.py`; `V-02` división de M01 en M01+M02 y 2 lotes) y 3 no bloqueantes (`V-03` `--group-by --max-bytes` y `--limit`; `V-04` commit `4dcb1a4`; `V-05` regla `D-08` para `for uid`) |
| 2026-12-02 | Validación ronda 2 | en corrección → `ready` | — | Re-validación independiente (`blocking: 0, non-blocking: 2, questions: 0`) | Corregidos 2 no bloqueantes (`M02-output-wiring.md` alcance y `RULES.md` `docs/tests/*`); plan `ready`, pendiente `--approve` y desbloqueo de D-01 en Fase 0 |
| 2026-12-02 | Aprobación del plan | sin aprobar → aprobado | — | — | Aprobado por Ariel Salazar Hinojosa (2026-12-02); Fase 0 sigue 🔴 por D-01 (unidad en `borrador`) |
| 2026-12-02 | Ajuste del plan (D-09) | aprobado → sin aprobar | — | — | Añadido incremento de versión alpha (`3.0.0a5` → `3.0.0a6` en `src/mailquery/__init__.py`) en M05; requiere nuevo `--approve` |
| 2026-12-02 | Validación `--check` (rondas 3–4) | `ready` → `ready` | — | Revisión independiente (`blocking: 0, non-blocking: 2, questions: 0`) | Verificada actualización explícita de versión del PRD (`2.17` → `2.18`) en Fase 3 y pre-release (`3.0.0a5` → `3.0.0a6`) en M05; corregidos `V-01` (`test_tc_06_02` local), `V-02` (Fase 3/Puertas PRD), `V-03` (M05/Ola 4) y 2 no bloqueantes finales; pendiente `--approve` |
| 2026-12-02 | Aprobación del plan | sin aprobar → aprobado | — | — | Aprobado por Ariel Salazar Hinojosa (2026-12-02); Fase 0 sigue 🔴 por D-01 (unidad en `borrador`) |
| 2026-12-02 | Aprobación de unidad y desbloqueo de Fase 0 | Fase 0 🔴 → Fase 0 ⚪ (aprobado) | — | — | `docs/changes/warnings-costly-scan-grouping.md` aprobada por Ariel Salazar Hinojosa con IDs definitivos (`RF-99…RF-100`, `AC-140…AC-145`), resolviendo `D-01`; aprobación del plan confirmada sin corrida adicional de `--check`. |
| 2026-12-02 | Fase 0 (apertura de `--implement`) | Fase 0 ⚪ → 🟢 | Línea base `930a488`: `Ran 2092 tests`, `FAILED (failures=14, errors=2, skipped=11)`, los 16 conocidos en `tests/test_smoke.py` por `E_PERMISSION` (host macOS sin Full Disk Access) y 0 fuera de `test_smoke.py` (`/tmp/mq-plan-logs/warnings-costly-scan-grouping/baseline-suite.log`) | — | Sonda de infraestructura `MPLAN-PROBE-OK-WCSG` devuelta por una sub-sesión con `openai:deepseek-v4.1-flash`. Ramas `feature/warnings-costly-scan-grouping` y `feature/warnings-costly-scan-grouping-batch-1` creadas desde `develop` (`930a488`). `D-10` aplicada (topes `output.py` 1.915 y `search.py` 3.392; rangos de la especificación verificados sin desplazamiento; puntos de entrada de código reubicados). `D-11`: el dueño encarga al orquestador la supervisión y la resolución de dudas con la solución más sencilla; `--merge on`. |
