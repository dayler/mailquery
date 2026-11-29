# M04 — Evidencia

- **Rama:** `feature/filtros-de-exclusion-m04`, worktree `/tmp/mailquery-wt/filtros-de-exclusion-m04`.
- **Commit base del lote:** `c4e8ff9` (`docs(plan): close M01 and record its evidence`).
- **Línea base de la suite:** 1976 tests, `OK (skipped=8)`, 0 fallos en `c4e8ff9`.
- **Intérprete:** `~/dev/github/mailquery/.venv/bin/python`.
- **Commits de trabajo:** `d9ccec4` (documentación y encabezado del brief), `8d2f8b2` (`DOC-25`) y el commit que añade esta evidencia y las propuestas.
- **Logs:** `/tmp/mailquery-logs/filtros-de-exclusion/M04/`.

## Comandos y resúmenes

Cada grupo se ejecutó solo con la forma de `REGLAS.md` (`-k <grupo>`).

**Tabla: Gates por grupo**

| Gate | Comando | Salida | Resultado |
|---|---|---|---|
| `doc_25` | `python -B -m unittest discover -s tests -t . -k doc_25` | `Ran 3 tests in 0.013s` / `OK` | exit 0 |
| `doc_14` | `python -B -m unittest discover -s tests -t . -k doc_14` | `Ran 11 tests in 0.190s` / `OK` | exit 0 |
| `doc_15` | `python -B -m unittest discover -s tests -t . -k doc_15` | `Ran 13 tests in 1.073s` / `OK` | exit 0 |
| `test_tc_03` | `python -B -m unittest discover -s tests -t . -k test_tc_03` | `Ran 2 tests in 2.066s` / `OK` | exit 0 |
| Paridad README | `python -B -m unittest discover -s tests -t . -k doc_02` | `Ran 3 tests in 0.010s` / `OK` | exit 0 |

**Tabla: Suite completa**

| Ejecución | Comando | Resumen | Resultado |
|---|---|---|---|
| Gate (primera, con otras suites del lote corriendo) | `python -B -m unittest discover -s tests -t .` | `Ran 1979 tests in 161.963s` / `FAILED (failures=2, skipped=9)` | exit 1 |
| Gate (repetición con los otros worktrees inactivos) | `python -B -m unittest discover -s tests -t .` | `Ran 1979 tests in 164.392s` / `OK (skipped=8)` | exit 0 |

- La primera ejecución falló solo en `test_smoke_new_07_within_p95_budget` y `test_smoke_new_10_doctor_failures` (`tests/test_smoke.py`, líneas 586 y 658). Ambas comparan una instantánea de `~/.mailquery` real tomada al inicio de la clase con la del final; la única diferencia era el `mtime` del directorio `~/.mailquery/tmp`, sin ningún archivo creado o conservado. Los dos tests volvieron a fallar ejecutados solos, y en ambos casos el `mtime` de `~/.mailquery/tmp` cambió durante la ventana en que otra suite del lote corría en otro worktree (`M02` ejecutó su suite completa a las 15:04–15:07 y otra repetición a las 15:07–15:10; en medio, `~/.mailquery/tmp` cambió a las 15:05, 15:06:20 y 15:08:23, también con este worktree inactivo). No es atribuible a M04: el diff no toca `src/` ni `tests/test_smoke.py`, y la repetición con los otros worktrees inactivos pasó entera.
- Los 8 skips de la ejecución verde son los condicionales de siempre (los mismos que documenta la evidencia de M01): `SmokeAttOutlook`, `SMOKE-MCP.05`, `UT-INS-01.01–.03`, `InstallPs1Test.test_dry_run`, `test_script_parses` y `OL-05.02`. La primera ejecución registró 9 por la condición externa de `test_smoke` que también aparece y desaparece en las repeticiones de M01 y M02.
- Frente a la línea base (1976 tests), la suite tiene 1979: +3 = los tres casos de `DOC-25`. Cero fallos en la ejecución válida.

