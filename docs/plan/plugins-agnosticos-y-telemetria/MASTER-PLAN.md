# Plan — Arquitectura orientada a plugins agnóstica del SO y telemetría local de desarrollo

- **Especificaciones (UCs):**
  1. `docs/changes/arquitectura-plugins-agnostica.md` (`conciliado (2026-12-29)`, sin dependencias, `RF-112…RF-118`, `RNF-23`, `ADR-59…ADR-61`, `AC-179…AC-190`, pre-release `3.0.0a9`).
  2. `docs/changes/telemetria-desarrollo.md` (`conciliado (2026-12-29)`, depende de `arquitectura-plugins-agnostica`, `RF-119`, `RF-120`, `RNF-24`, `ADR-62`, `AC-191…AC-196`, sin cambio de versión).
- **Rama de unidad:** `feature/plugins-agnosticos-y-telemetria`, creada desde `develop` (commit base de planificación: `3b5b5f2`; línea base de suite: `Ran 2333 tests, OK (skipped=9)`).
- **Archivos del plan:** reglas de subagentes en [REGLAS.md](REGLAS.md); trazabilidad en [TRAZABILIDAD.md](TRAZABILIDAD.md); decisiones, riesgos y respuestas del dueño en [DECISIONES.md](DECISIONES.md); bitácora de ejecución en [BITACORA.md](BITACORA.md); evidencia en `evidencia/M<NN>.md`; notas de handoff y propuestas en `work/`.

## Validación

- **Veredicto del plan:** ready (fecha 2026-12-28, revisiones en esta corrida: 1 — 1 inicial + 0 revalidaciones; 0 bloqueantes, 0 preguntas; 2 no bloqueantes corregidos)
- **Aprobación:** aprobado por Ariel Dayler Salazar Hinojosa el 2026-12-28 (`/mplan --approve`)
- **Veredicto de implementación:** verificado (fecha 2026-12-29; Pass A + Pass B integrales sobre el diff acumulado; Pass A block D-11 resuelto con fix `ff5937e`, Pass B approve; suite 2613 OK, cov 93.1 %, packaging 38/38 sin skip)
- **PR e integración:** PR #40 mergeado a `develop` (merge commit `99e87e7`, 2026-12-29); veredicto de implementación verificado; ambas UCs `conciliado (2026-12-29)`

## Preguntas sin resolver

Ninguna.

## Leyenda

⚪ pendiente · 🟡 en progreso · 🟢 hecho · 🔴 bloqueado · ✅ hecho e integrado en el lote

## Milestones

**Tabla: Milestones del plan**

