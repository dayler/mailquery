# Plan — Paginación stateless en `search`, límites, `--max-bytes` en MCP y reorganización de `config.toml`

- **Especificación:** `docs/changes/paginacion-limites-y-config.md` (`RF-108`–`RF-111`, `ADR-57`–`ADR-58`, `AC-166`–`AC-178`).
- **Rama de unidad:** `feature/paginacion-limites-y-config`, creada desde `develop` (ref base `730991b`).
- **Archivos del plan:** reglas para subagentes en [`RULES.md`](RULES.md); trazabilidad en [`TRACEABILITY.md`](TRACEABILITY.md); decisiones, riesgos y respuestas del dueño en [`DECISIONS.md`](DECISIONS.md); registro de ejecución en [`LOG.md`](LOG.md); evidencia en `evidence/M<NN>.md`; notas de relevo y propuestas en `work/`.

## Validación

- **Veredicto del plan:** listo (fecha 2026-12-09, revisiones ejecutadas 1 — 1 inicial + 0 revalidaciones)
- **Aprobación:** aprobado por Ariel Dayler Salazar Hinojosa, 2026-12-09
- **Veredicto de implementación:** verificado (fecha 2026-12-09, revisiones ejecutadas 3 — 1 revisión inicial + 2 revalidaciones). El trabajo posterior a las respuestas del dueño (nota en `attachment --help`, `D-22`, y conciliación del PRD) se verificó por separado el 2026-12-09: pasada A 5 de 5 ítems y pasada B 6 de 6 ítems, sin hallazgos bloqueantes; los 2 hallazgos no bloqueantes de documentación quedan corregidos.

## Preguntas sin resolver

Ninguna. Resueltas el 2026-12-09: `Q-01` en `D-21` y `Q-02` en `D-22`.

- **Q-01 — Contrato de plugins para filas sin fecha bajo `until`.** La página siguiente a un cursor con `d` entero consulta con `until = d + 1`, como prescribe la unidad. Un plugin que conserve las filas con `date_received` nula bajo `since` pero las descarte bajo `until` pierde esas filas cuando una página termina en una fila con fecha: la página siguiente devuelve `count: 0` y `hint: null`. Opciones: (a) aceptar el comportamiento y dejar constancia en el contrato de plugins de que `query()` no debe descartar esas filas bajo `until`; (b) cambiar la continuación para repetir la consulta sin `until` (cambio de especificación); (c) añadir una prueba que registre el comportamiento actual. Bloquea: el veredicto de implementación y la conciliación de `AC-171`.
- **Q-02 — Referencias de configuración en `attachment --help`.** La unidad (bloque 5) lista esta ayuda entre las que citan `[commands.attachments].*`, pero `mailquery attachment --help` no nombra ninguna clave de configuración. Opciones: (a) añadir a la ayuda una nota sobre `[commands.attachments].enabled` y los límites de `[commands.attachments]`, con el mismo texto en la sección 12.7 del PRD; (b) dejar constancia en la unidad de que esta ayuda no tenía ninguna referencia que migrar. Bloquea: el veredicto de implementación y `RC-19`.

## Leyenda

⚪ pendiente · 🟡 en progreso · 🟢 completado · 🔴 bloqueado

## Milestones

**Tabla: Milestones del plan**

| Milestone | Estado | Depende de | Unidad que completa | ACs | Ola | Lote |
|---|---|---|---|---|---|---|
| [M01 — Núcleo de configuración en 3 raíces y `McpConfig`](M01-nucleo-config-3-raices.md) | 🟢 | — | — | AC-175 (parsing), AC-176 (esquema válido) | 1 | 1 |
| [M02 — Escritor atómico y `mailquery config` para 3 raíces](M02-escritor-y-cli-config.md) | 🟢 | M01 | — | AC-177 (`mailquery config`) | 2 | 1 |
| [M03 — Asistente `mailquery init` e `init_view` para 3 raíces](M03-asistente-init-3-raices.md) | 🟢 | M02 | — | AC-177 (`mailquery init`) | 3 | 1 |
| [M04 — Mensajes runtime y migración mecánica de fixtures no-CLI](M04-mensajes-runtime-y-fixtures-core.md) | 🟢 | M01 | — | AC-176 (rutas runtime), AC-178 (fixtures no-CLI) | 3 | 1 |
| [M05 — Rutas CLI, `config.example.toml` y migración mecánica CLI/search/MCP](M05-cli-config-example-y-fixtures-cli.md) | 🟢 | M02, M03, M04 | — | AC-176 (ayudas/mensajes CLI), AC-178 (`config.example.toml` + fixtures) | 4 | 2 |
| [M06 — Corte limpio de `config.toml` (retirada de shim heredado)](M06-corte-limpio-config-3-raices.md) | 🟢 | M05 | — | AC-176 (completo) | 5 | 2 |
| [M07 — Límites de `search` (`500`/`200`) y `GROUP_MAX_GROUPS = 100`](M07-limites-search-y-grupos.md) | 🟢 | M05 | — | AC-173, AC-174 | 5 | 2 |
| [M08 — Motor de cursor stateless (`cursor.py`), CLI `--cursor`/`--raw-cursor` y corte binario fila a fila](M08-cursor-stateless-y-corte-binario.md) | 🟢 | M06, M07 | — | AC-166, AC-167, AC-168, AC-169, AC-170, AC-171, AC-172 (CLI/núcleo) | 6 | 3 |
| [M09 — MCP `commands.mcp.max_bytes` automático y ocultación de `raw_cursor`](M09-cli-cursor-y-mcp-max-bytes.md) | 🟢 | M08 | — | AC-172 (MCP `tools/list`), AC-175 (completo) | 7 | 3 |
| [M10 — Docs, `SKILL.md`, scripts, versión `3.0.0a8` y cierre de pruebas](M10-docs-skill-scripts-y-version-alpha.md) | 🟢 | M09 | `paginacion-limites-y-config` | AC-178 (completo) | 8 | 3 |

