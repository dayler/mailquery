# Reglas para subagentes — `paginacion-limites-y-config`

**Límites:** aplican los definidos en `AGENTS.md` (`whole-read-lines=300`, `range-lines=200`, `output-lines=60`, `final-message-lines=60`, `tool-call-budget=100`, `peak-context-tokens=150000`, `relaunch-split=2`, `relaunch-stop=3`; código Python `src/ <= 800`, `tests/ <= 1050`, archivos legacy por encima del límite sin ningún crecimiento, longitud de línea `<= 120`, anidamiento `<= 4`). Sin sobreescrituras.

## Ramas y worktrees

- Rama de milestone: `feature/paginacion-limites-y-config-m<NN>`, creada desde el tip de su rama de lote (`feature/paginacion-limites-y-config-batch-<n>`), nunca desde `develop`.
- Worktree: `.worktrees/m<NN>` (ignorado en `.gitignore`), uno por milestone activo, reseteado al tip del lote y eliminado tras su merge `--no-ff`.
- El subagente nunca hace merge, push ni abre PRs.

## Documentos compartidos

Escritos únicamente por el orquestador; el subagente entrega propuestas en `docs/plan/paginacion-limites-y-config/work/M<NN>-proposals.md`:

- `docs/plan/paginacion-limites-y-config/MASTER-PLAN.md`, `RULES.md`, `TRACEABILITY.md`, `DECISIONS.md`, `LOG.md`
- `docs/changes/paginacion-limites-y-config.md`
- `docs/tests/*` (catálogo, archivos de área, matriz de aceptación)
- `docs/prd/*` (solo se modifica en la conciliación final)

## Directorio de logs

`/tmp/mailquery-plan-paginacion-limites-y-config-logs` (fuera de todo checkout; crear con `mkdir -p` si no existe).

## Formas de comandos y ciclo de pruebas

- **Prueba puntual / grupo (ciclo principal de desarrollo y arreglo):** `python3 scripts/run-test.py one <target>` (p. ej. `tests/test_config_reorg.py` o `discover -s tests -t . -k ut_cfg_11`).
- **Suite completa (solo compuerta final del milestone):** `python3 scripts/run-test.py suite /tmp/mailquery-plan-paginacion-limites-y-config-logs/m<NN>-suite.log`
- **Cobertura (compuerta final):** `python3 scripts/run-test.py cov /tmp/mailquery-plan-paginacion-limites-y-config-logs/m<NN>-cov.log --include=<paths>`
- **Verificación consolidada de cierre:** `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`
- **Revisión de diff:** `git diff --check <batch-branch>...HEAD && git diff --stat <batch-branch>...HEAD`
- **Ciclo de pruebas:** ejecutar primero el módulo o clase del milestone con `run-test.py one` (una llamada); bajar a un caso individual solo al depurar un fallo (arreglar y re-ejecutar ese caso hasta 5 intentos; nunca correr `suite` para depurar). Correr `suite` una sola vez en la compuerta final; si hay regresión, depurar con `one`.

## Higiene de herramientas

- Trabajar dentro del `cwd` del worktree asignado; no anteponer `cd <ruta> &&` en cada comando.
- Usar herramientas dedicadas de lectura, búsqueda y edición (en paralelo cuando sean independientes) en lugar de `grep`, `rg`, `sed`, `cat`, `head`, `tail`, `find` o `wc` por shell.
- Consolidar comprobaciones de cierre en una sola invocación de `verify-milestone.py`.
- **Comentarios en código:** cumplir `AGENTS.md`: describir comportamiento, nunca citar PRD, unidades de cambio, `RF`/`AC`/`ADR`, tickets ni planes en `src/`, `scripts/` o `pyproject.toml`. Solo `tests/` puede citar `RF-*`, `AC-*` e IDs de `docs/tests/`.

## Evidencia

Escrita y confirmada por el subagente en `docs/plan/paginacion-limites-y-config/evidence/M<NN>.md` (indexada en su mensaje final `<= 60` líneas), con propuestas en `docs/plan/paginacion-limites-y-config/work/M<NN>-proposals.md`:

- Comando y línea resumen de la suite completa, con el SHA del commit.
- Comando y conteo de cada grupo del milestone corrido con `one`.
- Goldens creados o cambiados y motivo, o `"ninguno"`.
- Tests nuevos o modificados con su ID y el AC que cubren.
- Salida de `git diff --check` y `git diff --stat` frente a la base del lote.
- Cobertura de los módulos tocados (`cov`).
- Riesgos, deuda aceptada, decisiones aplicadas y pendientes.

## Redacción

Los archivos de evidencia y logs copiados nunca incluyen secretos ni rutas o datos de correo reales fuera de los fixtures sintéticos de prueba.

## Pruebas

- Framework: `unittest` estándar de Python; ejecución mediante `scripts/run-test.py` (con `discover -s tests -t .` y `-B`).
- Convención de nombres: `test_<grupo>_<caso>_<descripción>` en minúsculas con `_`.
- Aislamiento: todo test usa directorios temporales (`tempfile.TemporaryDirectory`) y fija `HOME` / `USERPROFILE` fuera del entorno del usuario; prohibido escribir fuera de `~/.mailquery` temporal (`tests/test_readonly.py` bloquea regresiones).
- Plataformas: diferencias entre macOS y Windows van como aserciones condicionales dentro del test.