## Goldens

Ninguno.

## Tests

**Tabla: Tests nuevos**

| ID | Requisitos | Archivo | Casos |
|---|---|---|---|
| `DOC-25.01` | RF-73, RF-95 | `tests/test_integration.py` | `README.md` y `README.es.md` documentan `--not-from`, `--not-subject`, `not_from`, `not_subject`, la repetición (se descarta lo que coincide con cualquiera de sus valores), que solo existen en `search`, que no acotan y la recomendación de patrones de dominio o de dirección completos; cada idioma con sus literales. |
| `DOC-25.02` | RF-73, RF-95 | `tests/test_integration.py` | `skills/mailquery/SKILL.md` documenta lo mismo en inglés, incluida la repetición frente a los filtros positivos y la recomendación de patrones completos. |
| `DOC-25.03` | RF-73, RF-95 | `tests/test_integration.py` | Los cuatro documentos consumidores no conservan `repeatable\s+flags\s+are\s+AND` ni `Repetir\s+un\s+flag\s+también\s+es\s+AND` (regex multilínea sobre el texto crudo; el texto obsoleto de la skill se partía en dos líneas y el de `INTERFACES.md` estaba en una). |

- Los tres casos esperan literales escritos a mano en el test; no importan constantes del módulo probado. `DOC-25.03` habría fallado en `c4e8ff9`: los dos patrones casan con los textos que se retiraron.
- Tests existentes cambiados: ninguno.

## Textos obsoletos de CL-06

Búsqueda con espacios normalizados sobre `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `docs/INTERFACES.md`:

```text
repeatable\s+flags\s+are\s+AND        -> 0 resultados
Repetir\s+un\s+flag\s+también\s+es\s+AND -> 0 resultados
```

Comprobado además con `grep -E` multilínea sobre los cuatro archivos: sin resultados. El texto obsoleto retirado estaba en `docs/INTERFACES.md:2539` y `skills/mailquery/SKILL.md:102–103` del commit base (los números del brief, 2447–2453 y 89–109, se habían desplazado).

## Paridad de los README

`doc_02` verde: mismos flags, mismas rutas y mismos códigos de salida en `README.md` y `README.es.md`; el párrafo de exclusiones se añadió con el mismo contenido en ambos.

## Espacios y resumen del diff

```text
$ git diff --check c4e8ff9
(sin salida, exit 0)

$ git diff --stat c4e8ff9
 README.es.md                                       | 27 ++++++--
 README.md                                          | 27 ++++++--
 docs/INTERFACES.md                                 | 11 ++-
 .../plan/filtros-de-exclusion/M04-documentacion.md | 14 ++--
 skills/mailquery/SKILL.md                          | 16 +++--
 tests/test_integration.py                          | 78 ++++++++++++++++++++++
 6 files changed, 150 insertions(+), 23 deletions(-)
```

## Cobertura

No aplica: M04 no toca `src/`.

## Riesgos, deuda aceptada y pendientes

- **Carrera del entorno en la suite.** `tests/test_smoke.py` compara instantáneas del `~/.mailquery` real; cualquier otro proceso del lote que lo toque durante la clase hace fallar dos casos. Deuda ajena a M04, ya visible en M01/M02 (el conteo de skips también oscila entre 8 y 9 por el mismo tipo de condición externa). Para el gate conviene ejecutar la suite con los otros worktrees inactivos.
- **CL-05 y CL-06 de la unidad.** Siguen abiertos: los `docs/tests/` restantes y la conciliación del PRD (§12.2) no son de M04. Propuestas en `M04-propuestas.md`.
- **Orden de aplicación de las exclusiones.** La documentación nueva repite lo que ya fija la unidad: se aplican antes de `--limit`, `--group-by`, `--count` y `--max-bytes`; la salida no dice cuántos mensajes se excluyeron.