## Dependencias y olas

**Figura: Grafo de dependencias**

```mermaid
graph LR
  M01 --> M02
  M01 --> M04
  M02 --> M03
  M02 --> M05
  M03 --> M05
  M04 --> M05
  M05 --> M06
  M05 --> M07
  M06 --> M08
  M07 --> M08
  M08 --> M09
  M09 --> M10
```

- **Ola 1 (lote 1):** M01.
- **Ola 2 (lote 1):** M02.
- **Ola 3 (lote 1):** M03 y M04 (en paralelo, worktrees aislados).
- **Ola 4 (lote 2):** M05.
- **Ola 5 (lote 2):** M06 y M07 (en paralelo, worktrees aislados).
- **Ola 6 (lote 3):** M08.
- **Ola 7 (lote 3):** M09.
- **Ola 8 (lote 3):** M10.

## Propiedad de archivos

- **M01:** `src/mailquery/config_schema.py` (nuevo), `src/mailquery/config.py`, `tests/test_config_reorg.py` (nuevo).
- **M02:** `src/mailquery/config_writer.py`, `src/mailquery/config_cli.py`, `tests/test_config_writer.py`, `tests/test_config_cli.py`, `tests/test_include_mailbox_policy.py` (solo `test_ut_pol_03`).
- **M03:** `src/mailquery/init_wizard.py`, `src/mailquery/init_view.py`, `tests/test_init_wizard.py`.
- **M04:** `src/mailquery/state.py`, `src/mailquery/attachments/engine.py`, `src/mailquery/search_filters.py`, `tests/fixtures/make_fixtures.py`, `tests/test_state.py`, `tests/test_attachments.py`, `tests/test_remote_attachments.py`, `tests/test_logging.py`, `tests/test_readonly.py`, `tests/test_outlook.py` (solo bloques TOML/hints de config), `tests/test_fields.py`, `tests/test_mailboxes.py`, `tests/test_plugins.py`, `tests/test_search_matches.py`, `tests/test_warnings_integration.py`, `tests/test_warnings_search.py`, `tests/test_cli.py` (solo L2269 `UT-CLI-15.02` y L3421 `UT-ATC-07.01`).
- **M05:** `src/mailquery/cli.py`, `src/mailquery/cli_help.py`, `src/mailquery/cli_validation.py`, `docs/config.example.toml`, `src/mailquery/data/config.example.toml`, `tests/test_cli.py` (solo fixtures TOML/mensajes 3 raíces restantes, excluyendo L2269 y L3421 migradas en M04), `tests/test_include_mailbox_policy.py`, `tests/test_integration.py` (fixtures TOML y `DOC-06.*`/`DOC-18.02`/`DOC-19.02` sobre `config.example.toml`), `tests/test_mcp_server.py` (solo fixtures TOML), `tests/test_search.py` (solo fixtures TOML), `tests/test_group_count.py` (todos los bloques TOML `[search]` y comentarios de config heredados: L201–202, 239, 384, 408, 652, 897–898, 1053, 1123, 1166, 1448, 1487), `tests/test_packaging.py` (solo `DOC-26.01`), `tests/test_install_scripts.py` (`INS-SMOKE-01` sobre `config.example.toml`), `tests/test_content_wiring.py`.
- **M06:** `src/mailquery/config_schema.py`, `src/mailquery/plugins/api.py`, `tests/test_config.py`, `tests/test_config_reorg.py`, `src/mailquery/config.py` (solo `load_logging_config`; alcance ampliado en el relevo del 2026-12-09).
- **M07:** `src/mailquery/search.py`, `src/mailquery/cli.py`, `src/mailquery/cli_validation.py`, `tests/test_group_count.py` (`UT-GRP-04`, `UT-GRP-11.06`, `UT-GRP-13`), `tests/test_multidriver.py` (solo `UT-MD-08.04` L1148–L1170), `tests/test_cli.py` (solo `LimitValidationTests.test_search_limit_out_of_range`), `tests/test_search_limits.py` (nuevo).
- **M08:** `src/mailquery/cursor.py` (nuevo), `src/mailquery/search.py`, `src/mailquery/cli.py`, `tests/test_search_cursor.py` (nuevo), `tests/test_search.py` (`L596`, `UT-SR-21.01`–`.07` L2614–L2920, L3278), `tests/test_outlook.py` (solo `OL-43.01` y `OL-43.02` L7709–L7772), `tests/test_content_wiring.py` (solo `UT-CW-06.01`; parte B, 2026-12-09).
- **M09:** `src/mailquery/mcp_server.py`, `tests/test_mcp_max_bytes.py` (nuevo), `tests/test_mcp_server.py` (solo `runner.calls`), `tests/test_mcp_matches.py` (solo `runner.calls`).
- **M10:** `src/mailquery/__init__.py`, `src/mailquery/cli_help.py`, `src/mailquery/data/SKILL.md`, `skills/mailquery/SKILL.md`, `README.md`, `README.es.md`, `docs/INTERFACES.md`, `docs/recipes/01-new-mail-digest.md`, `docs/recipes/02-search-invoices.md`, `docs/security/threat-model.md`, `scripts/install.sh`, `scripts/install.ps1`, `tests/test_packaging.py`, `tests/test_integration.py` (`DOC-01.03`, `DOC-19.01`, `DOC-20.01`, `DOC-24.01`/`.02`), `tests/test_group_count.py` (solo `DOC-11.01`), `src/mailquery/cli.py` (solo `_emit_doctor_report`, parte B, `D-18`), `tests/test_doctor.py`, `tests/test_outlook.py` (solo `UT-DR-10.02`), `tests/fixtures/expected/doctor.json`, `tests/fixtures/expected/outlook/doctor.json`, `tests/test_integration.py` (`_normalize`, parte B), `tests/test_docs_paginacion_config.py` (nuevo).
- **Orquestador (documentos compartidos):** los listados en `RULES.md` (incluidos `docs/tests/TEST-CATALOG.md`, `docs/tests/plugin-runtime.md`, `docs/tests/smoke.md` y demás catálogos de `docs/tests/` aplicados desde `work/M<NN>-proposals.md`).

