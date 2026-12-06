# Reglas para subagentes — `empaquetado-init-config`

**Límites:** aplican los definidos en `AGENTS.md` (`whole-read-lines=300`, `range-lines=200`, `output-lines=60`, `final-message-lines=60`, `tool-call-budget=100`, `peak-context-tokens=150000`, `relaunch-split=2`, `relaunch-stop=3`; código Python `src/ <= 800`, `tests/ <= 1050`, archivos legacy sin crecimiento, longitud de línea `<= 120`, anidamiento `<= 4`). Sin sobreescrituras.

## Ramas y worktrees

- Rama de milestone: `feature/empaquetado-init-config-m<NN>`, creada desde el tip de su rama de lote (`feature/empaquetado-init-config-batch-<n>`), nunca desde `develop`.
- Worktree: `.worktrees/m<NN>` (ignorado en `.gitignore`), uno por milestone activo, reseteado al tip del lote y eliminado inmediatamente tras su merge.
- El subagente nunca hace merge, push ni abre PRs.

## Documentos compartidos

Escritos únicamente por el orquestador; el subagente propone cambios en `docs/plan/empaquetado-init-config/work/M<NN>-proposals.md`:

- `docs/plan/empaquetado-init-config/MASTER-PLAN.md`, `RULES.md`, `TRACEABILITY.md`, `DECISIONS.md`, `LOG.md`
- `docs/changes/empaquetado-e-instaladores-harness.md`
- `docs/changes/init-y-config-cli.md`
- `docs/tests/*` (catálogo, matriz de aceptación, definiciones de grupos)
- `docs/prd/*` (solo se modifica en la conciliación final)

## Directorio de logs

`/tmp/mailquery-plan-empaquetado-init-config-logs` (fuera de todo checkout; crear con `mkdir -p` si no existe).

## Formas de comandos y ciclo de pruebas

- **Prueba puntual / grupo (ciclo principal de desarrollo y arreglo):** `python3 scripts/run-test.py one <target>` (p. ej. `tests/test_harness_install.py` o `discover -s tests -t . -k ut_cli_23`).
- **Suite completa (solo compuerta final del milestone):** `python3 scripts/run-test.py suite /tmp/mailquery-plan-empaquetado-init-config-logs/m<NN>-suite.log`
- **Cobertura (compuerta final):** `python3 scripts/run-test.py cov /tmp/mailquery-plan-empaquetado-init-config-logs/m<NN>-cov.log --include=<paths>`
- **Verificación consolidada de cierre:** `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`
- **Revisión de diff:** `git diff --check <batch-branch>...HEAD && git diff --stat <batch-branch>...HEAD`
- **Ciclo de pruebas:** ejecutar primero el módulo o clase del milestone con `run-test.py one` (una llamada); bajar a un caso individual solo al depurar un fallo (arreglar y re-ejecutar ese caso hasta 5 intentos; nunca correr `suite` para depurar). Correr `suite` una sola vez en la compuerta final; si hay regresión, depurar con `one`.

## Higiene de herramientas

- Trabajar dentro del `cwd` del worktree asignado; no anteponer `cd <ruta> &&` en cada comando.
- Usar herramientas dedicadas de lectura, búsqueda y edición (en paralelo cuando sean independientes) en lugar de `grep`, `rg`, `sed`, `cat`, `head`, `tail`, `find` o `wc` por shell.
- Consolidar comprobaciones de cierre (límites de líneas, `git status --short`, `git diff --check`, `git diff --stat`) en una sola invocación de `verify-milestone.py`.
- **Comentarios en código:** cumplir estrictamente `AGENTS.md`: describir qué hace el código; nunca citar PRD, unidades de cambio, RF/AC/ADR, milestones ni planes en `src/`, `scripts/` o `pyproject.toml`. Solo `tests/` puede citar RF/AC/IDs de test.

## Evidencia

Escrita y confirmada por el subagente en `docs/plan/empaquetado-init-config/evidence/M<NN>.md` (e indexada en su mensaje final `<= 60` líneas), con propuestas en `docs/plan/empaquetado-init-config/work/M<NN>-proposals.md`:

- Comando y línea resumen de la suite completa, con el SHA del commit.
- Comando y línea resumen de cada grupo del milestone ejecutado por separado.
- Goldens creados o modificados y motivo, o "ninguno".
- Nuevos tests con su ID y el AC que cubren.
- Salida de `git diff --check`, `git diff --stat` contra la base del lote y resultado de `verify-milestone.py`.
- Cobertura de los módulos tocados.
- Riesgos, deuda aceptada, decisiones aplicadas e ítems pendientes.

## Redacción y privacidad

La evidencia y los extractos de logs nunca contienen correos reales, rutas personales del usuario, secretos, tokens ni salidas completas de la suite (solo línea resumen y, si hay fallos, sus líneas de fallo).

## Pruebas

- Framework: `unittest` exclusivamente (sin dependencias externas de test).
- Nombres de métodos: `test_<grupo>_<caso>_<descripción>` en minúsculas con `_` (p. ej. `test_ut_cli_23_01_mcp_install_default_text`).
- Aislamiento obligatorio: ningún test lee ni escribe el `HOME` o `~/.mailquery` real del usuario; todo subproceso fija `HOME` y `USERPROFILE` a un directorio temporal.
- Sin red externa; pruebas de scripts verifican sintaxis (`sh -n`, `shellcheck` si está disponible) y `--dry-run`/`--help` sobre `HOME` temporal.
- Diferencias de plataforma (p. ej. permisos `0600`/`0700` POSIX vs Windows): aserciones condicionales dentro del test (`sys.platform != "win32"`), sin saltar tests enteros innecesariamente.
