# Plan — Contexto de coincidencia `--matches` en `search`

- **Spec:** `docs/changes/search-matches.md` (estado `aprobado`, IDs `RF-98`, `AC-134…AC-139`, paquete `3.0.0 (menor)`).
- **Rama de unidad:** `feature/search-matches`, creada desde `develop`.
- **Archivos del plan:** reglas de subagentes en [RULES.md](RULES.md); trazabilidad en [TRACEABILITY.md](TRACEABILITY.md); decisiones, riesgos y respuestas del dueño en [DECISIONS.md](DECISIONS.md); registro de ejecución en [LOG.md](LOG.md); evidencia en `evidence/M<NN>.md`; notas de relevo y propuestas en `work/`.

## Validación

- **Veredicto del plan:** listo (fecha 2026-12-02, revisiones ejecutadas 2: 1 inicial + 1 revalidación; `D-01` resuelto al aprobar `SPEC` con IDs definitivos `RF-98`, `AC-134…AC-139`, sin corrida adicional de `--check` por orden del dueño)
- **Aprobación:** aprobado por Ariel Salazar Hinojosa (2026-12-02)
- **Veredicto de la implementación:** verified (fecha 2026-12-03, revisiones ejecutadas 1 de 2; 0 bloqueantes, 5 no bloqueantes corregidos, 1 pregunta resuelta en D-10)

## Preguntas sin resolver

Ninguna.

## Leyenda

⚪ pendiente · 🟡 en curso · 🟢 hecho · 🔴 bloqueado

## Milestones

**Tabla: Milestones**

| Milestone | Estado | Depende de | Unidad | ACs | Ola | Lote |
|---|---|---|---|---|---|---|
| [M01 — Motor de contexto de coincidencia (`matches.py`) y rangos de cita (`output.py`)](M01-matches-engine.md) | 🟢 | — | contribuye a `search-matches` | AC-135, AC-136 (clasificación), AC-137 (URLs en ventana) | 1 | 1 |
| [M02 — Integración de `--matches` en CLI y núcleo de `search`](M02-cli-search-matches.md) | 🟢 | M01 | contribuye a `search-matches` | AC-134, AC-135, AC-136, AC-137, AC-138, AC-139 (`--group-by` y `--max-bytes`) | 2 | 1 |
| [M03 — Verificación del parámetro `matches` en el servidor MCP](M03-mcp-matches.md) | 🟢 | M02 | contribuye a `search-matches` | AC-139 (MCP) | 3 | 1 |
| [M04 — Documentación (`README.md`, `README.es.md`, `SKILL.md`) y verificación documental](M04-docs-matches.md) | 🟢 | M02 | completa `search-matches` (con M01–M03) | AC-139 (ayuda y documentación) | 3 | 1 |

## Dependencias y olas

**Figura: Grafo de dependencias**

```mermaid
graph LR
  M01 --> M02
  M02 --> M03
  M02 --> M04
```

- **Ola 1:** M01 (secuencial; define las primitivas puras de coincidencia y rangos de cita).
- **Ola 2:** M02 (secuencial; cablea CLI, validación previa y núcleo de `search`).
- **Ola 3:** M03 y M04 en paralelo (ambitos de escritura disjuntos; ambos dependen solo de M02).

## Propiedad de archivos