| Milestone | UC que completa | Estado | Depende de | ACs | Oleada | Lote |
|---|---|---|---|---|---|---|
| [M01 — Primitivas de plataforma, errores planos y warnings extensibles](M01-plataforma-errores-warnings.md) | — (UC 1) | ✅ | — | AC-179, AC-186, AC-187 | 1 | 1 |
| [M02 — Superficie ampliada `mailquery.plugins` y protocolo `backends/base.py`](M02-plugins-api-base.md) | — (UC 1) | ✅ | M01 | AC-181, AC-186, AC-187 | 2 | 1 |
| [M03 — `uid` prefijado, `state.json` `schema: 3` y `logging_setup` con `_platform.py`](M03-uid-state-logging.md) | — (UC 1) | ✅ | M01 | AC-179, AC-185 | 2 | 1 |
| [M04 — Registro dinámico de entry points y migración a `_platform.py`](M04-registry-platform.md) | — (UC 1) | ✅ | M02 | AC-182, AC-188, AC-189 | 3 | 1 |
| [M05 — Módulos base del plugin `apple_mail` (`store`, `emlx`, `accounts`)](M05-apple-mail-modulos.md) | — (UC 1) | ✅ | M04 | AC-180, AC-187 | 4 | 2 |
| [M06 — `AppleMailBackend`, retirada de legados y tests de `apple_mail`](M06-apple-mail-backend.md) | — (UC 1) | ✅ | M05 | AC-180, AC-187 | 5 | 2 |
| [M07 — Módulos base del plugin `outlook` (COM y auxiliares)](M07-outlook-modulos.md) | — (UC 1) | ✅ | M04 | AC-180, AC-187 | 4 | 2 |
| [M08 — `OutlookBackend`, retirada de legados y tests de `outlook`](M08-outlook-backend.md) | — (UC 1) | ✅ | M07 | AC-180, AC-187 | 5 | 2 |
| [M09 — Empaquetado y configuración con prefijo `<driver>:` obligatorio](M09-packaging-config.md) | — (UC 1) | ✅ | M03, M06, M08 | AC-180, AC-185 | 6 | 3 |
| [M10 — `config_cli`, `init_wizard` y `mailboxes_text` sin backend nativo](M10-config-cli-init-mailboxes.md) | — (UC 1) | ✅ | M09 | AC-185, AC-188 | 7 | 3 |
| [M11 — Motor de consultas (`search_plugins`, `search`, `output`): degradación parcial, `body_html` y `cursors`](M11-search-degradacion-cursors.md) | — (UC 1) | ✅ | M03, M09 | AC-181, AC-182, AC-183, AC-185, AC-187, AC-188 | 7 | 3 |
| [M12 — Motor de adjuntos (`attachments/engine.py`) y tests de plugins de adjuntos](M12-attachments-search-tests.md) | — (UC 1) | ✅ | M11 | AC-181, AC-183, AC-188 | 8 | 3 |
| [M13 — CLI (`cli_doctor`, `cli`, `cli_help`), retirada de shims, `doctor` y `--version`](M13-cli-doctor-version.md) | — (UC 1) | ✅ | M10, M12 | AC-179, AC-181, AC-183, AC-184, AC-185, AC-186, AC-188, AC-189 | 9 | 4 |
| [M14a — `mcp_server.py` y tests de MCP](M14a-mcp-server.md) | — (UC 1) | ✅ | M13 | AC-183, AC-186, AC-188 | 10 | 4 |
| [M14b — Sincronización de tests de integración, contenido, harness y humo](M14b-integration-smoke-tests.md) | — (UC 1) | ✅ | M13 | AC-183, AC-186, AC-188 | 10 | 4 |
| [M15a — Migración de tests legados de plugins, backends, Outlook y UID](M15a-legacy-tests-backends-outlook.md) | — (UC 1) | ✅ | M13 | AC-180, AC-185, AC-186, AC-188 | 10 | 4 |
| [M15b — Migración de tests legados de configuración, `init`, `mailboxes` y campos](M15b-legacy-tests-config-mailboxes.md) | — (UC 1) | ✅ | M13 | AC-185, AC-186, AC-188 | 10 | 4 |
| [M15c — Migración de tests legados de búsqueda, `group_count` y multidriver](M15c-legacy-tests-search.md) | — (UC 1) | ✅ | M13 | AC-185, AC-186, AC-188 | 10 | 4 |
| [M15d — Migración de tests legados de adjuntos y warnings](M15d-legacy-tests-attachments-warnings.md) | — (UC 1) | ✅ | M13 | AC-186, AC-188 | 10 | 4 |
| [M15e — Migración de tests legados de CLI, `logging` y `state`](M15e-legacy-tests-cli-logging-state.md) | — (UC 1) | ✅ | M13 | AC-179, AC-185, AC-186, AC-188 | 10 | 4 |
| [M16 — Test AST arquitectónico, `3.0.0a9`, documentos consumidores y scripts (UC 1)](M16-ast-version-docs-uc1.md) | `arquitectura-plugins-agnostica` | ✅ | M14a, M14b, M15a–M15e | AC-179, AC-180, AC-190 | 11 | 4 |
| [M17 — Configuración `[runtime.telemetry]` y módulo `src/mailquery/telemetry.py`](M17-telemetry-config-core.md) | — (UC 2) | ✅ | M16 | AC-192, AC-193, AC-194 | 12 | 5 |
| [M18 — Cableado perezoso en CLI/MCP, AST y documentos de telemetría (UC 2)](M18-telemetry-wiring-docs-uc2.md) | `telemetria-desarrollo` | ✅ | M17 | AC-191, AC-192, AC-193, AC-194, AC-195, AC-196 | 13 | 5 |

