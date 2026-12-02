# Reglas de subagentes — `search-text-any`

**Límites:** aplican los límites de `CLAUDE.md` (`whole-read-lines=300`, `range-lines=200`, `output-lines=60`, `final-message-lines=60`, `tool-call-budget=100`, `peak-context-tokens=150000`, `relaunch-split=2`, `relaunch-stop=3`, y límites de líneas Python: `src/` 800, `tests/` 1050, línea 120, anidamiento 4; archivos legacy sobre tope no crecen), más `test-retries=5` (reintentos de corrección por caso de test que falla en el bucle local).

## Ramas y worktrees

- Rama de milestone: `feature/search-text-any-m<NN>`, creada desde el tip de `feature/search-text-any-batch-1`, nunca desde `develop`.
- Worktree: `.worktrees/m<NN>` dentro del checkout principal (excluido por `.git/info/exclude`; el sandbox de la sesión no permite escribir fuera del repositorio), uno por milestone activo, reiniciado al tip del lote. El subagente trabaja con ese worktree como directorio actual.
- El subagente nunca hace merge, push ni abre PRs.

## Documentos compartidos

Escritos solo por el orquestador; el subagente propone cambios en `docs/plan/search-text-any/work/M<NN>-proposals.md`:

- `docs/plan/search-text-any/MASTER-PLAN.md`, `REGLAS.md`, `TRAZABILIDAD.md`, `DECISIONES.md`, `BITACORA.md`
- `docs/changes/search-text-any.md`
- `docs/tests/TEST-CATALOG.md`, `docs/tests/acceptance-matrix.md`, `docs/tests/search.md`, `docs/tests/mcp-server.md`, `docs/tests/docs-packaging.md`
- `docs/prd/*` (se concilia en la fase 3 del plan, fuera de los milestones de código)

## Directorio de logs

Fuera de todo checkout (el orquestador crea el directorio antes del lanzamiento):

- **Windows (PowerShell):** `$env:TEMP\mailquery-plan-logs\search-text-any`
- **macOS / Linux (bash/zsh):** `/tmp/mailquery-plan-logs/search-text-any`

## Formas de comando y bucle de pruebas

Nota de plataforma: `scripts/run-test.py` usa `fcntl` (solo POSIX). Usa los comandos de tu sistema operativo.

- **Un test o grupo (bucle primario de desarrollo y corrección):**
  - macOS / Linux: `python3 scripts/run-test.py one discover -s tests -t . -k <patron>`
  - Windows (PowerShell): `python -B -m unittest discover -s tests -t . -k <patron>`
- **Suite completa (solo en la compuerta final del milestone):**
  - macOS / Linux: `python3 scripts/run-test.py suite /tmp/mailquery-plan-logs/search-text-any/m<NN>-suite.log`
  - Windows (PowerShell):
    ```powershell
    $log = "$env:TEMP\mailquery-plan-logs\search-text-any\m<NN>-suite.log"
    python -B -m unittest discover -s tests -t . *> $log; $rc = $LASTEXITCODE
    Write-Output "exit=$rc log=$log"
    Select-String -Path $log -Pattern '^(Ran \d+|OK|FAILED|FAIL:|ERROR:)' | Select-Object -First 40
    ```
- **Cobertura (compuerta final):**
  - macOS / Linux: `python3 scripts/run-test.py cov /tmp/mailquery-plan-logs/search-text-any/m<NN>-cov.log --include="<rutas>"`
  - Windows (PowerShell):
    ```powershell
    $log = "$env:TEMP\mailquery-plan-logs\search-text-any\m<NN>-cov.log"
    python -B -m coverage run -m unittest discover -s tests -t . *> $log; $rc = $LASTEXITCODE
    Write-Output "exit=$rc"
    python -m coverage report --include="<rutas>"
    ```
- **Verificación de diff y tope de líneas:**
  - `git diff --check feature/search-text-any-batch-1...HEAD`
  - `git diff --stat feature/search-text-any-batch-1...HEAD`
- **Bucle de pruebas:** ejecuta los casos del milestone uno a uno o por grupo. Ante un fallo, corrige y re-ejecuta solo ese caso (hasta `test-retries`); nunca corras la suite completa para depurar. Ejecuta la suite completa una vez en la compuerta final y depura cualquier regresión con ejecución puntual.

## Evidencia

Escrita y cometida por el subagente en `docs/plan/search-text-any/evidence/M<NN>.md` (e indexada en el mensaje final de ≤ 60 líneas), con propuestas de documentos compartidos en `docs/plan/search-text-any/work/M<NN>-proposals.md`:

- Comando, commit y línea resumen de la suite completa.
- Comando y conteo de cada grupo del milestone ejecutado en solitario.
- Goldens creados o modificados y motivo, o «ninguno».
- Nuevos tests con su ID y el AC que cubren.
- Salida de `git diff --check`, `git diff --stat` frente a la base del lote y conteo de líneas de los archivos Python tocados (demostrando que los archivos legacy no crecieron).
- Cobertura de los módulos tocados.
- Riesgos, deuda aceptada, decisiones aplicadas y pendientes.

## Redacción y privacidad

La evidencia y los logs copiados nunca incluyen datos reales de buzones, direcciones personales del usuario, rutas con secretos ni contenido de correo fuera de los fixtures sintéticos de `tests/`.

## Convenciones de pruebas

- Framework: solo `unittest` (sin `pytest` ni librerías externas de test).
- Nombres: `test_<grupo>_<caso>_<descripción>` en minúsculas con `_` (p. ej. `test_ut_sr_25_01_or_matches_any_term`).
- Comentarios/docstrings: los tests en `tests/` pueden citar IDs de requisitos del PRD/unidad y de casos del catálogo, pero nunca IDs de plan ni de milestone (`M01`, `M02`, `M03`). El código en `src/` no cita ningún documento ni ID (`CLAUDE.md`).
- Aislamiento: nunca tocar `HOME`, `USERPROFILE` ni `~/.mailquery` reales; todo subproceso fija `HOME` y `USERPROFILE` a directorios temporales. Sin red externa.
- Archivos nuevos: cuando un archivo de test existente supere 1,050 líneas (`tests/test_search.py`, `tests/test_cli.py`, `tests/test_mcp_server.py`), crear un módulo de test dedicado bajo `tests/` dentro del tope de 1,050 líneas.