- **M01:** `src/mailquery/matches.py` (nuevo), `src/mailquery/output.py`, `tests/test_matches_engine.py` (nuevo), `docs/plan/search-matches/M01-matches-engine.md`, `docs/plan/search-matches/evidence/M01.md`, `docs/plan/search-matches/work/M01-handoff.md`, `docs/plan/search-matches/work/M01-proposals.md`.
- **M02:** `src/mailquery/cli_validation.py` (nuevo), `src/mailquery/search.py`, `src/mailquery/search_filters.py`, `src/mailquery/cli_help.py`, `src/mailquery/matches.py` (extracción compensatoria, D-09), `src/mailquery/cli.py`, `tests/test_search_matches.py` (nuevo), `docs/plan/search-matches/M02-cli-search-matches.md`, `docs/plan/search-matches/evidence/M02.md`, `docs/plan/search-matches/work/M02-proposals.md`.
- **M03:** `tests/test_mcp_matches.py` (nuevo), `docs/plan/search-matches/M03-mcp-matches.md`, `docs/plan/search-matches/evidence/M03.md`, `docs/plan/search-matches/work/M03-handoff.md`, `docs/plan/search-matches/work/M03-proposals.md`.
- **M04:** `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `tests/test_packaging.py`, `docs/plan/search-matches/M04-docs-matches.md`, `docs/plan/search-matches/evidence/M04.md`, `docs/plan/search-matches/work/M04-handoff.md`, `docs/plan/search-matches/work/M04-proposals.md`.
- **Orquestador (documentos compartidos):** los listados en [RULES.md](RULES.md).

## Fases del plan

**Tabla: Fases del plan maestro**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | `SPEC` aprobada con IDs definitivos en `develop` (`D-01` resuelto), sonda de infraestructura de subagentes, línea base de la suite tomada, ramas `feature/search-matches` y `feature/search-matches-batch-1` creadas, definiciones `[pendiente]` en `docs/tests/` | 🟢 |
| 1 Implementación | Olas 1 a 3 (M01 → M02 → M03 ∥ M04) | 🟢 |
| 2 Integración | Lote 1 cerrado en `feature/search-matches`, PR único a `develop`, matriz de CI en verde | 🟢 |
| 3 Cierre | Propuestas aplicadas (incluidas filas `UT-SR`/`UT-MCP` de `TEST-CATALOG.md` y transición de `RC-01`…`RC-09` a `implementado`), `SPEC` en estado `implementado` y conciliada en el commit final de la rama, verificación independiente de implementación, merge según `--merge` | 🟢 |

## Lotes e integración

**Tabla: Lotes de integración**

| Lote | Milestones | Rama de integración | Corridas de CI esperadas |
|---|---|---|---|
| 1 | M01, M02, M03, M04 | `feature/search-matches-batch-1` | 1 (al abrir/actualizar el PR único contra `develop`) |

**Tabla: Presupuesto de integración**

| Escenario | PRs | Corridas de matriz | Jobs (12 `test-suite` + 3 `install-scripts`) |
|---|---|---|---|
| Este plan | 1 | 1 | 15 |
| Un PR por milestone | 4 | 4 | 60 |

- **Flujo de ramas:** `feature/search-matches` nace de `develop`; `feature/search-matches-batch-1` nace de `feature/search-matches`; cada milestone `feature/search-matches-m<NN>` nace del tip de `feature/search-matches-batch-1`. Al cerrar un milestone con gate local verde se integra con `--no-ff` en la rama del lote (sin PR ni espera de CI por milestone). Al cerrar el lote se integra con `--no-ff` en `feature/search-matches` y se abre/actualiza un único PR hacia `develop`.
- **CI:** `.github/workflows/tests.yml` ya corre solo en `pull_request` y `push` a `develop` (ignorando `docs/**` y `**/*.md`), con `concurrency: cancel-in-progress: true` y `timeout-minutes` de 20 (`test-suite`, 12 jobs: 3 OS × Python 3.11–3.14) y 15 (`install-scripts`, 3 jobs). Los pushes a ramas de milestone o de lote no disparan CI. No se planifica ningún cambio en el workflow.
- **Versión del paquete:** `search-matches` es `3.0.0 (menor)` y se suma a `3.0.0` ya anunciado en `develop` (sin cambio de versión).
- **Restricciones:** sin tags, releases ni merges a `main`/`master`; solo merge a `develop` con matriz verde y según `--merge`.

## Gates

- **Milestone:** suite local sin nuevos fallos respecto a la línea base, grupos del milestone en verde en solitario, cobertura de módulos tocados ≥ 85 %, archivos legados (`output.py`, `search.py`, `cli.py`) sin crecimiento de líneas, `git diff --check` limpio, `evidence/M<NN>.md` y `work/M<NN>-proposals.md` comprometidos, luces y propuestas consistentes.
- **Lote:** diff acumulado dentro de los ámbitos de escritura, integración `--no-ff`, matriz completa de CI en verde en el PR único, URL de la corrida registrada en [LOG.md](LOG.md).
- **Fase:** todos los ACs (`AC-134…AC-139`) con evidencia, documentación libre de textos obsoletos (CL-06), `test_readonly.py` en verde, documentos consumidores y secciones de seguimiento de `SPEC` actualizados, telemetría de cada subagente verificada con `scripts/session-telemetry.py`.

## Protocolo de lanzamiento

1. **Antes de lanzar.** No se lanza ningún milestone mientras el veredicto del plan no sea `listo`, "Preguntas sin resolver" no esté vacía, falte la aprobación del dueño o Fase 0 siga en 🔴 (`D-01`). Antes de M01 el orquestador ejecuta la sonda de infraestructura de subagentes, toma la línea base de la suite y registra los grupos `[pendiente]` en `docs/tests/`. Para cada milestone verifica dependencias en 🟢 y reinicia su worktree reutilizable al tip de la rama del lote.
2. **Contexto.** Cada subagente recibe únicamente su archivo `M<NN>-<slug>.md` y [RULES.md](RULES.md) (más `CLAUDE.md` si el harness no lo cargó). Nunca recibe `MASTER-PLAN.md` ni documentos completos fuera de los rangos citados en su brief.
3. **Entregables.** Commits en `feature/search-matches-m<NN>`, evidencia en `evidence/M<NN>.md`, propuestas de documentos compartidos en `work/M<NN>-proposals.md`, nota de relevo en `work/M<NN>-handoff.md` si aplica, y mensaje final de índice (≤ 60 líneas).
4. **Luces de estado.** El subagente actualiza las luces de fase de su propio `M<NN>-<slug>.md` y propone la transición final. Solo el orquestador actualiza `MASTER-PLAN.md`, `TRACEABILITY.md`, `DECISIONS.md`, `LOG.md`, `docs/tests/` y `SPEC`.
5. **Cierre de milestone.** El orquestador verifica gates, `git diff --stat`, límites de líneas de archivos legados y `scripts/session-telemetry.py`, aplica las propuestas de documentos compartidos, integra `--no-ff` en la rama del lote y sincroniza tabla de milestones, trazabilidad y `LOG.md`.
6. **Defectos y huecos.** Un defecto hallado tras el cierre devuelve el milestone a 🟡 y se registra en `LOG.md`. Contradicciones o vacíos regresan al orquestador antes de improvisar; las respuestas HITL se registran en [DECISIONS.md](DECISIONS.md).