Los 23 milestones (M01–M18) están implementados e integrados en la rama de unidad `feature/plugins-agnosticos-y-telemetria` (lotes 1–5 cerrados con `--no-ff`) y mergeados a `develop` mediante el PR #40 (`99e87e7`); puertas de cierre en verde y ambas UCs `conciliado (2026-12-29)` (detalle en `BITACORA.md`).

## Dependencias y oleadas

**Figura: Grafo de dependencias de los milestones**

```mermaid
graph LR
  M01 --> M02
  M01 --> M03
  M02 --> M04
  M04 --> M05
  M05 --> M06
  M04 --> M07
  M07 --> M08
  M03 --> M09
  M06 --> M09
  M08 --> M09
  M09 --> M10
  M03 --> M11
  M09 --> M11
  M11 --> M12
  M10 --> M13
  M12 --> M13
  M13 --> M14a
  M13 --> M14b
  M13 --> M15a
  M13 --> M15b
  M13 --> M15c
  M13 --> M15d
  M13 --> M15e
  M14a --> M16
  M14b --> M16
  M15a --> M16
  M15b --> M16
  M15c --> M16
  M15d --> M16
  M15e --> M16
  M16 --> M17
  M17 --> M18
```

- **Oleada 1:** M01 (secuencial).
- **Oleada 2:** M02 ∥ M03 (en paralelo; ámbitos de escritura disjuntos).
- **Oleada 3:** M04 (secuencial tras M02).
- **Oleada 4:** M05 ∥ M07 (en paralelo; ámbitos de escritura disjuntos).
- **Oleada 5:** M06 ∥ M08 (en paralelo; ámbitos de escritura disjuntos).
- **Oleada 6:** M09 (secuencial tras M03, M06 y M08).
- **Oleada 7:** M10 ∥ M11 (en paralelo; ámbitos de escritura disjuntos).
- **Oleada 8:** M12 (secuencial tras M11).
- **Oleada 9:** M13 (secuencial tras M10 y M12).
- **Oleada 10:** M14a ∥ M14b ∥ M15a ∥ M15b ∥ M15c ∥ M15d ∥ M15e (en paralelo; ámbitos de escritura disjuntos).
- **Oleada 11:** M16 (cierra UC 1 `arquitectura-plugins-agnostica`).
- **Oleada 12:** M17 (inicia UC 2 `telemetria-desarrollo`).
- **Oleada 13:** M18 (cierra UC 2 `telemetria-desarrollo`).

## Propiedad de archivos

