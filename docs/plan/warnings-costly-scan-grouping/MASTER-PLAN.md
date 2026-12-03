# Plan — Aviso `W_COSTLY_SCAN` y agrupación homogénea de warnings

- **Especificación:** `docs/changes/warnings-costly-scan-grouping.md`.
- **Rama de unidad:** `feature/warnings-costly-scan-grouping`, creada desde `develop`.
- **Archivos del plan:** reglas de subagentes en [`RULES.md`](RULES.md); trazabilidad en [`TRACEABILITY.md`](TRACEABILITY.md); decisiones, riesgos y respuestas del dueño en [`DECISIONS.md`](DECISIONS.md); registro de ejecución en [`LOG.md`](LOG.md); evidencia en `evidence/M<NN>.md`; notas de relevo y propuestas en `work/`.

## Validación

- **Veredicto del plan:** ready (fecha 2026-12-02, revisiones ejecutadas 4)
- **Aprobación:** aprobado por Ariel Salazar Hinojosa (2026-12-02)
- **Veredicto de implementación:** verificado (fecha 2026-12-03; Pass A, Pass B y re-revisión del fix; sin bloqueantes pendientes)

## Preguntas sin resolver

Ninguna.

## Leyenda

⚪ pendiente · 🟡 en curso · 🟢 hecho · 🔴 bloqueado

## Milestones

**Tabla: Milestones**

| Milestone | Estado | Depende de | ACs | Ola | Lote | Unidad que completa |
|---|---|---|---|---|---|---|
| [M01 — Módulo `warnings.py` y pruebas unitarias `UT-OUT-05`](M01-warnings-grouping.md) | 🟢 | — | AC-140 (primitiva), AC-142, AC-143 (primitivas) | 1 | 1 | Contribuye a `warnings-costly-scan-grouping` |
| [M02 — Conexión de agrupación en `output.py` y ajuste de tests legados](M02-output-wiring.md) | 🟢 | M01 | AC-142, AC-143, AC-144 (conexión en sobre) | 2 | 1 | Contribuye a `warnings-costly-scan-grouping` |
| [M03 — Emisión de `W_COSTLY_SCAN` en `search.py` y pruebas `UT-SR-30`](M03-costly-scan.md) | 🟢 | M01, M02 | AC-140, AC-141 | 3 | 1 | Contribuye a `warnings-costly-scan-grouping` |
| [M04 — Documentación de usuario, skill y pruebas `DOC-29`](M04-docs-and-skill.md) | 🟢 | M01 | AC-145 (documentación) | 4 | 2 | Contribuye a `warnings-costly-scan-grouping` |
| [M05 — Integración de agrupación, `--max-bytes`, `--compact` y paridad MCP](M05-integration-and-mcp.md) | 🟢 | M02, M03 | AC-142, AC-143, AC-144, AC-145 (runtime/MCP) | 4 | 2 | Completa `warnings-costly-scan-grouping` (junto con M04) |

## Dependencias y olas

**Figura: Grafo de dependencias**

```mermaid
graph LR
  M01 --> M02
  M01 --> M03
  M02 --> M03
  M01 --> M04
  M02 --> M05
  M03 --> M05
```

