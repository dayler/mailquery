# Plan — Límite de antigüedad en `search` y `--since` obligatorio

- **Spec:** `docs/changes/search-max-age.md` (estado `aprobado`, IDs reservados `RF-96`, `AC-123…AC-128`, paquete `3.0.0 (mayor)`).
- **Rama de unidad:** `feature/search-max-age`, creada desde `develop`.
- **Archivos del plan:** reglas de subagentes en [RULES.md](RULES.md); trazabilidad en [TRACEABILITY.md](TRACEABILITY.md); decisiones, riesgos y respuestas del dueño en [DECISIONS.md](DECISIONS.md); registro de ejecución en [LOG.md](LOG.md); evidencia en `evidence/M<NN>.md`; notas de relevo y propuestas en `work/`.

## Validación

- **Veredicto del plan:** listo (fecha 2026-12-01, revisiones ejecutadas 1 tras HITL; 0 bloqueantes)
- **Aprobación:** aprobado por Ariel Dayler Salazar Hinojosa el 2026-12-01
- **Veredicto de la implementación:** verificado (fecha 2026-12-01, revisiones ejecutadas 1: revisión independiente del impl sobre `feature/search-max-age`; 0 bloqueantes, 1 no bloqueante y 1 pregunta, ambos corregidos)

## Preguntas sin resolver

Ninguna.

## Leyenda

⚪ pendiente · 🟡 en curso · 🟢 hecho · 🔴 bloqueado

## Milestones

**Tabla: Milestones**

| Milestone | Estado | Depende de | ACs | Ola | Lote |
|---|---|---|---|---|---|
| [M01 — Configuración `[search].max_age`](M01-config-max-age.md) | 🟢 | — | AC-126 (validación de `config.toml`) | 1 | 1 |
| [M02 — `--since` obligatorio, validación de `max_age`, error `E_TIME_OUT_OF_RANGE` y retiro de `E_UNBOUNDED_SCAN` en CLI y núcleo](M02-cli-search-max-age.md) | 🟢 | M01 | AC-123, AC-124, AC-125, AC-126 (comandos de datos y `doctor`), AC-128 (ayuda y retiro) | 2 | 1 |
| [M03 — Documentación, `config.example.toml`, skill y verificación documental](M03-docs-config-skill.md) | 🟢 | M02 | AC-128 (documentación) | 3 | 1 |
| [M04 — Parámetro `since` obligatorio en el servidor MCP](M04-mcp-since-required.md) | 🟢 | M02 | AC-127 | 3 | 1 |

## Dependencias y olas

**Figura: Grafo de dependencias**

```mermaid
graph LR
  M01 --> M02
  M02 --> M03
  M02 --> M04
```

- **Ola 1:** `M01` (secuencial; define `SearchConfig.max_age` y `SearchConfig.max_age_seconds`).
- **Ola 2:** `M02` (secuencial; implementa `--since` obligatorio, `E_TIME_OUT_OF_RANGE`, retira `E_UNBOUNDED_SCAN` y actualiza `DOC-25.01`/`DOC-25.02` en `tests/test_integration.py`).
- **Ola 3:** `M03` y `M04` en paralelo (ambos dependen de `M02` y tienen ámbitos de escritura completamente disjuntos).

## Propiedad de archivos