- **M01:** `src/mailquery/_platform.py` (nuevo), `src/mailquery/errors.py`, `src/mailquery/warnings.py`, `tests/test_warnings.py`, `tests/test_platform_errors.py` (nuevo).
- **M02:** `src/mailquery/backends/base.py`, `src/mailquery/plugins/__init__.py`, `src/mailquery/plugins/api.py`, `src/mailquery/plugins/runtime.py` (nuevo), `tests/test_plugins_v1.py` (nuevo), `tests/fakes/*.py`.
- **M03:** `src/mailquery/uid.py`, `src/mailquery/state.py`, `src/mailquery/logging_setup.py`, `tests/test_state_v3.py` (nuevo).
- **M04:** `src/mailquery/backends/registry.py`, `src/mailquery/backends/__init__.py` (shim temporal hasta M13), `src/mailquery/attachments/paths.py`, `src/mailquery/cli_style.py`, `tests/test_registry_dynamic.py` (nuevo), `tests/test_cli_style.py`.
- **M05:** `src/mailquery_plugins/__init__.py` (nuevo), `src/mailquery_plugins/apple_mail/store.py` (nuevo), `src/mailquery_plugins/apple_mail/store_query.py` (nuevo), `src/mailquery_plugins/apple_mail/emlx.py` (nuevo), `src/mailquery_plugins/apple_mail/emlx_parse.py` (nuevo), `src/mailquery_plugins/apple_mail/accounts.py` (nuevo), `tests/test_store.py`, `tests/test_emlx.py`, `tests/test_accounts.py`.
- **M06:** `src/mailquery_plugins/apple_mail/__init__.py` (nuevo), `src/mailquery_plugins/apple_mail/backend.py` (nuevo), eliminación de `src/mailquery/backends/apple_mail.py`, `src/mailquery/store.py`, `src/mailquery/emlx.py`, `src/mailquery/accounts.py`; `tests/test_apple_mail_plugin.py` (nuevo), `tests/mocks/__init__.py`.
- **M07:** `src/mailquery_plugins/outlook/com_proxy.py` (nuevo), `src/mailquery_plugins/outlook/com_client.py` (nuevo), `src/mailquery_plugins/outlook/mailboxes.py` (nuevo), `src/mailquery_plugins/outlook/messages.py` (nuevo), `src/mailquery_plugins/outlook/body.py` (nuevo), `src/mailquery_plugins/outlook/attachments.py` (nuevo).
- **M08:** `src/mailquery_plugins/outlook/__init__.py` (nuevo), `src/mailquery_plugins/outlook/backend.py` (nuevo), eliminación de `src/mailquery/backends/outlook.py`, `src/mailquery/backends/outlook_com.py`; `tests/test_outlook_plugin.py` (nuevo).
- **M09:** `pyproject.toml`, `src/mailquery/config_schema.py`, `src/mailquery/config.py`, `src/mailquery/config_writer.py`, `tests/test_config_writer.py`, `tests/test_config_reorg.py`, `tests/test_packaging.py`, `tests/fakes/plugin.py`, `tests/fakes/run_cli.py`.
- **M10:** `src/mailquery/config_cli.py`, `src/mailquery/init_wizard.py`, `src/mailquery/mailboxes_text.py`, `tests/test_config_cli_unit.py` (nuevo, ≤ 1.050 líneas).
- **M11:** `src/mailquery/search_plugins.py` (nuevo), `src/mailquery/search.py`, `src/mailquery/output.py`, `tests/test_multidriver_degradation.py` (nuevo), `tests/test_output.py`.
- **M12:** `src/mailquery/attachments/engine.py`, `tests/test_attachment_plugins.py` (nuevo).
- **M13:** `src/mailquery/cli_doctor.py` (nuevo), `src/mailquery/cli.py`, `src/mailquery/cli_help.py`, `src/mailquery/backends/base.py` (retira shim `ExcludedStoreError`), eliminación de `src/mailquery/backends/__init__.py`; `tests/test_cli_unified.py` (nuevo), `tests/test_doctor.py`, `tests/mocks/__init__.py`, `tests/help_expectations.py`.
- **M14a:** `src/mailquery/mcp_server.py`, `tests/test_mcp_server.py` (sin crecer), `tests/test_mcp_matches.py`, `tests/test_mcp_max_bytes.py`, `tests/test_mcp_text_any.py`.
- **M14b:** *(0 archivos en `src/`)* `tests/test_integration.py` (sin crecer), `tests/test_content_wiring.py` (sin crecer), `tests/test_include_mailbox_policy.py`, `tests/test_harness_install.py`, `tests/test_smoke.py` (sin crecer), `tests/fixtures/*`.
- **M15a:** *(0 archivos en `src/`)* `tests/test_outlook.py` (sin crecer), `tests/test_plugins.py` (sin crecer), `tests/test_backends.py`, `tests/test_body_sources.py`, `tests/test_uid.py`.
- **M15b:** *(0 archivos en `src/`)* `tests/test_config.py` (sin crecer), `tests/test_config_cli.py`, `tests/test_mailboxes_cli.py`, `tests/test_init_wizard.py`, `tests/test_fields.py` (sin crecer), `tests/test_mailboxes.py`.
- **M15c:** *(0 archivos en `src/`)* `tests/test_search.py` (sin crecer), `tests/test_group_count.py` (sin crecer), `tests/test_multidriver.py` (sin crecer), `tests/test_search_matches.py`, `tests/test_show_native_id.py`, `tests/test_search_cursor.py`, `tests/test_search_limits.py`, `tests/test_search_text_any.py`.
- **M15d:** *(0 archivos en `src/`)* `tests/test_attachments.py` (sin crecer), `tests/test_remote_attachments.py`, `tests/test_warnings_search.py`, `tests/test_warnings_integration.py`.
- **M15e:** *(0 archivos en `src/`)* `tests/test_cli.py` (sin crecer), `tests/test_logging.py`, `tests/test_state.py` (sin crecer).
- **M16:** `src/mailquery/__init__.py`, `src/mailquery/data/SKILL.md`, `src/mailquery/data/config.example.toml`, `docs/INTERFACES.md`, `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/config.example.toml`, `docs/recipes/01-new-mail-digest.md`, `docs/recipes/02-search-invoices.md`, `docs/security/threat-model.md`, `scripts/install.ps1`, `tests/test_architecture.py` (nuevo), `tests/test_packaging.py`, `tests/test_install_scripts.py`, `tests/test_harness_docs.py`, `tests/test_readonly.py`, `tests/test_warnings_docs.py`, `tests/test_docs_paginacion_config.py`.
- **M17:** `src/mailquery/config_schema.py`, `src/mailquery/config.py`, `src/mailquery/config_writer.py`, `src/mailquery/telemetry.py` (nuevo), `tests/test_telemetry.py` (nuevo), `tests/test_config.py`, `tests/test_config_writer.py`.
- **M18:** `src/mailquery/output.py`, `src/mailquery/mcp_server.py`, `src/mailquery/cli.py`, `src/mailquery/cli_doctor.py`, `docs/INTERFACES.md`, `docs/security/threat-model.md`, `tests/test_telemetry.py`, `tests/test_architecture.py`, `tests/test_output.py`, `tests/test_mcp_server.py`.
- **Orquestador (documentos compartidos):** los listados en [REGLAS.md](REGLAS.md).

