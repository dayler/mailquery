# M01 — Evidencia

- **Rama:** `feature/filtros-de-exclusion-m01`, worktree `/tmp/mailquery-wt/filtros-de-exclusion-m01`.
- **Commit base del lote:** `2315619` (`docs(plan): prepare phase 0 for the exclusion filters unit`).
- **Línea base de la suite:** 1960 tests, `OK (skipped=8)`, 0 fallos en `develop` (`2c68a4c`).
- **Intérprete:** `~/dev/github/mailquery/.venv/bin/python`.
- **Commits de trabajo:** `9ac2ea0` (encabezado del brief), `790b7b2` (motor y CLI), `24843fe` (tests) y el commit que añade esta evidencia.

## Comandos y resúmenes

Cada grupo se ejecutó solo con la forma de `REGLAS.md` (`-k <grupo>`); los logos están en `/tmp/mailquery-logs/filtros-de-exclusion/M01/`.

**Tabla: Gates por grupo**

| Gate | Comando | Salida | Resultado |
|---|---|---|---|
| `ut_sr_23` | `python -B -m unittest discover -s tests -t . -k ut_sr_23` | `Ran 14 tests in 0.199s` / `OK` | exit 0 |
| `ut_cli_21` | `python -B -m unittest discover -s tests -t . -k ut_cli_21` | `Ran 2 tests in 0.118s` / `OK` | exit 0 |
| `ut_atc_09_04` | `python -B -m unittest discover -s tests -t . -k ut_atc_09_04` | `Ran 1 test in 0.082s` / `OK` | exit 0 |
| `test_tc_03` | `python -B -m unittest discover -s tests -t . -k test_tc_03` | `Ran 2 tests in 2.014s` / `OK` | exit 0 |

**Tabla: Suite completa**

| Ejecución | Comando | Resumen | Resultado |
|---|---|---|---|
| Gate (primera) | `python -B -m unittest discover -s tests -t .` | `Ran 1976 tests in 182.233s` / `OK (skipped=9)` | exit 0 |
| Repetición verbose (conteo de skips) | `python -B -m unittest discover -s tests -t . -v` | `Ran 1976 tests in 181.070s` / `OK (skipped=8)` | exit 0 |
| Cobertura | `python -B -m coverage run -m unittest discover -s tests -t .` | `Ran 1976 tests in 224.797s` / `OK (skipped=8)` | exit 0 |

- 0 fallos en las tres ejecuciones. Los 8 skips de la ejecución verbose son los condicionales de siempre: `SmokeAttOutlook` (macOS sin Outlook clásico), `SMOKE-MCP.05` (condición externa), `UT-INS-01.01–.03` (solo win32 + PowerShell), `InstallPs1Test.test_dry_run` y `test_script_parses` (PowerShell ausente) y `OL-05.02` (host Windows real). Ninguno es de `src/` ni de M01.
- La primera ejecución registró `skipped=9`: un skip de `test_smoke` dependiente de condiciones del entorno (pipx/cliente real) que no apareció en las dos repeticiones. No hubo ningún fallo.
- Frente a la línea base (`1960` tests), la suite tiene `1976` tests: +16 = 14 (`UT-SR-23`) + 2 (`UT-CLI-21`). `UT-ATC-09.04` se actualizó sin cambiar de número.

## Tests

**Tabla: Tests nuevos**

| ID | AC | Archivo | Casos |
|---|---|---|---|
| UT-SR-23.01–.03 | AC-117 | `tests/test_search.py` | nombre o dirección, comodines, mayúsculas y acentos; OR entre valores y coma como un solo patrón; convivencia con `--from` |
| UT-SR-23.04–.06 | AC-118 | `tests/test_search.py` | términos AND dentro del valor; OR entre valores sin aplanar; U+200B en el asunto |
| UT-SR-23.07–.10 | AC-119 | `tests/test_search.py` | `--limit`, página por defecto y `--count`; grupos y `W_RESULTS_TRUNCATED`; `--max-bytes`; todo excluido ⇒ `count: 0` + `hint` + exit 0 |
| UT-SR-23.11–.13 | AC-120 | `tests/test_search.py` | `E_UNBOUNDED_SCAN`; `scan.candidates`/`scan.messages_read` sin los excluidos y su cuerpo sin leer; `[search].max_scan` sobre los candidatos que quedan |
| UT-SR-23.14 | AC-121 | `tests/test_search.py` | valores vacíos, solo espacios y solo U+200B |
| UT-CLI-21.01 | AC-122 | `tests/test_cli.py` | `E_USAGE` (exit 2) en `new`, `show`, `attachment`, `mailboxes` y `doctor` |
| UT-CLI-21.02 | AC-122 | `tests/test_cli.py` | textos literales de "Ayuda" de `--not-from` y `--not-subject` en `search --help` |

**Tabla: Tests existentes cambiados**

| ID | Archivo | Motivo |
|---|---|---|
| UT-ATC-09.04 | `tests/test_cli.py` | D-05: el epílogo deja de decir `Repeating a flag is AND`; el test ahora exige literalmente `Repeating a positive filter is AND too.`, `--not-from excludes messages whose sender name or address matches the value`, `--not-subject excludes messages whose subject matches every term of the value` y `Repeating an exclusion drops a message that matches any of its values.` |

