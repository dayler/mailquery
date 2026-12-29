# Runner verificación oficial UNIT_BRANCH post-merge lote 5

- **Rama / HEAD:** `feature/plugins-agnosticos-y-telemetria` @ `dbab6f5` (dos commits de docs sobre `ae1116f`; código de batch-5, done=23/23).
- **Estado propuesto:** gate PASS — 3 puertas verdes, 0 fallos nuevos, 0 skips no esperados.
- **Editable:** venv compartido expone `mailquery 3.0.0a9` desde `src/mailquery/__init__.py`.

## Suite completa

- Comando: `PYTHONPATH=src python3 scripts/run-test.py suite /tmp/mplan-plugins-agnosticos-y-telemetria/runner-unit-suite.log` (UV_CACHE_DIR en log dir).
- Resultado: exit 0, `Ran 2613 tests in 171.115s`, `OK (skipped=11)`.
- Fallos: 0 (los 2 known `test_doc_15_08`/`test_doc_15_10` quedaron resueltos). Skips: 11 host esperados.

## Cobertura global

- Comando: `PYTHONPATH=src python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/runner-unit-cov.log` (sin `--include`, CI-equivalente).
- Resultado: exit 0, `Ran 2613 tests in 233.423s`, `OK (skipped=11)`.
- TOTAL (de `coverage report` sobre datos guardados): 13482 stmts, 788 miss, 4408 branch, 353 BrPart, **93.1%** (≥85% cumplido).

## Packaging (`tests/test_packaging.py`)

- Comando: `PYTHONPATH=src python3 scripts/run-test.py one tests/test_packaging.py`.
- Resultado: exit 0, `Ran 38 tests in 0.308s`, `OK`; 38 pasan / 0 saltan.
- Confirmación OFICIAL sin skip tras merge + refresh: los 3 condicionales pasan con metadatos `3.0.0a9` iguales a la versión del paquete.

## Incidencias / handoff

- Fallos nuevos: ninguno. No se modificó `src/`, `tests/` ni `scripts/`.
- Sin pendientes para el orquestador: las 3 puertas están verdes.

## Logs (fuera de checkout, dir `/tmp/mplan-plugins-agnosticos-y-telemetria/`)

- `runner-unit-suite.log`, `runner-unit-cov.log`, `runner-unit-packaging.log`
- Reporte: `docs/plan/plugins-agnosticos-y-telemetria/work/runner-unit-report.md`