## Fases del plan maestro

**Tabla: Fases del plan maestro**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | UCs `aprobado` en `develop` (`3b5b5f2`), plan en veredicto `ready` y aprobado por el dueño (2026-12-28), sonda de infraestructura, línea base de suite (`2333 tests, OK`), rama `feature/plugins-agnosticos-y-telemetria` y rama de lote 1 | ✅ |
| 1 Implementación | Oleadas 1 a 13 (23 milestones: M01–M13, M14a–M14b, M15a–M15e, M16–M18) en worktrees aislados por lote | ✅ |
| 2 Integración | Lotes 1 a 5 integrados con `--no-ff`, verificación independiente, conciliación en orden de IDs (UC 1 y luego UC 2), PR único a `develop` con matriz verde | ✅ |
| 3 Cierre | Estado `conciliado` en ambas UCs, checks manuales, merge según `--merge` y limpieza de ramas temporales | ✅ |

## Lotes e integración

**Tabla: Lotes de integración**

| Lote | Milestones | Rama de integración | Corridas CI esperadas |
|---|---|---|---|
| 1 | M01, M02, M03, M04 | `feature/plugins-agnosticos-y-telemetria-batch-1` | 0 (integración local; contrato transversal abierto hasta lote 4) |
| 2 | M05, M06, M07, M08 | `feature/plugins-agnosticos-y-telemetria-batch-2` | 0 (integración local; extracción de plugins antes de cableado) |
| 3 | M09, M10, M11, M12 | `feature/plugins-agnosticos-y-telemetria-batch-3` | 0 (integración local; cableado CLI/MCP cierra en lote 4) |
| 4 | M13, M14a, M14b, M15a–M15e, M16 | `feature/plugins-agnosticos-y-telemetria-batch-4` | 1 (primer push al PR único con UC 1 completa y suite 100 % verde) |
| 5 | M17, M18 | `feature/plugins-agnosticos-y-telemetria-batch-5` | 1 (push final al PR tras verificación y conciliación local de UC 1 + UC 2) + 1 post-merge en `develop` |

