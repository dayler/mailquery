# Reglas de subagentes — warnings-costly-scan-grouping

**Límites:** aplican los valores por defecto de `CLAUDE.md` (`whole-read-lines: 300`, `range-lines: 200`, `output-lines: 60`, `final-message-lines: 60`, `tool-call-budget: 100`, `peak-context-tokens: 150000`, `relaunch-split: 2`, `relaunch-stop: 3`), además de los topes de código Python (`src/` ≤ 800 líneas, `tests/` ≤ 1.050 líneas, longitud ≤ 120 caracteres, anidación ≤ 4 niveles; archivos legados por encima del tope **no pueden crecer**).

## Ramas y worktrees

- Rama de milestone: `feature/warnings-costly-scan-grouping-m<NN>`, creada desde el tip de su rama de lote (`feature/warnings-costly-scan-grouping-batch-<k>`), nunca desde `develop` ni `main`.
- Worktree: `.worktrees/m<NN>` dentro del checkout principal (ignorado en `.gitignore`, o directorio temporal fuera del repositorio si el sandbox lo permite), uno por milestone activo, reiniciado al tip del lote y borrado inmediatamente tras fusionarse.
- El subagente nunca hace merge, push, rebase sobre `develop` ni abre PRs.

## Documentos compartidos

Escritos solo por el orquestador; el subagente propone cambios en `docs/plan/warnings-costly-scan-grouping/work/M<NN>-proposals.md`:

- `docs/plan/warnings-costly-scan-grouping/MASTER-PLAN.md`, `RULES.md`, `TRACEABILITY.md`, `DECISIONS.md`, `LOG.md`
- `docs/changes/warnings-costly-scan-grouping.md`
- `docs/tests/*` (`TEST-CATALOG.md`, `acceptance-matrix.md`, `log-output.md`, `search.md`, `mcp-server.md`, `docs-packaging.md`, `attachments-engine.md` y cualquier otro catálogo afectado)
- `docs/prd/*` (el PRD solo se edita al conciliar)

## Directorio de logs

Fuera de todo checkout: `%TEMP%\mq-plan-logs\warnings-costly-scan-grouping` en Windows o `/tmp/mq-plan-logs/warnings-costly-scan-grouping` en macOS/Linux.

## Comandos y bucle de pruebas

Nota de plataforma: `scripts/run-test.py` usa `fcntl` (solo POSIX). Usa la forma del shell activo:

- **Prueba o grupo único (bucle principal de desarrollo y corrección):**
  - POSIX (macOS/Linux): `python3 scripts/run-test.py one <módulo.Clase.test | discover -s tests -t . -k <patrón>>`
  - Windows PowerShell: `python -B -m unittest <módulo.Clase.test>` o `python -B -m unittest discover -s tests -t . -k <patrón>`
- **Suite completa (solo puerta final del milestone; salida al log):**
  - POSIX: `python3 scripts/run-test.py suite /tmp/mq-plan-logs/warnings-costly-scan-grouping/m<NN>-suite.log`
  - Windows PowerShell:
    ```powershell
    New-Item -ItemType Directory -Force "$env:TEMP\mq-plan-logs\warnings-costly-scan-grouping" | Out-Null
    $log = "$env:TEMP\mq-plan-logs\warnings-costly-scan-grouping\m<NN>-suite.log"
    python -B -m unittest discover -s tests -t . *> $log
    $rc = $LASTEXITCODE; "exit=$rc"; Select-String -Path $log -Pattern '^(FAIL|ERROR):|^Ran \d+ tests? in |^(OK|FAILED)' | Select-Object -Last 45
    ```
- **Cobertura de módulos tocados (puerta final):**
  - POSIX: `python3 scripts/run-test.py cov /tmp/mq-plan-logs/warnings-costly-scan-grouping/m<NN>-cov.log --include="<rutas>"`
  - Windows PowerShell:
    ```powershell
    $log = "$env:TEMP\mq-plan-logs\warnings-costly-scan-grouping\m<NN>-cov.log"
    python -B -m coverage run -m unittest discover -s tests -t . *> $log
    python -m coverage report --include="<rutas>"
    ```
- **Comprobación de diff y conteo de líneas (incluyendo líneas en blanco):**
  - `git diff --check <batch-branch>...HEAD && git diff --stat <batch-branch>...HEAD`
  - Conteo exacto de líneas: `python -c "import pathlib, sys; [print(len(pathlib.Path(p).read_text(encoding='utf-8').splitlines()), p) for p in sys.argv[1:]]" <archivos>`
- **Bucle de pruebas:** ejecutar primero los tests del milestone uno a uno; al fallar, corregir y re-ejecutar solo ese test (hasta `test-retries`, 5 por defecto). Nunca correr la suite completa para depurar un fallo. Correr la suite completa una vez en la puerta final.

## Evidencia

Escrita y commiteada por el subagente en `docs/plan/warnings-costly-scan-grouping/evidence/M<NN>.md` (e indexada en su mensaje final ≤ 60 líneas), junto con propuestas en `work/M<NN>-proposals.md`:

- Comando, código de salida y resumen de la suite completa, con el commit.
- Comando y conteo de cada grupo de tests del milestone ejecutado solo.
- Goldens creados o modificados y motivo, o "ninguno".
- Nuevos tests con su ID y el AC que cubre cada uno.
- Salida de `git diff --check` y `git diff --stat` contra la base del lote, más conteo exacto de líneas (incluyendo líneas en blanco) de archivos legados tocados.
- Cobertura de los módulos tocados.
- Riesgos, deuda aceptada, decisiones aplicadas e ítems pendientes.

## Redacción

La evidencia y los logs copiados nunca contienen datos reales de correo (asuntos, remitentes, destinatarios, cuerpos, rutas privadas de usuario ni credenciales), ni citas a documentos de plan en código fuente o comentarios (`CLAUDE.md`).

## Pruebas

- Framework: solo `unittest` de la biblioteca estándar (`python -B -m unittest`).
- Nomenclatura: `test_<grupo>_<caso>_<descripción>` en minúsculas (por ejemplo `test_ut_out_05_01_...`).
- Aislamiento: ningún test usa el `HOME`/`USERPROFILE` real ni `~/.mailquery` del usuario; todo subproceso fija `HOME` y `USERPROFILE` a un directorio temporal.
- Comentarios en tests (`tests/`): pueden citar IDs de requisitos del PRD/unidad (`RF-*`, `AC-*`) y de casos del catálogo (`UT-*`, `DOC-*`), nunca IDs de plan ni de milestone (`M01`, `D-01`).
- Comentarios en código (`src/`): describen únicamente comportamiento, entradas, salidas, invariantes o efectos; nunca citan PRD, specs, IDs de requisitos, milestones ni planes.
