# Evidencia — puerta de cierre lote 3 (runner-b3, parte 1: gate en batch-3)

- **Rol:** `test-runner-b3` (apoyo del orquestador). Solo ejecutó las puertas del brief y escribió esta evidencia; no implementó código ni tests, no hizo merge ni push.
- **Worktree:** `/Users/dayler/dev/github/mailquery/.worktrees/batch-3`.
- **Rama:** `feature/plugins-agnosticos-y-telemetria-batch-3`.
- **Base de lote:** `dc962dc` (punta de unidad / cierre B2).
- **Punta al ejecutar la puerta:** `b440072` (`docs(plan): add batch-3 close runner brief`); el código del lote está en `92795fa` (`docs(plan): record W8 merge of M12 into batch-3`, merge `bdb8811`). El brief decía `92795fa`; `b440072` solo añade el brief del runner y no toca `src/`, `tests/` ni `scripts/`.
- **Logs:** `/tmp/mplan-plugins-agnosticos-y-telemetria/runner-b3-one.log` (salida completa del gate 1) y `runner-b3-verify.log` (`git diff --stat` del gate 2); el resto del gate 2 entró directamente por ser corto.
- **Árbol limpio en el gate:** `git status --short` vacío antes y después de las ejecuciones (`verify-milestone.py`: `clean: True`).

## Estado de la puerta

**GREEN** — ambos bloques de la puerta pasan sin `FAIL`, sin `ERROR`, sin skips y con exit 0.

**Tabla: Resultados de la puerta de cierre del lote 3 (parte 1)**

| Bloque | Comando | Resultado |
|---|---|---|
| 1. Grupos de test del lote (M09–M12), 7 módulos juntos, no verboso | `python3 scripts/run-test.py one tests/test_config_writer.py tests/test_config_reorg.py tests/test_config_cli_unit.py tests/test_multidriver_degradation.py tests/test_output.py tests/test_attachment_plugins.py tests/test_cli_style.py` | `Ran 93 tests in 0.279s` — `OK`, exit 0, **0 skips** (log `runner-b3-one.log`). El `Ran N` real es 93, igual al esperado `~93` (15+19+15+30+6+8 = 93). |
| 2. Verificación consolidada + diff | `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base dc962dc --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check dc962dc...HEAD && git diff --stat dc962dc...HEAD` | `status: PASS`, `functional_status: PASS`, `telemetry_status: none`, `clean: True`, `commits: 34`, `python_files_checked: 18`, `diff_stat: 41 files changed, 4522 insertions(+), 1025 deletions(-)`; `git status --short` vacío; `git diff --check` sin salida (exit 0). Exit global 0. |

El único `exit` distinto de 0 no se produjo: el bucle `&&` del gate 2 recorrió todos los comandos. No hubo `FAIL`, `ERROR` ni skips conocidos; no aplica diagnóstico rojo ni handoff.

## Conteo por módulo (esperado vs. observado)

El brief daba los conteos esperados por módulo: `test_config_writer.py` 15, `test_config_reorg.py` 19, `test_config_cli_unit.py` 15, `test_multidriver_degradation.py` 30, `test_output.py` 6, `test_attachment_plugins.py` 6 y `test_cli_style.py` con el resto (suma total 93). La corrida conjunta produjo `Ran 93 tests`, coherente con esa suma; no se ejecutaron los módulos por separado en esta puerta (sería redundante con el gate conjunto y con la evidencia de cada milestone).

## Interacción M10 × M11 × M12

La corrida conjunta de los 7 módulos valida que los tres bloques conviven en el mismo proceso de test:

- **M10 (config CLI, escritor, reorg e init):** `test_config_writer.py`, `test_config_reorg.py` y `test_config_cli_unit.py` pasan junto al resto, lo que confirma el import sano de `config_cli` y de los módulos de configuración reestructurados (`config.py`, `config_schema.py`, `config_writer.py`, `init_wizard.py`, `mailboxes_text.py` según el diff del lote).
- **M11 (degradación de búsqueda y cursores):** `test_multidriver_degradation.py` (30 tests) pasa junto a los módulos de M10 y M12, confirmando la degradación de `search_plugins` y el cableado de `search.py` sin interferencias de configuración ni del motor de adjuntos.
- **M12 (motor de adjuntos agnóstico):** `test_attachment_plugins.py` (6 tests) pasa en la misma corrida, con los eventos `plugin_unavailable command=attachment` esperados en la salida, sin fallos ni import de `mailquery.cli`.

No aparecieron fallos de importación cruzada ni interferencias de estado global entre módulos.