**Tabla: Presupuesto de integración y CI**

| Escenario | PRs | Corridas de matriz | Jobs totales (15 jobs/corrida) |
|---|---|---|---|
| Este plan (5 lotes, PR único) | 1 | 3 (2 PR + 1 post-merge) | 45 |
| Un PR por milestone (23 milestones) | 23 | 46 (23 PR + 23 post-merge) | 690 |

- **Integración de milestones y lotes:** cada milestone se desarrolla en `feature/plugins-agnosticos-y-telemetria-m<NN>` desde la punta de su lote y se integra en la rama del lote con `--no-ff` tras pasar su puerta local. Al cerrar un lote, su rama se integra en `feature/plugins-agnosticos-y-telemetria` con `--no-ff` y se elimina la rama del lote; el lote siguiente solo se abre tras cerrar el anterior.
- **PR único y conciliación local:** los lotes 1–3 se integran localmente en `feature/plugins-agnosticos-y-telemetria` sin empujar al remoto para evitar corridas CI rojas transitorias mientras se completa el cableado de UC 1. Al cerrar el lote 4 (UC 1 completa y suite 100 % verde), se empuja el PR único (`feature/plugins-agnosticos-y-telemetria` → `develop`) para obtener señal multiplataforma (macOS/Linux/Windows). En el lote 5 (final), antes del push final al PR, se ejecutan localmente sobre `feature/plugins-agnosticos-y-telemetria`: (1) verificación independiente de la implementación, (2) correcciones necesarias y (3) dos commits de conciliación secuenciales usando `docs/assets/reconciler-brief.md` en el orden exacto de sus IDs: primero `docs(prd): reconcile arquitectura-plugins-agnostica`, después `docs(prd): reconcile telemetria-desarrollo`.
- **CI existente:** `.github/workflows/tests.yml` ya ejecuta la matriz completa (12 jobs `test-suite` en 3 SO × Python 3.11–3.14 con cobertura ≥ 85 % + 3 jobs `install-scripts` = 15 jobs) únicamente en `pull_request` y `push` a `develop`, con `concurrency: cancel-in-progress: true` y `timeout-minutes` adecuados (20/15). No se planifican cambios en el workflow.
- **Versión del paquete:** `__version__` sube de `3.0.0a8` a `3.0.0a9` en M16 (UC 1) y no cambia en M17–M18 (UC 2). No se crean tags ni publicaciones, ni se toca `main`.

## Puertas