## Fases del plan

**Tabla: Fases del plan maestro**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | Plan aprobado; UC aprobada commiteada en `develop` (`c33a856`); esqueletos `[pendiente]` añadidos en `docs/tests/*` (`D-11`); línea base tomada en `f7ff83a` (`Ran 2265 tests`, 16 fallos conocidos de `tests/test_smoke.py`); ramas `feature/paginacion-limites-y-config` y `-batch-1` creadas; sonda de infraestructura ejecutada en `deepseek/deepseek-flash` | 🟢 |
| 1 Implementación | Olas 1 a 8 (lotes 1, 2 y 3) | 🟢 |
| 2 Integración | Lotes 1 y 2 integrados con CI en PR; lote 3 con revisión independiente local, aplicación completa de `docs/tests/*` (`TEST-CATALOG.md`, catálogos de área y matriz), conciliación del PRD (`docs/assets/reconciler-brief.md`) y matriz verde final | 🟡 |
| 3 Cierre | Verificación manual de `README.md`/`README.es.md`, `CL-01`–`CL-12` completos y merge único a `develop` según `--merge` | 🟡 |

## Lotes e integración

**Tabla: Lotes de integración**

| Lote | Milestones | Rama de integración | Corridas de CI esperadas |
|---|---|---|---|
| 1 | M01, M02, M03, M04 | `feature/paginacion-limites-y-config-batch-1` | 1 (en PR tras cerrar lote 1) |
| 2 | M05, M06, M07 | `feature/paginacion-limites-y-config-batch-2` | 1 (en PR tras cerrar lote 2) |
| 3 | M08, M09, M10 | `feature/paginacion-limites-y-config-batch-3` | 1 (en PR tras cerrar lote 3 + revisión + conciliación) + 1 post-merge en `develop` |

**Tabla: Presupuesto de integración**

| Escenario | PRs | Corridas de matriz | Jobs (15 por corrida) |
|---|---|---|---|
| Este plan (3 lotes, 1 PR) | 1 | 4 (lotes 1–3 + post-merge en `develop`) | 60 |
| Un PR por milestone (10 PRs) | 10 | 20 (10 PRs + 10 post-merge) | 300 |

