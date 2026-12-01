# Reglas de subagentes — search-max-age

**Límites:** rigen los valores por defecto de `CLAUDE.md` (`whole-read-lines: 300`, `range-lines: 200`, `output-lines: 60`, `final-message-lines: 60`, `tool-call-budget: 100`, `peak-context-tokens: 150000`, `relaunch-split: 2`, `relaunch-stop: 3`), sin excepciones.

## Ramas y worktrees

- Rama de milestone: `feature/search-max-age-m<NN>`, creada desde la punta de `feature/search-max-age-batch-1`, nunca desde `develop`.
- Worktree: `/tmp/mailquery-wt/m<NN>` (fuera del repositorio), uno por milestone activo, reiniciado a la punta del lote antes de lanzar.
- El subagente nunca hace merge, push ni abre PRs.

## Documentos compartidos

Escritos únicamente por el orquestador; el subagente propone cambios en `docs/plan/search-max-age/work/M<NN>-proposals.md`:

- `docs/plan/search-max-age/MASTER-PLAN.md`, `RULES.md`, `TRACEABILITY.md`, `DECISIONS.md` y `LOG.md`
- `docs/changes/search-max-age.md`
- `docs/prd/*`
- `docs/tests/TEST-CATALOG.md`, `docs/tests/acceptance-matrix.md`, `docs/tests/search.md`, `docs/tests/cli-config.md`, `docs/tests/mcp-server.md`, `docs/tests/docs-packaging.md`, `docs/tests/retired.md`

## Directorio de logs

`/tmp/mailquery-plan-logs/search-max-age/` (fuera de todo checkout; crear con `mkdir -p` antes de redirigir salidas largas).

## Formas de comandos

En `zsh` / `bash` (macOS/Linux), usar siempre el intérprete del entorno virtual del repositorio (que incluye `css-inline` y `coverage`, accesible desde cualquier worktree):

```bash
PYTHON="$(git rev-parse --git-common-dir)/../.venv/bin/python"
```

- **Suite completa con log:** `mkdir -p /tmp/mailquery-plan-logs/search-max-age && "$PYTHON" -B -m unittest discover -s tests -t . > /tmp/mailquery-plan-logs/search-max-age/m<NN>-suite.log 2>&1; ec=$?; echo "exit=$ec"; tail -n 25 /tmp/mailquery-plan-logs/search-max-age/m<NN>-suite.log`
- **Un grupo de tests en solitario:** `"$PYTHON" -B -m unittest discover -s tests -t . -v -k <patron>`
- **Cobertura de módulos tocados:** `"$PYTHON" -B -m coverage run -m unittest discover -s tests -t . > /tmp/mailquery-plan-logs/search-max-age/m<NN>-cov.log 2>&1 && "$PYTHON" -m coverage report --include="<rutas separadas por coma>"`
- **Espacios y diff contra la base del lote:** `git diff --check feature/search-max-age-batch-1...HEAD && git diff --stat feature/search-max-age-batch-1...HEAD`

## Evidencia bruta

Escrita por el subagente en `docs/plan/search-max-age/evidence/M<NN>.md` (commiteada en su rama) y resumida en su mensaje final (≤ 60 líneas), con propuestas sobre documentos compartidos en `docs/plan/search-max-age/work/M<NN>-proposals.md`:

- Comando, código de salida y línea resumen de la suite completa, con el commit.
- Comando y línea resumen de cada grupo de tests del milestone ejecutado en solitario.
- Goldens creados o modificados y el motivo, o "ninguno".
- Tests nuevos con su ID y el AC que cubren (y tests retirados o actualizados, si aplica).
- Salida de `git diff --check` y `git diff --stat` contra la base del lote.
- Cobertura (líneas y ramas) de los módulos tocados.
- Riesgos, deuda aceptada, decisiones aplicadas y pendientes.

## Redacción

La evidencia y los logs copiados nunca contienen datos personales reales del equipo (correos reales, rutas absolutas con el nombre de usuario si se pueden evitar, ni volcados de buzones reales); los tests usan solo fixtures y directorios temporales.

## Tests

- Framework: únicamente `unittest` de la biblioteca estándar (sin `pytest` en dependencias).
- Nombres: `test_<grupo>_<caso>_<descripcion>` en minúsculas con `_` (p. ej. `test_ut_cfg_08_01_default_max_age`).
- Aislamiento: ningún test usa `~/.mailquery` ni el `HOME` real; todo subproceso fija `HOME` (y `USERPROFILE` en Windows) a un directorio temporal.
- Comentarios en `src/`: siguen `CLAUDE.md` (nunca citar PRD, RF, AC, ADR ni planes en `src/`; solo `tests/` puede citar IDs del PRD y del catálogo de tests).