- Todos los tests fijan sus esperados con literales (`count`, textos de ayuda, códigos de error, `hint`, warnings y campos JSON); no importan constantes del módulo probado como esperado.
- Vehículo de `UT-SR-23`: el doble de plugin de `tests/fakes/plugin.py` con filas construidas en el test (10 filas para AC-117…AC-121), porque el fixture de Apple Mail no tiene remitentes `jira`/`hubspot`, ni asuntos `weekly report`/`statuspage`, ni un U+200B. El núcleo que se prueba es agnóstico del driver y recibe las mismas filas de contrato. Ver "Desviaciones y pendientes".

## Goldens

Ninguno creado ni cambiado.

## Cobertura de los módulos tocados

Salida de `python -m coverage report --include=src/mailquery/search.py,src/mailquery/cli.py`.

**Tabla: Cobertura de M01**

| Módulo | Stmts | Miss | Branch | BrPart | Cobertura |
|---|---|---|---|---|---|
| `src/mailquery/cli.py` | 1313 | 88 | 434 | 28 | 92.8% |
| `src/mailquery/search.py` | 1387 | 55 | 504 | 26 | 95.1% |
| TOTAL | 2700 | 143 | 938 | 54 | 94.0% |

## Espacios y resumen del diff

- `git diff --check 2315619` ⇒ sin salida, exit 0.
- `git diff --stat 2315619` ⇒ 5 archivos, `471 insertions(+), 5 deletions(-)`; el detalle por archivo está en el commit `24843fe` y en este commit de documentación.

## Ayuda de `search`

Salida de `search --help` guardada en `/tmp/mailquery-logs/filtros-de-exclusion/M01/search_help.txt`. Tras normalizar espacios, contiene literalmente los textos de la unidad:

- `--not-from`: `exclude messages whose sender name or address matches: substring or wildcards; the whole value is one pattern; repeatable (a message matching any value is excluded)`
- `--not-subject`: `exclude messages whose subject matches: substring or wildcards * and ?; words separated by spaces are AND; repeatable (a message matching any value is excluded)`
- Epílogo: `Repeating a positive filter is AND too.`, `--not-from excludes messages whose sender name or address matches the value; the whole value is one pattern. --not-subject excludes messages whose subject matches every term of the value. Repeating an exclusion drops a message that matches any of its values. An empty value does not filter.`
- Ejemplo nuevo: `mailquery search --since 2w --not-from "*@jira.*" --not-subject statuspage` (el test de contrato de ayuda lo parsea).

## Decisiones aplicadas

- **D-04.** `--not-from`: cada valor saneado es un patrón único; se descarta si coincide alguno (OR). `--not-subject`: cada valor se sanea y se parte en términos AND propios; se descarta si alguna tupla coincide entera (OR entre valores, AND dentro). No se aplana con `_filter_terms(..., split=True)` sobre la tupla completa.
- **D-05.** `_SEARCH_EPILOG` distingue repetición de filtros positivos (AND) y de exclusiones (descarta cualquier coincidencia), con ejemplo; `UT-ATC-09.04` actualizado en el mismo commit.
- **D-06.** Las exclusiones se aplican dentro de `_apply_pattern_filters`, al principio, antes de `_filter_recipients` (un excluido no abre destinatarios) y antes de `candidates += len(rows)`. `_require_bounded_scan` no las incluye.

## Desviaciones y pendientes

- **Vehículo de `UT-SR-23`.** El enunciado del catálogo dice "sobre Apple Mail"; los casos se ejecutan sobre el doble de plugin con filas a medida porque el fixture nativo no tiene los remitentes ni el carácter invisible que piden los casos. No hay, por tanto, un caso de exclusión sobre el fixture nativo de Apple Mail. Propuesta en `work/M01-propuestas.md`; decisión del orquestador.
- **`max_scan` en UT-SR-23.13.** El mínimo válido de `[search].max_scan` es 100, así que el caso usa `max_scan = 100` y un conjunto de 120 filas (40 excluidas ⇒ 80 candidatas). Cumple "menor que los candidatos sin exclusión y no menor que los que quedan".
- **`--max-bytes` en UT-SR-23.09.** El mínimo de `--max-bytes` es 4096; el caso alarga los asuntos para que el corte ocurra dentro de las 6 filas no excluidas y el `W_RESULTS_TRUNCATED` literal cuente solo esas.
- **`scan.messages_read` en UT-SR-23.12.** Con `--text factura --since 2w --not-from jira` quedan 8 candidatos y se leen 8 cuerpos; las 2 filas `jira` no se leen (`load_body` se llama 8 veces y `scan.candidates`/`scan.messages_read` valen 8).
- **Skip extra de la primera suite.** Ver "Comandos y resúmenes": condición de `test_smoke`, no de M01; repetido con `-v` y con cobertura da 8, igual que la línea base.
- **Texto retirado del PRD.** El PRD §12.2 dice hoy "Repetir un flag también es AND" (CL-06); la fila RC-06 debe quedar con la distinción positiva/exclusión al integrar.