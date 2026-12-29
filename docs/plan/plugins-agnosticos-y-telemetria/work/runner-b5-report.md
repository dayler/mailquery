# Runner cierre lote 5 (batch-close gate)

- **Rama / HEAD:** `feature/plugins-agnosticos-y-telemetria-batch-5` @ `da95dc1` (M18 mergeado; done=23/23), worktree `.worktrees/batch-5`.
- **Estado propuesto:** gate PASS — solo los 2 fallos KNOWN preexistentes, sin fallos nuevos.

## Suite completa

- Comando: `PYTHONPATH=src python3 scripts/run-test.py suite /tmp/mplan-plugins-agnosticos-y-telemetria/runner-b5-suite.log` (UV_CACHE_DIR en log dir).
- Resultado: exit 1, `Ran 2613 tests in 162.401s`, `FAILED (failures=2, skipped=11)`.
- Fallos (EXACTAMENTE los 2 known): `test_doc_15_08_reconciliation_table` y `test_doc_15_10_consumer_documents` (`tests.test_changes_structure.ChangeUnitTests`), ambos por RC-01/documentos consumer en `pendiente` sobre unidad `implementado`; los resuelve la conciliación PRD reconcile-uc1, NO este lote.
- Skips: 11, los host esperados (win32/PowerShell, Outlook Windows real, smoke sin cuenta/Outlook, parser CLI).
- Gate PASS según protocolo: ningún fallo fuera de los 2 known.

## Cobertura global

- Comando: `PYTHONPATH=src python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/runner-b5-cov.log` (sin `--include`, CI-equivalente).
- Resultado: exit 1, `Ran 2613 tests in 216.108s`, `FAILED (failures=2, skipped=11)` (mismos 2 known); `TOTAL` 13482 stmts, 788 miss, 4408 branch, 353 BrPart, **93.1%** (≥85% cumplido). TOTAL obtenido de `coverage report` sobre los datos guardados porque el runner trunca el reporte impreso a 40 líneas.

## Packaging (`tests/test_packaging.py`)

- Corrida dedicada verbosa: exit 0, `Ran 38 tests in 0.351s`, `OK`; 38 pasan / 0 saltan.
- El skip condicional autorizado NO se activó: el worktree no tiene egg-info propio, pero el venv compartido expone metadatos `installed=3.0.0a9` = `package=3.0.0a9` y ambos entry points `mailquery.backends` (apple_mail/outlook), así que la comparación pasa.
- Confirmación oficial sin skip tras merge-b5 + refresh del editable: corresponde al orquestador, NO la ejecuté.

## Incidencias / handoff

- Fallos nuevos: ninguno. No se modificó `src/`, `tests/` ni `scripts/`.
- Nota: existían `work/scribe-b5-brief.md` y `work/scribe-b5-addendum.md` sin trackear (ajenos a este runner); no los toqué ni los commiteé.

## Logs (fuera de checkout, dir `/tmp/mplan-plugins-agnosticos-y-telemetria/`)

- `runner-b5-suite.log`, `runner-b5-cov.log`, `runner-b5-packaging.log`
- Reporte: `docs/plan/plugins-agnosticos-y-telemetria/work/runner-b5-report.md`
