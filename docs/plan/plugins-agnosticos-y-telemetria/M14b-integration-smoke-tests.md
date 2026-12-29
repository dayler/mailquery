# M14b — Sincronización de tests de integración, contenido, harness y humo

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 10 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m14b`, creada desde la punta de la rama de lote.
- **Commit base:** `d5c3540`. **Línea base de suite:** los 5 módulos en ROJO por R-01/D-05 (imports de módulos retirados y aserciones de contrato legado), más fallos de ruta real del plugin `apple_mail` preexistentes (ver «Verificación de ruta real»). Registrar el conteo exacto de fallos/skips por módulo en la evidencia antes de sincronizar.
- **Depende de:** M13 (`cli.py`, `cli_doctor.py`, `cli_help.py`); usa el patrón de fixtures de M14a. **Usado por:** M16.
- **ACs:** AC-183, AC-186, AC-188 (sincronización de integración, contenido, políticas de buzón, instalador de harness y tests de humo).
- **Directorio de logs:** `/tmp/mplan-plugins-agnosticos-y-telemetria` (`UV_CACHE_DIR=/tmp/mplan-plugins-agnosticos-y-telemetria/uv-cache`).
- **IDs de prueba nuevos:** no pre-registrar; si un test requiere marca en `docs/tests/`, proponer en `work/M14b-proposals.md`. `UT-PL-12` libre (plugin `apple_mail`, unidad de fix aparte).

## Objetivo

Sincronizar las aserciones de contrato (sobre plano de errores, `<driver>:` obligatorio, `cursors`, `source.location`, retirada de `excluded_stores`, `--version` sin `backend`) y los imports/harness retirados en los 5 módulos de integración/humo y sus fixtures (**0 cambios en `src/`**), sin crecer los legados sobre su límite. Verificar y registrar (sin enmascarar) los fallos de ruta real del plugin `apple_mail`; el fix va a unidad aparte (M16).

## Alcance

- Actualizar (0 cambios en `src/`):
  - `tests/test_integration.py` (sin crecer sobre 2.927 líneas).
  - `tests/test_content_wiring.py` (sin crecer sobre 2.173 líneas).
  - `tests/test_include_mailbox_policy.py` (≤ 337 líneas).
  - `tests/test_harness_install.py` (≤ 265 líneas).
  - `tests/test_smoke.py` (sin crecer sobre 1.317 líneas).
  - `tests/fixtures/*`.

## Fuera de alcance

- `src/*` (0 cambios): ni `plugins/runtime.py` ni `mailquery_plugins/apple_mail/backend.py` se tocan en M14b; el fix de los 2 bugs va a M16 (propuestas en `work/M14b-proposals.md`).
- `mcp_server.py` y `test_mcp_*.py` (M14a, cerrado).
- `E_OUTLOOK_NOT_RUNNING` en `test_outlook.py`/`test_cli.py`/`test_platform_errors.py`/`test_init_wizard.py` (M15); `src/mailquery/data/SKILL.md` (M16/scribe). En M14b solo el docstring `test_smoke.py:1222`.
- Tests CLI legados (M15a–M15e).

## Ámbito de escritura

- `tests/test_integration.py` (sin crecer)
- `tests/test_content_wiring.py` (sin crecer)
- `tests/test_include_mailbox_policy.py`
- `tests/test_harness_install.py`
- `tests/test_smoke.py` (sin crecer)
- `tests/fixtures/*`
- `docs/plan/plugins-agnosticos-y-telemetria/M14b-integration-smoke-tests.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M14b.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M14b-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M14b-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `d5c3540` (relocalizar por encabezado si cambian):

- RF-112 L65–91; RF-114 L92–121; RF-116 L122–146 (sobre plano); RF-117 L147–159 (`--version`/`mailboxes`/`source.location`); RF-118 L160–178 (`execution` L175, `native_ids` diferido L170).
- RNF-21 L309; `### Elementos que se eliminan` L314–324; `### Riesgos` L325–329.
- AC-183 L340–345; AC-186 L346–349; AC-188 L350–354.
- Conciliación: RC-35 L421 (harness/MCP, ya en `work/M14a-proposals.md`), RC-24 L410 (`--version` sin backend), RC-26 L412 (`attachment`, PRD `12.11` ⇒ M16), RC-30 L416 (`excluded_stores`), RC-22 L422.

## Puntos de entrada en código

En `d5c3540` (relocalizar por búsqueda si cambian):

**Tabla: Imports/harness retirados y aserciones a sincronizar por módulo**

| Módulo | Retirado / a sincronizar |
|---|---|
| `test_integration.py` | imports L34 `backends.apple_mail.AppleMailBackend`, L1352/1571/1613 `tests.fakes.plugin outlook`, L1369/1386/1636/1667 `backends.get_backend`, L1487 `backends.outlook.OutlookBackend`, L1596 `outlook_com`; `run_backend` L1624–1648 (apple_mail→`cli.main` L1626–1634; outlook→`get_backend` retirado L1636); aserciones L957, L1100–1101, L1198, L1232+ (TC-10 multi-driver), L1788/1800/1809/1820, L1838–1839, L1956/1978/1982–83, L2019–2020, L2233–2234, L2531 |
| `test_content_wiring.py` | L30 `get_backend, outlook_com` (retirados) |
| `test_smoke.py` | `version_line_regex` L48–59 (codifica `backend {backend}`, usado L380 ⇒ actualizar a `--version` sin backend); L354 `source.emlx_path`, L420 `excluded_stores`, L1028 `["source"]["emlx_path"]`, L1297 `payload["error"]["code"]`; docstring `E_OUTLOOK_NOT_RUNNING` L1222 |
| `test_harness_install.py` | L222 `payload["error"]["code"]` (sobre plano) |
| `test_include_mailbox_policy.py` | aserciones de contrato `<driver>:`/`scope` |

Imports vigentes de referencia (`test_integration.py`): L33 `cli`, L35 `registry.BackendRegistry/package_version`, L36–38 config/search/state, L39–44 `tests.fakes.plugin`, L46 fixtures, L71 `show_helpers.shown_message`.

Patrón de fixtures M14a (reutilizar): `_apple_mail_entry(fixture)` fuerza `capabilities["execution"]="direct"` + parche `BackendRegistry`; uids `apple_mail:<id>`; config `[scope."apple_mail:<etiqueta>"]`; `close_logging_handlers` (`cli_doctor.py` L68). Ver `work/M14a-handoff.md`, `work/M14a-proposals.md`, `evidencia/M14a.md`.

## Refactors previos

M14a (merge `59c9209`): `mcp_server.py` sobre plano; hallazgos de ruta real `apple_mail` (ver abajo).

## Decisiones aplicables

- **D-03/D-04/D-05:** 0 archivos en `src/`; sin crecer legados > 1.050; gates `tests.one`; verde global diferido a M16.
- **D-09 (`DECISIONES.md` L35):** `execution` se expone solo si el plugin lo declara; default runtime `worker_thread`.
- **R-01:** regresión transitoria de tests legados BY DESIGN hasta sync.

## Verificación de ruta real del plugin apple_mail (preexistente, NO enmascarar)

`test_smoke.py` ejecuta el CLI real en subproceso con plugins instalados sobre fixture (install L177/745/924, run L64/218/400/986, MCP `Popen` L1074) ⇒ afloran 2 bugs reales del plugin (preexistentes post-M13/M14a, NO causados por M14b):

- `search`/`new`/`mailboxes` → `E_PLUGIN_FAILED`: el backend abre SQLite en el hilo llamador y lo usa desde el worker (`execution="worker_thread"`, afinidad de hilo).
- `attachment` → «driver 'apple_mail' failed» + `invalid result for parse_native_id`: validador `runtime.py:591 _valid_str` (solo str) vs contrato base `backends/base.py:277` (`int|str`); `AppleMailBackend.parse_native_id` devuelve `int` (L317).
- `show` → OK.

Reglas: NO cambiar aserciones para que pasen con el bug; NO `skipIf` sobre la ruta del bug sin registrar. Los tests in-process de `test_integration.py` usan el patrón M14a (force `direct`) para aislar el contrato CLI; la ruta real se verifica en `test_smoke.py`. Si el bug impide verde en un caso de humo, dejarlo fallando, consignarlo en evidencia + **handoff inmediato** (único caso donde el gate puede no dar verde); el orquestador enruta el fix.

## Fix propuesto (unidad aparte M16, NO M14b)

Registrar en `work/M14b-proposals.md` con AMBAS opciones y consecuencia contractual:

- **Bug SQLite (afinidad de hilo):**
  - Opción A (preferida, coherente con spec): diferir la apertura de la conexión SQLite al hilo worker (patrón diferido de `native_ids`, RF-118 L170), manteniendo `execution="worker_thread"` y `UT-PL-09.01` verde.
  - Opción B: declarar `execution="direct"` (`apple_mail/backend.py` L59) por afinidad de hilo (RF-118 L175, como COM STA). Consecuencia: rompe `UT-PL-09.01` (`test_apple_mail_plugin.py:121–136` asserts `worker_thread`) ⇒ actualizar ese test + propuesta de cambio de capacidad (D-09).
- **Bug validador `parse_native_id`:** `runtime.py:591 _valid_str` → validador `int|str` según `base.py:277` (bug-fix, no cambio de contrato). Alternativa: el plugin devuelve `str` (cambia contrato del plugin).
- Scope del fix: `src/mailquery_plugins/apple_mail/**` + `src/mailquery/plugins/runtime.py` + `tests/test_apple_mail_plugin.py`. Enrutado a M16.
- **Hallazgo adicional de M14b (`recipients()` en `show`):** `_fetch_recipients` devuelve claves `int` (`apple_mail/backend.py:590–596`) y `show` las busca con el uid nativo `str` (`search.py:1045`, `1062–1072`, `1128–1129`); `to`/`cc` salen vacíos (`TC-01.07`, `TC-01.10`, `TC-05.01`). Ambas opciones y su consecuencia contractual están en `work/M14b-proposals.md`; enrutado a M16.

## Fases

**Tabla: Fases de M14b**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Sincronizar `test_integration.py`, `test_content_wiring.py` y `tests/fixtures/*` (imports/harness retirados, aserciones, patrón M14a) | ✅ |
| 2 | Sincronizar `test_include_mailbox_policy.py`, `test_harness_install.py`, `test_smoke.py` (`version_line_regex`, sobre plano, `source.location`, `excluded_stores`); verificar ruta real y registrar bugs sin enmascarar | ✅ |
| 3 | Ejecutar los 5 módulos con `tests.one`, verificar límites, escribir evidencia + propuestas | ✅ |

## Pruebas

- Comando: `python3 scripts/run-test.py one tests/test_integration.py tests/test_content_wiring.py tests/test_include_mailbox_policy.py tests/test_harness_install.py tests/test_smoke.py`

## Documentación

Ninguna (propuestas en `work/M14b-proposals.md` si cambia marca en `docs/tests/` o la capacidad declarada).

## Actualizaciones de especificación

Ninguna directa (el fix de contrato va a M16 vía propuestas).

## Puertas

- `python3 scripts/run-test.py one tests/test_integration.py tests/test_content_wiring.py tests/test_include_mailbox_policy.py tests/test_harness_install.py tests/test_smoke.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más: conteo baseline de fallos/skips por módulo antes de sync; confirmación de 0 cambios en `src/` y 0 crecimiento de `test_integration.py`/`test_content_wiring.py`/`test_smoke.py`; registro de los 2 bugs de ruta real (sin enmascarar) y su enrutamiento a M16.

## Definición de Hecho

- Los 5 módulos sincronizados sin violar límites de `AGENTS.md`; imports/harness retirados sustituidos; `version_line_regex` actualizado.
- Verde salvo los casos de ruta real bloqueados por los bugs del plugin, registrados como fallos conocidos y enrutados a M16 (D-05 difiere el verde global a M16); ningún otro fallo pendiente.
- Propuestas de fix (ambas opciones + consecuencia contractual) en `work/M14b-proposals.md`.
- Evidencia comprometida en la rama del milestone.

## Registro de progreso

**Tabla: Registro de progreso de M14b**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1 | `test_integration.py` (2922) y `test_content_wiring.py` (2150) sincronizados; fixtures `make_fixtures.py` con scopes prefijados y nuevo `tests/fixtures/plugin_harness.py`; goldens de contrato actualizados (`ea0b683`). |
| 2026-12-28 | 2 | `test_include_mailbox_policy.py` (330), `test_harness_install.py` (265) y `test_smoke.py` (1316) sincronizados; `version_line_regex` validada contra `_version_line()` real para ambos drivers; smoke real saltado en este host (4 clases, 0 tests). |
| 2026-12-28 | 3 | Gate: `Ran 181 tests in 25.309s` — `FAILED (failures=23, skipped=4)`; los 23 fallos son bugs preexistentes de `apple_mail` (20 `parse_native_id` + 3 `recipients`), documentados y enrutados a M16; `verify-milestone` PASS en `ea0b683`; evidencia, handoff y propuestas redactados. |