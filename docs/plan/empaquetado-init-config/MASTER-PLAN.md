# Plan — Empaquetado de recursos, instaladores de harness, `init` y `config`

- **Especificaciones:** `docs/changes/empaquetado-e-instaladores-harness.md` (AC-146…AC-151) y `docs/changes/init-y-config-cli.md` (AC-152…AC-161).
- **Rama de unidad:** `feature/empaquetado-init-config`, creada desde `develop`.
- **Archivos del plan:** reglas para subagentes en [`RULES.md`](RULES.md); trazabilidad en [`TRACEABILITY.md`](TRACEABILITY.md); decisiones, riesgos y respuestas del dueño en [`DECISIONS.md`](DECISIONS.md); registro de ejecución en [`LOG.md`](LOG.md); evidencia en `evidence/M<NN>.md`; notas de relevo y propuestas en `work/`.

## Validación

- **Veredicto del plan:** listo (fecha 2026-12-06, revisiones ejecutadas 2)
- **Aprobación:** aprobado por Ariel Dayler Salazar Hinojosa el 2026-12-06
- **Veredicto de implementación:** no verificado (fecha —, revisiones ejecutadas —)

## Preguntas sin resolver

Ninguna.

## Leyenda

⚪ pendiente · 🟡 en progreso · 🟢 completado · 🔴 bloqueado

## Milestones

**Tabla: Milestones del plan**

| Milestone | Estado | Depende de | Unidad que completa | ACs | Ola | Lote |
|---|---|---|---|---|---|---|
| [M01 — Recursos embebidos en el wheel](M01-recursos-embebidos.md) | 🟢 | — | — (contribuye a `empaquetado-e-instaladores-harness`) | AC-146 | 1 | 1 |
| [M02 — Comandos `mcp install` y `skill install`](M02-comandos-mcp-skill-install.md) | 🟢 | M01 | — (contribuye a `empaquetado-e-instaladores-harness`) | AC-147, AC-148, AC-149, AC-150 | 2 | 1 |
| [M03 — Deprecación de scripts de instalación](M03-deprecacion-scripts-y-docs-empaquetado.md) | ⚪ | M02 | — (contribuye a `empaquetado-e-instaladores-harness`) | AC-151 (scripts) | 3 | 1 |
| [M04 — Docs de empaquetado/harness y promoción de `skill`](M04-docs-empaquetado-y-promocion-skill.md) | ⚪ | M02 | `empaquetado-e-instaladores-harness` (junto con M03) | AC-151 (docs) | 3 | 1 |
| [M05 — Escritor atómico y validador de `config.toml`](M05-escritor-atomico-config.md) | ⚪ | M01 | — (contribuye a `init-y-config-cli`) | AC-155 (núcleo) | 4 | 2 |
| [M06 — `mailboxes --text`/`--account` y exclusión MCP](M06-mailboxes-texto-y-cuenta.md) | ⚪ | M04 | — (contribuye a `init-y-config-cli`) | AC-152, AC-161 (parcial: MCP `mailboxes`) | 4 | 2 |
| [M07 — Comando `mailquery config`](M07-comando-config.md) | ⚪ | M05, M06 | — (contribuye a `init-y-config-cli`) | AC-153, AC-154, AC-155 (CLI), AC-160 (parcial: `config`) | 5 | 2 |
| [M08 — Asistente `mailquery init`](M08-asistente-init.md) | ⚪ | M02, M05, M07 | — (contribuye a `init-y-config-cli`) | AC-156, AC-157, AC-158, AC-159, AC-160 (parcial: `init`) | 6 | 3 |
| [M09 — Versión `3.0.0a7`, verificación MCP y docs `init`/`config`](M09-version-mcp-y-docs-init-config.md) | ⚪ | M06, M07, M08 | `init-y-config-cli` | AC-161 (completo) | 7 | 3 |

## Dependencias y olas

**Figura: Grafo de dependencias**

```mermaid
graph LR
  M01 --> M02
  M02 --> M03
  M02 --> M04
  M01 --> M05
  M04 --> M06
  M05 --> M07
  M06 --> M07
  M02 --> M08
  M05 --> M08
  M07 --> M08
  M06 --> M09
  M07 --> M09
  M08 --> M09
```