- **M01:** `src/mailquery/config.py`, `tests/test_config.py`, `docs/plan/search-max-age/M01-config-max-age.md`, `docs/plan/search-max-age/evidence/M01.md`, `docs/plan/search-max-age/work/M01-handoff.md`, `docs/plan/search-max-age/work/M01-proposals.md`.
- **M02:** `src/mailquery/cli.py`, `src/mailquery/search.py`, `src/mailquery/errors.py`, `tests/test_cli.py`, `tests/test_search.py`, `tests/test_group_count.py`, `tests/test_outlook.py`, `tests/test_integration.py`, `tests/test_fields.py`, `tests/test_content_wiring.py`, `tests/test_multidriver.py`, `tests/test_readonly.py`, `tests/test_logging.py`, `tests/test_mailboxes.py`, `tests/test_plugins.py`, `tests/test_uid.py`, `tests/test_smoke.py` (llamadas CLI), `docs/plan/search-max-age/M02-cli-search-max-age.md`, `docs/plan/search-max-age/evidence/M02.md`, `docs/plan/search-max-age/work/M02-handoff.md`, `docs/plan/search-max-age/work/M02-proposals.md`.
- **M03:** `docs/config.example.toml`, `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `tests/test_packaging.py`, `tests/test_install_scripts.py`, `docs/plan/search-max-age/M03-docs-config-skill.md`, `docs/plan/search-max-age/evidence/M03.md`, `docs/plan/search-max-age/work/M03-handoff.md`, `docs/plan/search-max-age/work/M03-proposals.md`.
- **M04:** `src/mailquery/mcp_server.py`, `tests/test_mcp_server.py`, `tests/test_smoke.py` (llamada MCP en Ola 3, tras integrar M02), `docs/plan/search-max-age/M04-mcp-since-required.md`, `docs/plan/search-max-age/evidence/M04.md`, `docs/plan/search-max-age/work/M04-handoff.md`, `docs/plan/search-max-age/work/M04-proposals.md`.
- **Orquestador (documentos compartidos):** los listados en [RULES.md](RULES.md).

## Fases del plan

**Tabla: Fases del plan maestro**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | Registrar baseline exacto en `LOG.md`, crear rama `feature/search-max-age` y rama de lote `feature/search-max-age-batch-1`, probar infraestructura de subagentes y añadir definiciones `[pendiente]` en `docs/tests/` (`docs/changes/search-max-age.md` ya está commiteada en `develop`, commit `1651653`) | 🟢 |
| 1 Implementación | Olas 1 a 3 (`M01` → `M02` → `M03` ∥ `M04`) | 🟢 |
| 2 Integración | Cierre de Lote 1 en `feature/search-max-age`, PR único a `develop`, matriz de CI en verde | 🟢 |
| 3 Cierre | Actualizar estado de `docs/changes/search-max-age.md` a `implementado`, conciliar PRD (`docs/prd/`), pasar `doc_14` y `doc_15`, merge en `develop` bajo orden del dueño | 🟢 |

## Lotes e integración

**Tabla: Lotes de integración**

| Lote | Milestones | Rama de integración | Ejecuciones de CI esperadas |
|---|---|---|---|
| 1 | M01, M02, M03, M04 | `feature/search-max-age-batch-1` | 1 (PR único de `feature/search-max-age` a `develop`) |

**Tabla: Presupuesto de integración**

| Escenario | PRs | Ejecuciones de matriz | Jobs totales (15 por ejecución) |
|---|---|---|---|
| Este plan (1 lote, PR único) | 1 | 1 (más 1 al hacer merge en `develop`) | 15 (30 con el merge) |
| Un PR por milestone | 4 | 4 (más 4 al hacer merge en `develop`) | 60 (120 con los merges) |

- **Integración:** cada milestone nace de la punta de `feature/search-max-age-batch-1` y se integra en ella con `--no-ff` cuando pasa su gate local. Al cerrar los 4 milestones del lote, `feature/search-max-age-batch-1` se integra en `feature/search-max-age` con `--no-ff` y se abre un único PR hacia `develop`.
- **CI:** `.github/workflows/tests.yml` ya se dispara solo en `push` y `pull_request` sobre `develop` (con `concurrency: cancel-in-progress: true`, `timeout-minutes: 20/15`, 12 jobs de `test-suite` + 3 jobs de `install-scripts` = 15 jobs). Los push a ramas de milestone o de lote no disparan CI; no requiere cambios.
- **Versión del paquete:** se suma a `3.0.0` (sin publicar en `develop`, §22.3); no cambia `__version__`.
- **Restricciones:** nunca tocar `main`/`master`; no publicar tags ni releases; no borrar `docs/plan/search-max-age/` ni `docs/changes/search-max-age.md` sin orden explícita del dueño.

## Gates

- **Milestone:** suite completa en verde sin fallos nuevos respecto al baseline (en `M02` y en `M03` si corre en paralelo con `M04`, se admiten de forma transitoria únicamente los fallos de `tests/test_mcp_server.py` y del caso MCP de `tests/test_smoke.py` debidos a `since` obligatorio, que cierra `M04` en la Ola 3); grupos propios del milestone en verde en solitario; cobertura ≥ 85 % en módulos tocados; `git diff --check` limpio y diff limitado a su alcance de escritura; `evidence/M<NN>.md`, propuestas y nota de relevo commiteados en su rama.
- **Lote:** matriz completa de CI en verde en el PR (15/15 jobs, incluido `coverage report` ≥ 85 % y `test_readonly.py`); diff acumulado dentro de los alcances de escritura; integración `--no-ff`; URL de ejecución registrada en [LOG.md](LOG.md).
- **Fase:** todos los `AC-123…AC-128` con evidencia en `evidence/`; documentación sin referencias obsoletas (`E_UNBOUNDED_SCAN`, ejemplos de `search` sin `--since`); `doc_14` y `doc_15` en verde; `docs/changes/search-max-age.md` conciliada como último commit antes del merge.

## Protocolo de lanzamiento

1. **Antes de lanzar.** No se lanza ningún milestone mientras el veredicto del plan no sea `listo`, "Preguntas sin resolver" no esté vacía, la aprobación del dueño no esté registrada y Fase 0 no esté 🟢 (incluido el commit de `docs/changes/search-max-age.md` en `develop` y la sonda de infraestructura de subagentes de `CLAUDE.md`). Antes de cada milestone se comprueban sus dependencias, se reinicia su worktree a la punta de la rama de lote y se inyectan commit base y baseline de suite en su brief.
2. **Contexto.** Cada subagente recibe únicamente `CLAUDE.md`, [RULES.md](RULES.md) y su propio archivo `M<NN>-<slug>.md` (nunca `MASTER-PLAN.md` ni el PRD entero).
3. **Entregables.** Commits en su rama de milestone, archivo de evidencia `evidence/M<NN>.md`, propuestas para documentos compartidos en `work/M<NN>-proposals.md`, nota de relevo en `work/M<NN>-handoff.md` y mensaje final índice de ≤ 60 líneas.
4. **Semáforos.** El subagente actualiza solo la columna `Estado` de la tabla `Fases de M<NN>` en su propio archivo y propone la transición; únicamente el orquestador actualiza `MASTER-PLAN.md`, `TRACEABILITY.md`, `DECISIONS.md`, `LOG.md`, `docs/tests/` y `docs/changes/search-max-age.md`.
5. **Cierre de milestone.** El orquestador verifica telemetría (`scripts/session-telemetry.py`), gates, `evidence/M<NN>.md` y `git diff --stat`, aplica las propuestas sobre documentos compartidos, integra la rama con `--no-ff` en `feature/search-max-age-batch-1` y sincroniza `MASTER-PLAN.md`, `TRACEABILITY.md` y `LOG.md`.
6. **Defectos y brechas.** Un defecto hallado tras cerrar devuelve el milestone a 🟡 y se registra en `LOG.md`. Cualquier contradicción o brecha vuelve al orquestador antes de improvisar; las respuestas HITL se registran en `DECISIONS.md`.