- **Milestone:** tests del ámbito del milestone en verde en solitario (`tests.one` y, cuando aplica sobre módulos nuevos o completamente cubiertos por sus tests no-CLI, `tests.cov -- <tests-del-milestone>`), verificación de límites de código (`verify-milestone.py --worktree . --base <rama-lote>`), evidencia comprometida en `evidencia/M<NN>.md` y propuestas en `work/M<NN>-proposals.md`. En M16 y M18 además pasa la suite completa (`tests.suite` y `tests.cov` global ≥ 85 %). Tras integrar M09 (y tras integrar M16 con `__version__ = "3.0.0a9"`), **el orquestador** refresca los metadatos editables en el checkout principal usando `.venv/bin/python -m pip install --no-deps --no-build-isolation -e .` (nunca dentro de un worktree temporal) y ejecuta `python3 scripts/run-test.py one tests/test_packaging.py` sobre el checkout principal para confirmar `importlib.metadata`.
- **Lote:** diff acumulado dentro de los ámbitos de escritura, integración `--no-ff` limpia; en los lotes 1–3 integración local con tests CLI legados diferidos a M15a–M15e; en el lote 4 suite completa y cobertura ≥ 85 % en verde antes del primer push al PR único (URL registrada en `BITACORA.md`); en el lote 5 revisión independiente y ambas conciliaciones locales antes del push final.
- **Fase / cierre:** todos los ACs (`AC-179…AC-196`) con evidencia, documentos consumidores sin pendientes ni textos obsoletos, `test_readonly.py`, `test_architecture.py`, `doc_14` y `doc_15` en verde, matriz CI verde y ambas UCs en `conciliado`.

## Protocolo de lanzamiento

1. **Antes de lanzar.** Ningún milestone se lanza si el veredicto del plan no es `ready`, si «Preguntas sin resolver» no está vacía o si falta la aprobación del dueño. Antes de M01, el orquestador ejecuta la sonda de infraestructura (lista modelos autorizados y lanza un subagente trivial que devuelve un token fijo), confirma que las dependencias están en 🟢, crea/resetea el worktree `.worktrees/m<NN>` a la punta del lote y pasa el commit base y la línea base de la suite.
2. **Contexto (prompt de lanzamiento `≤ subagent-prompt-lines: 25`; plantilla base ~10–15 líneas).** Cada subagente recibe únicamente punteros a `REGLAS.md` y su brief `M<NN>-<slug>.md` (y `work/M<NN>-handoff.md` solo si existe), más deltas de 1 línea de `plan-preflight.py`. Lee `AGENTS.md` (si no viene precargado), `REGLAS.md` y su brief enteros, y luego solo los rangos citados de la UC correspondiente y los puntos de entrada de código.
3. **Entregables.** Commits en `feature/plugins-agnosticos-y-telemetria-m<NN>`, evidencia compacta (`≤ 35` líneas) en `evidencia/M<NN>.md`, propuestas a documentos compartidos en `work/M<NN>-proposals.md`, nota de handoff en `work/M<NN>-handoff.md` si corresponde y mensaje final ≤ 60 líneas.
4. **Semáforos.** El subagente actualiza únicamente las fases internas de su brief `M<NN>-<slug>.md` y propone la transición. El orquestador actualiza `MASTER-PLAN.md` mediante `plan-state.py set-status`/`set-phase` y registra eventos cerrados en `work/execution-log.jsonl` mediante `plan-log.py add` (commiteados tras cada merge de milestone).
5. **Cierre de milestone y lote.** El orquestador verifica la telemetría del subagente (`session-telemetry.py`) y la puerta consolidada (`verify-milestone.py --evidence --proposals`), integra con `--no-ff`, elimina el worktree, registra `plan-log.py add` + `plan-state.py set-status` y commitea el seguimiento. Al cerrar el lote genera el brief de punteros con `prepare-scribe-brief.py`, delega en `scribe` la sincronización de documentos compartidos y `plan-log.py render --output BITACORA.md`, y audita la sesión raíz con `session-telemetry.py --orchestrator-health --cursor`.
6. **Defectos y bloqueos.** Un defecto descubierto tras cerrar devuelve el milestone a 🟡 y se registra en `BITACORA.md`. Cualquier contradicción o cambio fuera de ámbito se devuelve al orquestador sin improvisar; las respuestas HITL se registran en `DECISIONES.md`.
