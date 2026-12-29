# Runner cierre lote 4 (batch-close gate)

- **Rama / HEAD:** `feature/plugins-agnosticos-y-telemetria-batch-4` @ `dfd21e2` (M16 mergeado), worktree `.worktrees/batch-4`.
- **Estado propuesto:** gate PASS — sin fallos nuevos; ninguno de los conteos incluye fallos.

## Suite completa

- Comando: `PYTHONPATH=src python3 scripts/run-test.py suite` (UV_CACHE_DIR en log dir).
- Resultado: exit 0, `Ran 2569 tests`, `OK (skipped=14)`, 0 FAIL/ERROR.
- Desglose de 14 skips: 11 host skips esperados + 3 skips condicionales de `tests/test_packaging.py` autorizados
  (guard de metadatos de worktree: `test_tc_06_02`, `test_pkg_01_02`, `test_pkg_01_03`; editable del venv en
  3.0.0a8 frente a `__version__` 3.0.0a9 del worktree).
- Repetición verbosa posterior: `OK (skipped=11)`; los 11 son solo host: UT-INS-01.01..04 (win32/PowerShell),
  InstallPs1Test.test_dry_run/test_script_parses (PowerShell), OL-05.02 (Windows real) y 4 `setUpClass` de
  smoke (sin cuenta incluida / Outlook Windows). La diferencia se debe a que durante la sesión apareció
  `src/mailquery.egg-info` 3.0.0a9 en el worktree (la corrida de cov ya vio 11 skips).

## Cobertura global

- Comando: `PYTHONPATH=src python3 scripts/run-test.py cov` (sin `--include`, CI-equivalente).
- Resultado: exit 0, `Ran 2569 tests`, `OK (skipped=11)`; `TOTAL` 13171 stmts, 790 miss, 4296 branch,
  351 BrPart, **92.9%** (umbral ≥85% cumplido; reporte obtenido de los datos guardados porque el runner
  trunca el reporte impreso a 40 líneas).

## Packaging (`tests/test_packaging.py`)

- Corrida dedicada verbosa: exit 0, `Ran 38 tests in 0.556s`, `OK`, 38 pasan / 0 saltan.
- Motivo del skip autorizado en la suite inicial: el venv principal (`.venv`) apunta al checkout principal con
  editable 3.0.0a8; el worktree declara 3.0.0a9. La confirmación sin skip tras merge-b4 + refresh del editable
  corresponde al orquestador y NO la ejecuté.

## Incidencias / handoff

- Fallos nuevos: ninguno. No se modificó `src/`, `tests/` ni `scripts/`.
- Nota de entorno: `src/mailquery.egg-info` (3.0.0a9) y `build/` aparecieron en el worktree durante la sesión
  (no creados por este runner); el venv principal permanece en 3.0.0a8.

## Logs (fuera de checkout, dir `/tmp/mplan-plugins-agnosticos-y-telemetria/`)

- `runner-b4-suite.log`, `runner-b4-suite-v.log`, `runner-b4-cov.log`, `runner-b4-cov.console.log`, `runner-b4-packaging.log`
