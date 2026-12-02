# Plan — Filtro disyuntivo de cuerpo `--text-any` en `search`

- **Especificación:** `docs/changes/search-text-any.md` (unidad `search-text-any`; base PRD 2.17; paquete `3.0.0`, menor).
- **Rama base:** `develop` (commit de referencia `4dcb1a4`).
- **Rama de unidad:** `feature/search-text-any`, creada desde `develop`.
- **Archivos del plan:** reglas de subagentes en [REGLAS.md](REGLAS.md); trazabilidad en [TRAZABILIDAD.md](TRAZABILIDAD.md); decisiones, riesgos y respuestas del dueño en [DECISIONES.md](DECISIONES.md); bitácora de ejecución en [BITACORA.md](BITACORA.md); evidencia en `evidence/M<NN>.md`; notas de relevo y propuestas en `work/`.

## Validation

- **Plan verdict:** ready (date 2026-12-02, reviews run 3)
- **Approval:** approved by Ariel Salazar Hinojosa on 2026-12-02
- **Implementation verdict:** verified (date 2026-12-02, reviews run 1; 0 blocking, 2 non-blocking fixed — I-01: `?` parity added to UT-SR-25.02 and catalog/brief wording corrected; I-02: three DOC-27 docstrings wrapped to ≤120 chars; reviewer peak context 158k > 150k accepted with no remaining work, see D-07 and BITACORA)

## Unresolved questions

None.

## Leyenda

⚪ pendiente · 🟡 en progreso · 🟢 hecho · 🔴 bloqueado

## Milestones

**Tabla: Milestones del plan**

| Milestone | Estado | Unidad que completa | Depende de | ACs | Ola | Lote |
|---|---|---|---|---|---|---|
| [M01 — Núcleo de `--text-any` en `search`](M01-nucleo-search-text-any.md) | 🟢 | Contribuye a `search-text-any` | — | AC-129, AC-130, AC-131, AC-132 | 1 | 1 |
| [M02 — CLI `--text-any`, ayuda y MCP `text_any`](M02-cli-ayuda-mcp-text-any.md) | 🟢 | Completa `search-text-any` (junto con M01 y M03) | M01 | AC-133 (CLI, ayuda, MCP) | 2 | 1 |
| [M03 — Documentación consumidora y `DOC-27`](M03-docs-consumidoras-text-any.md) | 🟢 | Contribuye a `search-text-any` | — | AC-133 (READMEs y skill) | 1 | 1 |

## Dependencias y olas

**Figura: Grafo de dependencias**

```mermaid
graph LR
  M01["M01: Núcleo search.py"] --> M02["M02: CLI, ayuda y MCP"]
  M03["M03: READMEs, skill y DOC-27"]
```

- **Ola 1 (en paralelo):** M01 y M03. Alcances de escritura completamente disjuntos; cada uno corre en su propio worktree.
- **Ola 2 (secuencial tras M01):** M02. Requiere `Filters.text_any` y el motor de escaneo de M01 para pruebas integradas de CLI y MCP.

## Propiedad de archivos

- **M01:** `src/mailquery/search.py`, `src/mailquery/search_filters.py` (nuevo), `tests/test_search_text_any.py` (nuevo), `docs/plan/search-text-any/M01-nucleo-search-text-any.md`, `docs/plan/search-text-any/evidence/M01.md`, `docs/plan/search-text-any/work/M01-handoff.md`, `docs/plan/search-text-any/work/M01-proposals.md`.
- **M02:** `src/mailquery/cli.py`, `src/mailquery/cli_help.py` (nuevo), `src/mailquery/mcp_server.py`, `tests/test_mcp_text_any.py` (nuevo), `tests/test_cli.py` (actualización puntual in-place sin crecer), `docs/plan/search-text-any/M02-cli-ayuda-mcp-text-any.md`, `docs/plan/search-text-any/evidence/M02.md`, `docs/plan/search-text-any/work/M02-handoff.md`, `docs/plan/search-text-any/work/M02-proposals.md`.
- **M03:** `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `tests/test_packaging.py`, `tests/test_integration.py` (actualización puntual in-place de `DOC-25.02` sin crecer), `docs/plan/search-text-any/M03-docs-consumidoras-text-any.md`, `docs/plan/search-text-any/evidence/M03.md`, `docs/plan/search-text-any/work/M03-handoff.md`, `docs/plan/search-text-any/work/M03-proposals.md`.
- **Orquestador (documentos compartidos):** todos los listados en [REGLAS.md](REGLAS.md) (`MASTER-PLAN.md`, `REGLAS.md`, `TRAZABILIDAD.md`, `DECISIONES.md`, `BITACORA.md`, `docs/changes/search-text-any.md`, `docs/tests/*`, `docs/prd/*`).

## Fases del plan maestro

**Tabla: Fases del plan maestro**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | Commit en `develop` de `docs/changes/search-text-any.md` aprobada (`RF-97`, `AC-129`…`AC-133`), sonda de infraestructura, línea base de suite, creación de `feature/search-text-any` y `feature/search-text-any-batch-1`, entradas `[pendiente]` en `docs/tests/` | 🟢 |
| 1 Implementación | Olas 1 y 2 (M01, M03, M02) | 🟢 |
| 2 Integración | Cierre de Lote 1 en `feature/search-text-any`, PR único a `develop`, matriz CI verde | 🟡 |
| 3 Cierre | Estado `implementado` en `docs/changes/search-text-any.md`, conciliación del PRD (`docs(prd): reconcile search-text-any`) en la rama de unidad, verificación independiente, merge según `--merge` | ⚪ |

## Lotes e integración

**Tabla: Lotes de integración**

| Lote | Milestones | Rama de integración | Corridas CI esperadas (PR) |
|---|---|---|---|
| 1 | M01, M03, M02 | `feature/search-text-any-batch-1` | 1 |

**Tabla: Presupuesto de integración**

| Escenario | PRs | Corridas de matriz (PR / total con merge) | Jobs (PR / total) |
|---|---|---|---|
| Este plan (1 lote de 3 milestones) | 1 | 1 / 2 | 15 / 30 |
| 1 PR por milestone | 3 | 3 / 6 | 45 / 90 |

- **CI existente:** `.github/workflows/tests.yml` ya dispara solo en `push`/`pull_request` hacia `develop` (con `paths-ignore: ['docs/**', '**/*.md']`), define `concurrency: cancel-in-progress: true`, `timeout-minutes: 20` (`test-suite`, 12 jobs: 3 OS × Python 3.11–3.14) y `timeout-minutes: 15` (`install-scripts`, 3 jobs), sumando 15 jobs por corrida. Los push a ramas de milestone o lote no disparan CI. No se planifica ningún cambio al workflow.
- **Flujo de ramas:** `feature/search-text-any` nace de `develop`; `feature/search-text-any-batch-1` nace de `feature/search-text-any`; cada milestone `feature/search-text-any-m<NN>` nace del tip del lote y se integra en él con `--no-ff` cuando su compuerta local está verde (sin PR por milestone). Al cerrar el lote, `feature/search-text-any-batch-1` se integra en `feature/search-text-any` con `--no-ff` y se abre/actualiza un único PR hacia `develop`.
- **Versión del paquete y restricciones:** no cambia `__version__` (la unidad se suma a `3.0.0` sin publicar en `develop`). Sin tags, releases ni merges a `main`.