- **Reglas de integración:** cada milestone nace desde la punta de la rama de su lote (`feature/paginacion-limites-y-config-batch-<n>`) y se integra en ella con `--no-ff` tras pasar su compuerta local y `verify-milestone.py`. Al cerrar un lote, su rama se integra en `feature/paginacion-limites-y-config` con `--no-ff` y se elimina. Un único PR de `feature/paginacion-limites-y-config` a `develop`: los lotes 1 y 2 actualizan el PR para señal temprana de CI; al cerrar el lote 3 (final), se ejecutan en local sobre `feature/paginacion-limites-y-config` la verificación independiente de implementación, sus arreglos y la conciliación del PRD (`docs/assets/reconciler-brief.md`) antes del push final y la corrida única de cierre en CI (`15` jobs: `12` `test-suite` + `3` `install-scripts`). `.github/workflows/tests.yml` ya tiene `concurrency: cancel-in-progress: true`, `timeout-minutes: 20/15` y `paths-ignore: ['docs/**', '**/*.md']`, por lo que no requiere cambios. Solo M10 incrementa `mailquery.__version__` (`3.0.0a7` → `3.0.0a8`); prohibido tocar `main` o crear tags.

## Compuertas

- **Milestone:** grupo/módulo del milestone verde con `python3 scripts/run-test.py one`, suite completa sin regresiones frente a la línea base a log en `/tmp/mailquery-plan-paginacion-limites-y-config-logs`, cobertura de módulos tocados a log, `verify-milestone.py` en verde (sin crecimiento de archivos legacy, `src/ <= 800`, `tests/ <= 1050`, línea `<= 120`, anidamiento `<= 4`), `evidence/M<NN>.md` y `work/M<NN>-proposals.md` confirmados en la rama del milestone.
- **Lote:** diff acumulado dentro de las propiedades de archivo del lote, integración `--no-ff`, telemetría de cada subagente verificada con `session-telemetry.py`, CI del PR verde en lotes intermedios; revisión independiente local + arreglos + actualización íntegra de `docs/tests/*` + conciliación del PRD (`doc_14` y `doc_15` en verde) en el lote 3.
- **Fase:** todos los `AC-166`–`AC-178` cubiertos con evidencia, `docs/` y documentos consumidores sin textos obsoletos (`CL-06`), `README.md` y `README.es.md` sincronizados, copias embebidas idénticas y matriz CI verde.

## Protocolo de lanzamiento

1. **Antes de lanzar.** Ningún milestone se lanza si el veredicto del plan no es `listo`, si "Preguntas sin resolver" tiene entradas o si falta la aprobación del plan. Confirmar además que la fase 0 esté desbloqueada (UC aprobada commiteada en `develop`, esqueletos `[pendiente]` en `docs/tests/*` según `D-11`, línea base tomada y sonda de infraestructura ejecutada). Preparar el worktree único `.worktrees/m<NN>` desde el tip de la rama del lote y pasar al subagente el commit base y la línea base de la suite.
2. **Contexto.** Cada subagente lee únicamente `AGENTS.md`, `RULES.md` y su archivo `M<NN>-*.md`, además de los rangos citados en la sección `Especificación` de su brief.
3. **Entregables.** Commits atómicos en su rama de milestone (sin citar planes ni `RF`/`AC`/`ADR` en `src/`/`scripts/`), evidencia en `evidence/M<NN>.md`, propuestas de actualización a `docs/tests/*`, `docs/changes/*` o `docs/prd/*` en `work/M<NN>-proposals.md`, nota de relevo en `work/M<NN>-handoff.md` si agota el presupuesto, y mensaje final de máximo 60 líneas.
4. **Semáforos.** El subagente actualiza los semáforos de fases dentro de su archivo `M<NN>-*.md`; solo el orquestador actualiza `MASTER-PLAN.md`, `TRACEABILITY.md`, `DECISIONS.md` y `LOG.md` al integrar cada milestone y lote.
5. **Cierre de milestone.** Verificar telemetría con `session-telemetry.py`, comprobar `verify-milestone.py` y `tests.suite`, integrar `--no-ff` en la rama del lote, aplicar `work/M<NN>-proposals.md` en `docs/tests/*` (incluido `TEST-CATALOG.md`, `plugin-runtime.md` y `smoke.md`) y en la UC en la rama del lote/unidad, actualizar `MASTER-PLAN.md`, `TRACEABILITY.md` y `LOG.md`, y retirar `.worktrees/m<NN>`.
6. **Defectos y brechas.** Si un milestone integrado presenta un defecto posterior, vuelve a `🟡` y se registra en `LOG.md`. Cualquier contradicción con el código o el PRD vuelve al orquestador sin improvisar y la respuesta del dueño se registra en `DECISIONS.md`.
