# Reglas de subagentes — plugins-agnosticos-y-telemetria

**Límites:** aplican los límites por defecto de `AGENTS.md` sin anulaciones (`whole-read-lines: 300`, `range-lines: 200`, `output-lines: 60`, `final-message-lines: 60`, `tool-call-budget: 100`, `peak-context-tokens: 150000`, `relaunch-split: 2`, `relaunch-stop: 3`, `evidence-max-lines: 35`, `subagent-prompt-lines: 25`) y los límites duros de código Python (`src/` ≤ 800 líneas, `tests/` ≤ 1.050 líneas, longitud de línea ≤ 120, anidamiento ≤ 4). La regla de no crecimiento aplica a **todo** archivo existente que ya supere su límite (`src/` > 800 líneas o `tests/` > 1.050 líneas —por ejemplo, `cli.py`, `search.py`, `output.py`, `attachments/engine.py`, `test_outlook.py`, `test_cli.py`, `test_search.py`, `test_integration.py`, `test_content_wiring.py`, `test_attachments.py`, `test_mcp_server.py`, `test_group_count.py`, `test_plugins.py`, `test_config.py`, `test_multidriver.py`, `test_fields.py`, `test_smoke.py`, `test_state.py`—): no pueden crecer ni añadir nuevas violaciones; los tests nuevos van siempre en módulos de test dedicados (≤ 1.050 líneas) y en archivos legados solo se actualizan o retiran aserciones obsoletas sin aumentar el conteo de líneas. Todo archivo nuevo bajo `src/mailquery/` o `src/mailquery_plugins/` debe cumplir ≤ 800 líneas.

## Ramas y worktrees

- Rama de unidad: `feature/plugins-agnosticos-y-telemetria` (creada desde `develop`).
- Rama de lote: `feature/plugins-agnosticos-y-telemetria-batch-<N>`.
- Rama de milestone: `feature/plugins-agnosticos-y-telemetria-m<NN>`, creada desde la punta de su rama de lote, nunca desde `develop`.
- Worktree: `.worktrees/m<NN>` (ignorado por git), uno por milestone activo, reseteado a la punta del lote y eliminado tras su merge.
- El subagente nunca hace merge, push ni abre PRs.

## Documentos compartidos

Escritos solo por el orquestador (o `scribe`); el subagente propone cambios en `work/M<NN>-proposals.md` y **nunca** modifica `work/execution-log.jsonl`:

- `docs/plan/plugins-agnosticos-y-telemetria/MASTER-PLAN.md`, `REGLAS.md`, `TRAZABILIDAD.md`, `DECISIONES.md`, `BITACORA.md`, `work/execution-log.jsonl`.
- `docs/changes/arquitectura-plugins-agnostica.md` y `docs/changes/telemetria-desarrollo.md`.
- `docs/tests/*.md` (catálogo de pruebas, `acceptance-matrix.md`, `retired.md`, `infrastructure.md`).
- `docs/prd/*.md` (actualizados únicamente al conciliar en el lote 5).

## Directorio de logs

`/tmp/mplan-plugins-agnosticos-y-telemetria` (fuera de todo checkout).

## Comandos y bucle de pruebas

- **Un test o grupo (bucle principal de desarrollo y corrección):** `python3 scripts/run-test.py one <target>`
- **Suite completa (solo puerta final en M16 y M18):** `python3 scripts/run-test.py suite /tmp/mplan-plugins-agnosticos-y-telemetria/m<NN>-suite.log`
- **Cobertura acotada por milestone (M01–M04, M09–M14a, M17):** `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m<NN>-cov.log --include=<rutas> -- <módulos-de-test>`
- **Cobertura global (M16 y M18):** `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m<NN>-cov.log` *(sin `--include`, usando `source = ["src/mailquery", "src/mailquery_plugins"]` de `pyproject.toml` igual que la CI).*
- **Verificación consolidada de cierre:** `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base <rama-lote> --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 --evidence docs/plan/plugins-agnosticos-y-telemetria/evidencia/M<NN>.md --evidence-max-lines 35 --proposals docs/plan/plugins-agnosticos-y-telemetria/work/M<NN>-proposals.md` (opcionalmente `--emit-evidence <ruta>` + `--cov-log <log>` antes del commit de evidencia para generar el borrador objetivo).
- **Comprobación de diff:** `git diff --check <rama-lote>...HEAD && git diff --stat <rama-lote>...HEAD`
- **Bucle de pruebas:** ejecutar primero el módulo o clase de tests del milestone con `one` (una llamada); bajar a un caso individual solo al depurar un fallo (máximo 5 intentos por test; nunca ejecutar `suite` para depurar).

## Higiene de herramientas

- Pasar el worktree por el parámetro `cwd`/`workdir` o ejecutar dentro del worktree asignado; no prefijar cada comando con `cd <ruta> && ...`.
- Usar herramientas dedicadas de lectura, búsqueda y edición en paralelo en lugar de `grep`, `rg`, `sed`, `cat`, `head`, `tail`, `find` o `wc` por shell.
- Consolidar las comprobaciones de cierre en una sola llamada de shell (`verify-milestone.py` + `git status --short && git diff --check`).

## Evidencia

Escrita y comprometida por el subagente en `evidencia/M<NN>.md` (**formato compacto obligatorio `≤ 35` líneas**, validado por `verify-milestone.py --evidence`, e indexada en su mensaje final ≤ 60 líneas), con propuestas a documentos compartidos en `work/M<NN>-proposals.md`. Campos obligatorios:

- `- **Git:** \`<rama-milestone>\` | base \`<sha-base>\``
- `- **one:** <N> tests OK (<tiempo>) — \`<módulos>\``
- `- **cov:** <X>% total (\`<mod>\` <Y>%)` o `diferida (<motivo>)` cuando aplique
- `- **suite:** <resumen o "no ejecutada (reservada a M16/M18)">`
- `- **ACs -> tests:**` (1 línea por AC con rangos compactos de IDs)
- `- **Goldens:** ninguno` (o lista breve con motivo)
- `- **Riesgos / deuda / decisiones / pendientes:** ninguno` (o viñetas de 1 línea)

Prohibido incluir tablas de `git diff --stat`, tablas de conteo de líneas Python, prosa por método de test, tablas línea-a-línea de cobertura o comandos largos repetidos.

## Redacción y privacidad

La evidencia y los logs copiados nunca incluyen datos reales de correo (direcciones personales, asuntos, rutas de usuario reales, contenido de mensajes ni variables de entorno privadas).

## Convenciones de pruebas

- Solo `unittest` de la biblioteca estándar; sin dependencias externas de test ni red externa.
- Aislamiento estricto: ningún test toca `~/.mailquery` ni el `HOME`/`USERPROFILE` real del usuario.
- Comentarios en `src/` y `scripts/` describen únicamente el comportamiento del código (nunca citan PRDs, UCs, planes, milestones ni tickets); solo `tests/` puede citar IDs del PRD (`RF-*`, `RNF-*`, `AC-*`, `ADR-*`) y del catálogo (`UT-*`, `TC-*`, `PKG-*`, `DOC-*`).
- Nombres de métodos: `test_<grupo>_<caso>_<descripción>` en minúsculas con `_`.
