# Evidencia cruda — M01 (CLI, medición UTF-8 y `--max-bytes` en `search` y `new`)

**Tabla: Datos de la ejecución de M01**

| Dato | Valor |
|---|---|
| Worktree | `/tmp/mailquery-wt/tope-de-bytes-m01` |
| Rama | `feature/tope-de-bytes-m01` |
| Commit base | `7cad7ed` (tip del lote al lanzar) |
| Línea base de la suite | 1922 tests, `OK (skipped=8)`, sin fallos, medida en `develop` `e2b87e5` |
| Intérprete | `/Users/dayler/dev/github/mailquery/.venv/bin/python` |
| Logs | `/tmp/mailquery-logs/tope-de-bytes/M01/` |

## Comandos y líneas de resumen

Comandos de `REGLAS.md`, ejecutados desde la raíz del worktree, sin `-v`.

**Tabla: Gates por grupo**

| Comando | Exit | Resumen |
|---|---|---|
| `python -B -m unittest discover -s tests -t . -k ut_sr_21` | 0 | `OK` |
| `python -B -m unittest discover -s tests -t . -k ut_grp_13` | 0 | `OK` |
| `python -B -m unittest discover -s tests -t . -k ut_grp_05_04` | 0 | `OK` |
| `python -B -m unittest discover -s tests -t . -k ut_cli_20` | 0 | `OK` |
| `python -B -m unittest discover -s tests -t . -k test_tc_03` | 0 | `OK` |

Grupos: `ut_sr_21` 12 casos, `ut_grp_13` 4 casos, `ut_cli_20` 5 métodos (casos .01–.04 más el de límites inclusivos), `ut_grp_05_04` 1 caso con 4 subcasos.

**Tabla: Suite completa y cobertura**

| Comando | Exit | Resumen |
|---|---|---|
| `python -B -m unittest discover -s tests -t .` | 0 | `Ran 1943 tests in 220.655s` — `OK (skipped=8)` |
| `python -B -m coverage run -m unittest discover -s tests -t .` | 0 | `Ran 1943 tests` — `OK (skipped=8)` |
| `python -m coverage report --include=...` | 0 | `cli.py 93.1%`, `output.py 96.0%`, `search.py 95.0%`; total 94.7% |

Lectura contra la línea base: 1922 + 21 tests nuevos = 1943; sin fallos y con `skipped=8`, igual que la línea base.

## Cobertura de los módulos tocados

**Tabla: Cobertura de `src/` tocados**

| Módulo | Cobertura |
|---|---|
| `src/mailquery/cli.py` | 93.1% |
| `src/mailquery/output.py` | 96.0% |
| `src/mailquery/search.py` | 95.0% |

## Goldens

Ninguno.

## Tests nuevos y modificados

**Tabla: Tests nuevos con su caso y su AC**

| Test | Archivo | AC |
|---|---|---|
| `UT-SR-21.01` … `.12` (12 casos) | `tests/test_search.py` | AC-110, AC-111, AC-113, AC-115 |
| `UT-GRP-13.01` … `.04` (4 casos) | `tests/test_group_count.py` | AC-112, AC-115 |
| `UT-CLI-20.01` … `.04` (4 casos, 5 métodos) | `tests/test_cli.py` | AC-116, AC-52 |

**Tabla: Tests existentes modificados**

| Test | Motivo |
|---|---|
| `UT-GRP-05.04` | Añade `("--max-bytes", "4096")` y el mensaje literal `--count cannot be combined with --fields, --group-by, --limit or --max-bytes` |
| `tests/test_cli.DispatchTests.test_new_dispatch_peek_and_limit` | La llamada a `run_new` recibe ahora `max_bytes`, `compact` y `generated_at`; se actualiza la expectativa de `kwargs` |

Ningún test nuevo usa constantes importadas del módulo bajo prueba como valor esperado: los textos, conteos y tamaños son literales del caso.

## Ayuda de `--max-bytes`

`search --help`, `new --help` y `show --help` contienen el texto de "Ayuda" de la unidad (partido por el formateador, sin cambios de palabras):

```text
--max-bytes N           maximum UTF-8 byte size of the JSON response (4096 to 10000000); cuts at a
                        complete item and indicates how to continue
```

`search --help` ya no contiene `it cannot be combined with --fields, --group-by or --limit`.

## Espacios y tamaño del cambio

- `git diff --check 7cad7ed` → exit 0, sin salida.
- `git diff --stat 7cad7ed` → 8 archivos, `1176 insertions(+), 113 deletions(-)`; incluye `docs/plan/tope-de-bytes/MASTER-PLAN.md` y el brief, tocados por el commit de lanzamiento `1fea436`, no por este milestone.

## Decisiones aplicadas

- **D-04.** La medición usa `output.build_success_envelope` + `output.serialize_json_line` (JSON indentado o `--compact`, con LF final) y `output.json_utf8_size`; `generated_at` se fija una sola vez en `_run_command` y se pasa hasta `run_search`, `run_new` y `run_show`, de modo que la cadena medida es la escrita en `stdout`. `scan` se calcula antes de medir.
- **D-05.** `_build_messages` devuelve los warnings de cada fila; las filas y los grupos omitidos no aportan warnings y `_notify_printed_messages` recibe solo lo entregado.
- **D-06.** `MAX_BYTES_MIN = 4096`, `MAX_BYTES_MAX = 10_000_000` y `_validate_max_bytes` con los mensajes literales; orden de validación previa en `_main`: `search` (fields → claves de group-by → exclusiones de `--count` → rango de `--limit` con group-by → rango de `--max-bytes`), `new` (fields → max-bytes), `show` (fields → max-bytes → número de uids → formato de uid).
- **D-07.** En `new` el `cursor.current` candidato se calcula con `state_store.record_new` en memoria antes de medir y `state_store.save` se llama una sola vez con el corte definitivo. `_notify_printed_messages` corre antes de guardar, de modo que un fallo del aviso no deja estado escrito.

## Riesgos y deuda aceptada

- En `new` de primera corrida, el cursor avanza solo con los mensajes entregados (el sufijo más reciente); los omitidos por `--max-bytes` quedan fuera del cursor, que es lo que pide el `hint` ("process the mail across several runs"). La unidad no fija otro comportamiento para ese caso.
- En `search --group-by` los grupos omitidos ya se construyen (cuerpos leídos) antes de elegir el corte: el corte no ahorra lecturas, solo responde con menos grupos. No afecta a `messages_read`, que cuenta las lecturas hechas y queda fijado antes de medir.
- El tamaño de la respuesta incluye `scan.duration_ms`, que varía entre ejecuciones; los tests eligen tamaños con margen suficiente para que el número de filas entregadas no dependa de ese dígito.
- Los tests de `UT-SR-21.05` localizan el corte con una búsqueda binaria sobre `--max-bytes` en lugar de un valor fijo, para no depender del tamaño exacto de la fila.