- **Ola 1 (Lote 1):** M01 (crea `src/mailquery/warnings.py` y `tests/test_warnings.py`).
- **Ola 2 (Lote 1):** M02 (conecta `group_warnings()` en `src/mailquery/output.py` y ajusta aserciones legadas afectadas).
- **Ola 3 (Lote 1):** M03 (integra `W_COSTLY_SCAN` en `src/mailquery/search.py` y crea `tests/test_warnings_search.py`).
- **Ola 4 (Lote 2):** M04 y M05 en paralelo (ámbitos de escritura disjuntos: M04 actualiza `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y crea `tests/test_warnings_docs.py`; M05 actualiza `__version__` en `src/mailquery/__init__.py` de `3.0.0a5` a `3.0.0a6` y crea `tests/test_warnings_integration.py`).

## Propiedad de archivos

- **M01:** `src/mailquery/warnings.py` (nuevo), `tests/test_warnings.py` (nuevo), `docs/plan/warnings-costly-scan-grouping/M01-warnings-grouping.md`, `evidence/M01.md`, `work/M01-handoff.md`, `work/M01-proposals.md`.
- **M02:** `src/mailquery/output.py`, y actualización mínima de aserciones legadas rotas por agrupación en `tests/test_active_content.py`, `tests/test_content_wiring.py`, `tests/test_outlook.py`, `tests/test_search.py`, `tests/test_cli.py` (6 archivos código/test; sin aumentar líneas en archivos por encima de su tope), `docs/plan/warnings-costly-scan-grouping/M02-output-wiring.md`, `evidence/M02.md`, `work/M02-handoff.md`, `work/M02-proposals.md`.
- **M03:** `src/mailquery/search.py`, `tests/test_warnings_search.py` (nuevo), `docs/plan/warnings-costly-scan-grouping/M03-costly-scan.md`, `evidence/M03.md`, `work/M03-handoff.md`, `work/M03-proposals.md`.
- **M04:** `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `tests/test_warnings_docs.py` (nuevo), `docs/plan/warnings-costly-scan-grouping/M04-docs-and-skill.md`, `evidence/M04.md`, `work/M04-handoff.md`, `work/M04-proposals.md`.
- **M05:** `src/mailquery/__init__.py` (solo `__version__`: `3.0.0a5` → `3.0.0a6`), `tests/test_warnings_integration.py` (nuevo), `docs/plan/warnings-costly-scan-grouping/M05-integration-and-mcp.md`, `evidence/M05.md`, `work/M05-handoff.md`, `work/M05-proposals.md`.
- **Orquestador (fuera de ámbito, aprobado):** `tests/test_multidriver.py` (assert de `UT-MD-09.02` adaptado a la forma agrupada) y `tests/test_session_telemetry.py` (arreglo platform-agnóstico de tests de tooling para Windows, `D-14`).
- **Orquestador (documentos compartidos):** los listados en [`RULES.md`](RULES.md) (`MASTER-PLAN.md`, `RULES.md`, `TRACEABILITY.md`, `DECISIONS.md`, `LOG.md`, `docs/changes/warnings-costly-scan-grouping.md`, `docs/tests/*`, `docs/prd/*`).

## Fases del plan

**Tabla: Fases del plan maestro**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | Especificación `aprobado` con IDs definitivos (`RF-99…RF-100`, `AC-140…AC-145`) en `develop` (`D-01` resuelto); línea base tomada en `cc41094` (2.108 tests, 14 fallos + 2 errores conocidos en `tests/test_smoke.py` por `E_PERMISSION` sin Full Disk Access, 10 saltos, 0 fallos fuera de `test_smoke.py`); plan rebasado a `cc41094` con renumeración de IDs (`UT-SR-25`→`UT-SR-30`, `DOC-27`→`DOC-29`) y objetivo de PRD `2.19` → `2.20`; ramas de unidad y lote creadas; prueba de infraestructura de subagentes (`MPLAN-PROBE-OK-WCSG` con `openai:deepseek-v4.1-flash`) | 🟢 |
| 1 Implementación | Olas 1 a 4 (Lote 1: M01 → M02 → M03; Lote 2: M04 ∥ M05) | 🟢 |
| 2 Integración | Lotes 1 y 2 cerrados, PR única a `develop`, matriz de CI en verde | 🟢 |
| 3 Cierre | Actualización de `docs/tests/`, estado `implementado` en la unidad, comprobaciones de solo lectura y smoke del host, conciliación del PRD en la rama (`RC-01`…`RC-08`, Anexo D, incremento de versión del PRD `2.19` → `2.20` con `Fecha`, `Próximos IDs libres` y rangos de IDs en `docs/prd/00-indice.md`, fila `2.20` en `docs/prd/HISTORIAL.md`, cierre de `CL-01`…`CL-09` incluido `CL-08`, unidad en `conciliado (<fecha>)`, `doc_14` y `doc_15`) y merge según `--merge` | 🟡 |

## Lotes e integración

**Tabla: Lotes de integración**

| Lote | Milestones | Rama de integración | Corridas de CI esperadas |
|---|---|---|---|
| 1 | M01, M02, M03 | `feature/warnings-costly-scan-grouping-batch-1` | 1 (al abrir el PR `feature/warnings-costly-scan-grouping` → `develop`) |
| 2 | M04, M05 | `feature/warnings-costly-scan-grouping-batch-2` | 1 (al actualizar el mismo PR tras cerrar el lote 2) |

**Tabla: Presupuesto de integración**

| Escenario | PRs | Corridas de matriz | Jobs |
|---|---|---|---|
| Este plan (2 lotes, 1 PR) | 1 | 2 | 30 (24 `test-suite` + 6 `install-scripts`) |
| Un PR por milestone | 5 | 5 | 75 (60 `test-suite` + 15 `install-scripts`) |

- **Integración de milestone a lote:** cuando la puerta local del milestone está en verde, el orquestador integra `feature/warnings-costly-scan-grouping-m<NN>` en la rama del lote correspondiente (`...-batch-1` o `...-batch-2`) con `git merge --no-ff`. No se abre PR por milestone ni se espera CI por milestone.
- **Integración de lote a rama de unidad:** al cerrar un lote, el orquestador integra su rama en `feature/warnings-costly-scan-grouping` con `--no-ff` y abre/actualiza el único PR hacia `develop`. El lote 2 se abre solo tras integrar el lote 1 y pasar su matriz de CI.
- **CI solo en el PR:** `.github/workflows/tests.yml` ya dispara exclusivamente en `push` y `pull_request` sobre `develop` (con `paths-ignore: ['docs/**', '**/*.md']`), con `concurrency: cancel-in-progress: true` y `timeout-minutes` de 20 min (`test-suite`) y 15 min (`install-scripts`). Los pushes a ramas de milestone o de lote no disparan CI. **No se planifica ningún cambio al workflow de CI.**
- **Versión del paquete:** incremento de pre-release alpha en M05 (`3.0.0a5` → `3.0.0a6`), modificando únicamente `__version__` en `src/mailquery/__init__.py` según `docs/changes/PROTOCOLO.md` (sin unidad adicional ni cambios en PRD o documentos consumidores).
- **Restricciones:** nunca tocar `main`, sin tags ni releases salvo orden explícita del dueño; no eliminar `docs/plan/warnings-costly-scan-grouping/` ni `docs/changes/warnings-costly-scan-grouping.md` automáticamente.

## Puertas

- **Milestone:** suite local sin nuevos fallos respecto a la línea base (sin regresiones fuera de los smoke tests de Outlook si Outlook no está abierto en el host), casos del milestone en verde ejecutados solos, cobertura de módulos tocados ≥ 85 %, `git diff --check` limpio, límites de líneas de `CLAUDE.md` respetados (sin crecimiento en `output.py` ≤ 1.915, `search.py` ≤ 3.392 ni archivos de test legados > 1.050 líneas), evidencia en `evidence/M<NN>.md` y propuestas en `work/M<NN>-proposals.md` commiteadas.
- **Lote:** matriz completa de CI en verde en el PR (15/15 jobs), diff acumulado dentro de los ámbitos de escritura declarados, integración `--no-ff`, URL de la corrida registrada en [`LOG.md`](LOG.md).
- **Fase:** todos los ACs (`AC-140`…`AC-145`) con evidencia verificada, documentación sin textos obsoletos (`CLAUDE.md` y CL-06), puertas de solo lectura (`test_readonly.py`) y `doc_14`/`doc_15` en verde, smoke tests del host ejecutados o saltados con motivo registrado, conciliación del PRD completa (`RC-01`…`RC-08`, Anexo D, versión del PRD `2.19` → `2.20` y `Próximos IDs libres` en `docs/prd/00-indice.md`, fila `2.20` en `docs/prd/HISTORIAL.md`, `CL-01`…`CL-09` incluido `CL-08`, unidad en `conciliado (<fecha>)`).

## Protocolo de lanzamiento

1. **Antes de lanzar.** No se lanza ningún milestone mientras el veredicto del plan no sea `ready`, "Preguntas sin resolver" no esté vacía, falte la aprobación del dueño (`--approve`) o la Fase 0 siga bloqueada (D-01: unidad aprobada con IDs definitivos en `develop`). Antes del primer milestone de implementación, el orquestador ejecuta una prueba de infraestructura de subagentes (lista modelos autorizados y lanza un subagente trivial que devuelve un token fijo). Antes de cada milestone: verificar dependencias en 🟢, crear/reiniciar un worktree aislado (`.worktrees/m<NN>`, ignorado en `.gitignore`, o fuera del repositorio si el sandbox lo permite) al tip de la rama del lote, registrar commit base y línea base de la suite en el brief.
2. **Contexto.** Cada subagente recibe únicamente su brief (`M<NN>-<slug>.md`) y [`RULES.md`](RULES.md) (además de `CLAUDE.md` si el harness no lo cargó). Nunca se le indica leer `MASTER-PLAN.md` ni la especificación completa; solo los rangos citados en su brief.
3. **Entregables.** Commits en la rama del milestone, evidencia en `evidence/M<NN>.md`, propuestas a documentos compartidos en `work/M<NN>-proposals.md`, nota de relevo en `work/M<NN>-handoff.md` (si entrega trabajo parcial o fuera de alcance) y mensaje final de índice ≤ 60 líneas según `CLAUDE.md`.
4. **Semáforos.** El subagente solo actualiza los semáforos de fases dentro de su propio archivo `M<NN>-<slug>.md` y propone la transición del milestone. Solo el orquestador actualiza `MASTER-PLAN.md`, `TRACEABILITY.md`, `DECISIONS.md`, `LOG.md` y `docs/changes/warnings-costly-scan-grouping.md`.
5. **Cierre de milestone.** El orquestador ejecuta telemetría (`.agents/skills/mplan/scripts/session-telemetry.py --harness auto --recent 10 --fail-on-alert --call-limit 100 --context-limit 150000`; para sub-sesiones Qwen, que el adaptador `auto` no cubre, cuenta llamadas a herramientas y contexto pico leyendo el `.jsonl` de la sesión en `~/.qwen/projects/-Users-dayler-dev-github-mailquery/`), verifica las puertas y `git diff --stat`, aplica propuestas a documentos compartidos (incluido `docs/tests/`), integra con `--no-ff` en la rama del lote y sincroniza `MASTER-PLAN.md`, `TRACEABILITY.md` y `LOG.md`.
6. **Defectos y lagunas.** Un defecto hallado tras cerrar devuelve el milestone a 🟡 y se registra en `LOG.md`. Ante contradicciones o lagunas, el subagente detiene y devuelve al orquestador sin improvisar; la respuesta HITL del dueño se registra en `DECISIONS.md` antes de relanzar.