- **Ola 1:** M01 (secuencial).
- **Ola 2:** M02 (secuencial).
- **Ola 3:** M03 y M04 (**en paralelo**, ámbitos de escritura disjuntos; juntos cierran la implementación de `empaquetado-e-instaladores-harness`).
- **Ola 4:** M05 y M06 (**en paralelo**, ámbitos de escritura disjuntos).
- **Ola 5:** M07 (secuencial).
- **Ola 6:** M08 (secuencial).
- **Ola 7:** M09 (secuencial; cierra la implementación de `init-y-config-cli`).

## Propiedad de archivos

- **M01:** `pyproject.toml`, `src/mailquery/resources.py`, `src/mailquery/data/__init__.py`, `src/mailquery/data/config.example.toml`, `src/mailquery/data/SKILL.md`, `tests/test_packaging.py`.
- **M02:** `src/mailquery/harness_install.py`, `src/mailquery/cli_help.py`, `src/mailquery/cli.py`, `tests/test_harness_install.py`.
- **M03:** `scripts/install.sh`, `scripts/install.ps1`, `scripts/install.bat`, `skills/install.sh`, `skills/install.ps1`, `tests/test_install_scripts.py`.
- **M04:** `src/mailquery/cli.py`, `src/mailquery/data/SKILL.md`, `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `skills/README.md`, `docs/INTERFACES.md`, `tests/test_harness_docs.py`, `tests/test_integration.py`.
- **M05:** `src/mailquery/config_writer.py`, `tests/test_config_writer.py`.
- **M06:** `src/mailquery/mailboxes_text.py`, `src/mailquery/mcp_server.py`, `src/mailquery/cli.py`, `tests/test_mailboxes_cli.py`.
- **M07:** `src/mailquery/config_cli.py`, `src/mailquery/cli_help.py`, `src/mailquery/cli.py`, `tests/test_config_cli.py`.
- **M08:** `src/mailquery/init_wizard.py`, `src/mailquery/cli_help.py`, `src/mailquery/cli.py`, `tests/test_init_wizard.py`.
- **M09:** `src/mailquery/__init__.py`, `src/mailquery/cli.py`, `src/mailquery/data/SKILL.md`, `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`, `tests/test_harness_docs.py`, `tests/test_integration.py`.
- **Orquestador (documentos compartidos):** los listados en `RULES.md`.

## Fases del plan maestro

**Tabla: Fases del plan maestro**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | Unidades de cambio aprobadas y confirmadas en `develop`, plan validado y aprobado por el dueño, línea base tomada, sonda de infraestructura, rama `feature/empaquetado-init-config` creada | ⚪ |
| 1 Implementación | Olas 1 a 7 (M01 a M09) | ⚪ |
| 2 Integración | Lotes 1 a 3 cerrados, verificación independiente local, conciliación de ambas unidades en orden de IDs, PR único a `develop`, matriz CI verde | ⚪ |
| 3 Cierre | Estado de ambas unidades `conciliado`, comprobaciones manuales/smoke si aplica, merge a `develop` según `--merge` | ⚪ |

## Lotes e integración

**Tabla: Lotes de integración**

| Lote | Milestones | Rama de integración | Corridas CI esperadas |
|---|---|---|---|
| 1 | M01, M02, M03, M04 | `feature/empaquetado-init-config-batch-1` | 1 (PR intermedio a `develop`) |
| 2 | M05, M06, M07 | `feature/empaquetado-init-config-batch-2` | 1 (actualización del PR) |
| 3 | M08, M09 | `feature/empaquetado-init-config-batch-3` | 1 (push final tras verificación local y doble conciliación) + 1 post-merge en `develop` |

**Tabla: Presupuesto de integración**

| Escenario | PRs | Corridas de matriz | Jobs (15 por corrida) |
|---|---|---|---|
| Este plan (3 lotes, 1 PR) | 1 | 4 (3 en PR + 1 post-merge) | 60 |
| Un PR por milestone | 9 | 18 (9 en PR + 9 post-merge) | 270 |

- **Integración:** cada milestone se integra con `--no-ff` en su rama de lote cuando su compuerta local está verde; al cerrar el lote, la rama de lote se integra con `--no-ff` en `feature/empaquetado-init-config`. Ningún milestone abre PR propio.
- **Lotes intermedios (1 y 2):** tras integrar el lote en `feature/empaquetado-init-config`, el orquestador hace push para abrir/actualizar el único PR hacia `develop` y obtener señal temprana de CI multiplataforma (12 jobs de `test-suite` + 3 jobs de `install-scripts` = 15 jobs por corrida).
- **Lote final (3) y conciliación:** antes del push final al PR, el orquestador ejecuta verificación independiente de la implementación en `feature/empaquetado-init-config`, corrige bloqueantes y ejecuta `docs/assets/reconciler-brief.md` en dos commits consecutivos en orden estricto de IDs: primero `docs/changes/empaquetado-e-instaladores-harness.md` (`RF-101…RF-103`, `ADR-54`, `AC-146…AC-151`) y después `docs/changes/init-y-config-cli.md` (`RF-104…RF-106`, `ADR-55`, `AC-152…AC-161`). Luego hace un único push al PR.
- **CI:** `.github/workflows/tests.yml` ya dispara solo en `push`/`pull_request` a `develop`, con `concurrency: cancel-in-progress: true` y `timeout-minutes` ajustados (`20` y `15`). No requiere cambios.
- **Versión del paquete:** `mailquery.__version__` pasa de `3.0.0a6` a `3.0.0a7` únicamente en M09 (según `init-y-config-cli.md`). No se crean tags ni releases ni se hace merge a `main`.

## Compuertas

- **Milestone:** suite local sin regresiones frente a la línea base (`python3 scripts/run-test.py suite <log>`), grupos del milestone verdes por separado (`python3 scripts/run-test.py one <target>`), cobertura de módulos tocados verificada (`python3 scripts/run-test.py cov <log> --include=<paths>`), `verify-milestone.py` sin violaciones de límites (`src/ <= 800`, `tests/ <= 1050`, legacy sin crecimiento, `<= 120` chars, anidamiento `<= 4`), evidencia en `evidence/M<NN>.md`, propuestas en `work/M<NN>-proposals.md`, telemetría dentro de límites.
- **Lote:** diff acumulado dentro de los ámbitos de escritura declarados, integración `--no-ff`, CI verde en PR para lotes 1 y 2; en lote 3, verificación independiente local + conciliación de ambas unidades + `doc_14`/`doc_15` verdes antes del push final y matriz CI verde.
- **Fase:** todos los AC-146…AC-161 con evidencia, documentación libre de textos obsoletos (`CL-06` de ambas unidades), compuerta read-only (`tests/test_readonly.py`) verde, ambas unidades en estado `conciliado`.

## Protocolo de lanzamiento

1. **Antes de lanzar.** No se lanza ningún milestone mientras el veredicto del plan no sea `listo`, "Preguntas sin resolver" no esté vacía, las unidades de cambio no estén confirmadas en `develop` y el dueño no haya registrado su aprobación (`/mplan --approve`). El orquestador verifica dependencias, ejecuta la sonda de infraestructura antes de M01, resetea el worktree del milestone al tip del lote y entrega el commit base y la línea base de la suite.
2. **Contexto.** Cada subagente recibe únicamente `AGENTS.md` (si el harness no lo precargó), `docs/plan/empaquetado-init-config/RULES.md` y su archivo `M<NN>-<slug>.md` (más `work/M<NN>-handoff.md` en relanzamientos).
3. **Entregables.** Commits en `feature/empaquetado-init-config-m<NN>`, `evidence/M<NN>.md`, `work/M<NN>-proposals.md`, `work/M<NN>-handoff.md` (si aplica) y mensaje final índice de como máximo 60 líneas.
4. **Semáforos.** Solo el orquestador edita `MASTER-PLAN.md`, `TRACEABILITY.md`, `DECISIONS.md`, `LOG.md`, `docs/tests/*` y `docs/changes/*`. El subagente actualiza únicamente las luces de fase de su propio `M<NN>-<slug>.md` y propone la transición en su mensaje final.
5. **Cierre de milestone.** El orquestador revisa telemetría (`session-telemetry.py`), `verify-milestone.py`, evidencia, aplica propuestas de documentos compartidos, integra `--no-ff` en la rama del lote y sincroniza tabla de milestones, trazabilidad y `LOG.md`.
6. **Defectos y vacíos.** Un defecto detectado tras el cierre devuelve el milestone a 🟡 y se registra en `LOG.md`. Toda contradicción o hueco vuelve al orquestador antes de improvisar; las respuestas del dueño se anotan en `DECISIONS.md`.