## Diff frente a la base

Salida literal de `git diff --stat dc962dc...HEAD` en `b440072` (capturada antes de añadir este archivo; el commit de evidencia solo añade `evidencia/runner-b3-close.md`):

```text
 .../plugins-agnosticos-y-telemetria/BITACORA.md    |   60 ++
 .../M09-packaging-config.md                        |    9 +-
 .../M10-config-cli-init-mailboxes.md               |    7 +-
 .../M11-search-degradacion-cursors.md              |    9 +-
 .../M12-attachments-search-tests.md                |    9 +-
 .../evidencia/M09.md                               |   97 ++
 .../evidencia/M10.md                               |   84 ++
 .../evidencia/M11.md                               |   58 ++
 .../evidencia/M12.md                               |   88 ++
 .../work/M09-brief.md                              |   50 +
 .../work/M09-handoff.md                            |   67 ++
 .../work/M09-proposals.md                          |   39 +
 .../work/M10-brief.md                              |   45 +
 .../work/M10-handoff.md                            |   56 ++
 .../work/M10-proposals.md                          |   52 +
 .../work/M11-brief.md                              |   45 +
 .../work/M11-handoff.md                            |   57 ++
 .../work/M11-proposals.md                          |   59 +
 .../work/M12-brief.md                              |   44 +
 .../work/M12-handoff.md                            |   48 +
 .../work/M12-proposals.md                          |   49 +
 .../work/runner-b3-brief.md                        |   35 +
 pyproject.toml                                     |    9 +-
 src/mailquery/attachments/engine.py                |   22 +-
 src/mailquery/config.py                            |  133 +--
 src/mailquery/config_cli.py                        |  169 ++--
 src/mailquery/config_schema.py                     |   63 +-
 src/mailquery/config_writer.py                     |   13 +-
 src/mailquery/init_wizard.py                       |  346 +++----
 src/mailquery/mailboxes_text.py                    |   58 +-
 src/mailquery/search.py                            |  807 ++++++---------
 src/mailquery/search_plugins.py                    |  537 ++++++++++
 tests/fakes/plugin.py                              |   10 +-
 tests/fakes/run_cli.py                             |   24 +-
 tests/test_attachment_plugins.py                   |  497 ++++++++++
 tests/test_cli_style.py                            |    9 +-
 tests/test_config_cli_unit.py                      |  519 ++++++++++
 tests/test_config_reorg.py                         |  140 ++-
 tests/test_config_writer.py                        |   31 +-
 tests/test_multidriver_degradation.py              | 1045 ++++++++++++++++++++
 tests/test_packaging.py                            |   48 +-
 41 files changed, 4522 insertions(+), 1025 deletions(-)
```

Resumen: 41 archivos, +4522 / -1025. Incluye los 7 módulos de test (uno de ellos legado actualizado, `test_cli_style.py`, y `test_packaging.py` ajustado en M09), los módulos de `src/` de M10–M12, `pyproject.toml`, documentación del plan y el brief del runner.

## Legados ausentes y alcance no ejecutado

- **Legados CLI rojos BY DESIGN (no ejecutados, fuera de esta puerta):** `test_config_cli`, `test_init_wizard`, `test_mailboxes_cli`, `test_cli`, `test_attachments`, `test_remote_attachments`; siguen rojos por diseño hasta M15b.
- **`test_packaging.py`:** no se ejecutó en esta puerta de worktree; se valida completo (PKG-01.02 sin skip de metadatos editables) en el checkout principal tras el merge a unidad (parte 2, instrucción posterior del orquestador).
- **Suite completa:** not run (D-05; reservada a M16/M18).
- **Cobertura:** not run (la acotada por módulo ya está en `evidencia/M09.md`–`M12.md`: `config_writer` 96.6 %, `mailboxes_text` 90.5 %, `search_plugins` 93.8 %; la global se difiere a M16/M18).
- **Legados sobre límite sin crecimiento (tolerados por verify, no es violación):** `attachments/engine.py` 975, `plugins/api.py` 876, `output.py` 1915, `search.py` 3124, `cli.py`; `python_files_checked: 18` sin infracciones.

## Higiene y cierre

- Sin datos reales de buzón en esta evidencia: solo rutas del worktree, commits, comandos y salida acotada de test/verify.
- Sin cambios en `src/`, `scripts/`, `tests/`, documentos compartidos ni briefs/evidencia M0X; único archivo escrito y commiteado por el runner: esta evidencia.
- Commits en inglés, docs only, en la rama batch-3 (sin merge ni push).