## Compuertas

- **Milestone:** suite local sin fallos nuevos frente a la línea base, casos del milestone en verde en solitario, cobertura ≥ 85 % en módulos tocados, `git diff --check` limpio, archivos legacy (`search.py`, `cli.py`) sin crecer en líneas, evidencia en `evidence/M<NN>.md` y propuestas en `work/M<NN>-proposals.md` cometidas en la rama del milestone.
- **Lote:** diff acumulado dentro de los alcances de escritura, integración `--no-ff` en `feature/search-text-any`, matriz completa verde en el PR (15/15 jobs), URL de corrida registrada en [BITACORA.md](BITACORA.md).
- **Fase:** todos los ACs (`AC-129`…`AC-133`) con evidencia, documentación consumidora sin referencias obsoletas (`CL-06`), pruebas de solo lectura (`tests/test_readonly.py`), `doc_14` y `doc_15` en verde, unidad `search-text-any` actualizada y conciliada antes del merge final a `develop`.

## Protocolo de lanzamiento

1. **Antes de lanzar:** ningún milestone se lanza salvo que `Plan verdict` sea `ready`, `Unresolved questions` esté vacía y `Approval` esté aprobada por el dueño. Antes del primer milestone el orquestador verifica que `docs/changes/search-text-any.md` aprobada esté cometida en `develop`, ejecuta la sonda de infraestructura (`CLAUDE.md`), toma la línea base de la suite, crea las ramas de unidad y lote, registra los casos `[pendiente]` en `docs/tests/` y prepara un worktree limpio en el tip del lote por milestone activo.
2. **Contexto del subagente:** el orquestador entrega únicamente el brief del milestone (`M<NN>-*.md`) y [REGLAS.md](REGLAS.md), más el commit base y la línea base de la suite. El subagente lee `CLAUDE.md`, [REGLAS.md](REGLAS.md) y su brief enteros, y luego solo los rangos citados. Nunca lee `MASTER-PLAN.md` ni la especificación completa.
3. **Entregables del subagente:** commits en `feature/search-text-any-m<NN>`, evidencia en `evidence/M<NN>.md`, propuestas para documentos compartidos en `work/M<NN>-proposals.md`, nota de relevo en `work/M<NN>-handoff.md` (si aplica) y mensaje final índice de ≤ 60 líneas.
4. **Semáforos:** el subagente actualiza solo la tabla de fases de su propio brief y propone la transición en su mensaje final. Solo el orquestador actualiza `MASTER-PLAN.md`, `TRAZABILIDAD.md`, `DECISIONES.md`, `BITACORA.md`, `docs/changes/search-text-any.md` y `docs/tests/*`.
5. **Cierre de milestone:** el orquestador audita telemetría (`scripts/session-telemetry.py`), verifica compuertas, `git diff --stat` y límites de líneas, aplica las propuestas a documentos compartidos, integra con `--no-ff` en la rama del lote y sincroniza tabla de milestones, trazabilidad y bitácora.
6. **Defectos y brechas:** un defecto tras el cierre devuelve el milestone a 🟡 y se anota en [BITACORA.md](BITACORA.md). Contradicciones o vacíos se devuelven al orquestador antes de improvisar; las respuestas del dueño se registran en [DECISIONES.md](DECISIONES.md).
