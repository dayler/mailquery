# Reglas de subagentes — search-matches

**Límites:** los de `CLAUDE.md` sin sobrescritura (`whole-read-lines: 300`, `range-lines: 200`, `output-lines: 60`, `final-message-lines: 60`, `tool-call-budget: 100`, `peak-context-tokens: 150000`, `relaunch-split: 2`, `relaunch-stop: 3`), más `test-retries: 5` (intentos de corrección y re-ejecución para un mismo test fallido).

## Ramas y worktrees

- Rama del milestone: `feature/search-matches-m<NN>`, creada desde el tip de `feature/search-matches-batch-1`, nunca desde `develop` ni `main`.
- Worktree: `.worktrees/m<NN>` dentro del checkout principal (ignorado en `.gitignore`, o directorio hermano fuera del repositorio si el sandbox lo permite), uno por milestone activo, reiniciado al tip del lote y borrado inmediatamente tras fusionarse.
- El subagente nunca hace merge, push ni abre PRs.

## Documentos compartidos

Escritos únicamente por el orquestador; el subagente propone cambios en `docs/plan/search-matches/work/M<NN>-proposals.md`:

- `docs/plan/search-matches/MASTER-PLAN.md`, `RULES.md`, `TRACEABILITY.md`, `DECISIONS.md`, `LOG.md`
- `docs/changes/search-matches.md`
- `docs/tests/TEST-CATALOG.md`, `docs/tests/acceptance-matrix.md`, `docs/tests/search.md`, `docs/tests/mcp-server.md`, `docs/tests/docs-packaging.md`
- `docs/prd/**` (solo al conciliar la unidad)

## Directorio de logs

Fuera de todo checkout: `%TEMP%\mailquery-plan-logs\search-matches\` en Windows (PowerShell) o `/tmp/mailquery-plan-logs/search-matches/` en macOS/Linux.

## Comandos y bucle de pruebas

- **POSIX (macOS/Linux):**
  - Un test o grupo (bucle principal): `python3 scripts/run-test.py one <módulo.Clase.método | discover -s tests -t . -k <patrón>>`
  - Suite completa (solo gate final): `python3 scripts/run-test.py suite /tmp/mailquery-plan-logs/search-matches/m<NN>-suite.log`
  - Cobertura (gate final): `python3 scripts/run-test.py cov /tmp/mailquery-plan-logs/search-matches/m<NN>-cov.log --include="<rutas>"`
- **Windows (PowerShell; `scripts/run-test.py` usa `fcntl` y no corre en Windows):**
  - Un test o grupo: `.venv\Scripts\python.exe -B -m unittest <módulo.Clase.método | discover -s tests -t . -k <patrón>>`
  - Suite completa (redirigida a log; mostrar solo línea `Ran ...`, `OK`/`FAILED` y fallos):
    `New-Item -ItemType Directory -Force "$env:TEMP\mailquery-plan-logs\search-matches" | Out-Null; .venv\Scripts\python.exe -B -m unittest discover -s tests -t . *> "$env:TEMP\mailquery-plan-logs\search-matches\m<NN>-suite.log"; $ec=$LASTEXITCODE; Select-String -Path "$env:TEMP\mailquery-plan-logs\search-matches\m<NN>-suite.log" -Pattern "^(Ran \d+|OK|FAILED|FAIL:|ERROR:)" | Select-Object -Last 42; Write-Output "exit=$ec"`
  - Cobertura (redirigida a log; mostrar solo tabla de cobertura):
    `.venv\Scripts\python.exe -B -m coverage run -m unittest discover -s tests -t . *> "$env:TEMP\mailquery-plan-logs\search-matches\m<NN>-cov.log"; .venv\Scripts\python.exe -B -m coverage report --include="<rutas>"`
- **Verificación de diff y tope de archivos legados:** `git diff --check feature/search-matches-batch-1...HEAD && git diff --stat feature/search-matches-batch-1...HEAD`
- **Bucle de pruebas:** ejecutar los tests del milestone de uno en uno (`one` o `-k`). Si uno falla, corregir y re-ejecutar solo ese test (hasta `test-retries`); nunca ejecutar la suite completa para depurar un fallo. Correr la suite completa una vez en el gate final; cualquier regresión se corrige con ejecuciones unitarias.

## Evidencia

Escrita y comprometida por el subagente en `docs/plan/search-matches/evidence/M<NN>.md` (e indexada en su mensaje final de ≤ 60 líneas), con propuestas en `docs/plan/search-matches/work/M<NN>-proposals.md`:

- Comando, conteo final y commit de la suite completa.
- Comando y conteo de cada grupo del milestone ejecutado en solitario.
- Conteo de líneas antes y después de cada archivo legado tocado (`output.py`, `search.py`, `cli.py`).
- Goldens creados o modificados y motivo, o "ninguno".
- Tests nuevos con su ID y el AC que cubren.
- Salida de `git diff --check` y `git diff --stat` respecto a la base del lote.
- Cobertura (líneas y ramas) de los módulos tocados.
- Riesgos, deuda aceptada, decisiones aplicadas y pendientes.

## Redacción (privacidad)

La evidencia y los fragmentos de log copiados nunca contienen rutas de correo real del usuario, correos personales, tokens, credenciales ni direcciones reales fuera de los fixtures sintéticos de `tests/`.

## Convenciones de pruebas

- Solo `unittest` (sin `pytest` ni librerías externas), sin red externa.
- Aislamiento estricto: ningún test toca `HOME`/`USERPROFILE` ni `~/.mailquery` del usuario; todo subproceso fija `HOME` y `USERPROFILE` a un directorio temporal.
- Nombres: `test_<grupo>_<caso>_<descripción>` en minúsculas con `_` (ejemplo: `test_ut_sr_25_01_maps_nfkd_indices`).
- Comentarios en `tests/`: pueden citar IDs de requisitos del PRD (`RF-*`, `AC-*`) y de casos de `docs/tests/`; nunca citan planes, milestones ni IDs provisionales una vez reservados los definitivos. En `src/` no se cita ningún documento ni ID.
- Archivos nuevos en `tests/`: ≤ 1.050 líneas, ≤ 120 caracteres por línea, ≤ 4 niveles de anidamiento. No hacer crecer archivos legados sobre el tope (`tests/test_search.py`, `tests/test_mcp_server.py`).
