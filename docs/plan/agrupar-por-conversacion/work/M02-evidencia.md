# Evidencia cruda — M02 (backend Outlook clásico, `PR_CONVERSATION_ID`)

- **Commit base:** `7270890` (tip de `feature/agrupar-por-conversacion-lote-1`).
- **Línea base de la suite:** `develop` en `e549de4`, 1717 tests, OK (skipped=8), sin fallos conocidos.
- **Intérprete:** `/Users/dayler/dev/github/mailquery/.venv/bin/python` (desviación de entorno, ver `REGISTRO.md`).
- **Logs:** `/tmp/mailquery-logs/agrupar-por-conversacion/M02/`.

## Suite completa

```
/Users/dayler/dev/github/mailquery/.venv/bin/python -B -m unittest discover -s tests -t .
Ran 1721 tests in 163s
OK (skipped=8)
```
Commit del árbol medido: el de la rama `feature/agrupar-por-conversacion-m02` con la implementación y los tests de OL-37.

## Grupos solos

- `-k test_ol_37`: `Ran 4 tests ... OK` (`M02/ol37.log`).
- `-k test_outlook`: `Ran 278 tests ... OK (skipped=1)` (`M02/outlook.log`); el salto es OL-05.02, que exige un host Windows real (conocido).
- `-k test_tc_03`: `Ran 2 tests ... OK` (`M02/tc03.log`).

## Goldens

Ninguno.

## Tests nuevos y cambiados

- Nuevos `OL-37.01` a `OL-37.04` en `tests/test_outlook.py` (AC-82, AC-84): `GetTable` en hex mayúsculas sin abrir ítems, `PropertyAccessor.GetProperty` en `find_message`, `null` para propiedad ausente o binario vacío, y lista blanca COM intacta.
- Tests existentes cambiados: ninguno.

## Diff contra la base del lote

```
git diff --check 7270890   -> sin salida (exit 0)
git diff --stat 7270890
 src/mailquery/backends/outlook.py |  3 +++
 tests/fakes/outlook.py            |  4 ++++
 tests/test_outlook.py             | 59 ++++++++++++++++++++++++++++++++++
```

`src/mailquery/backends/outlook_com.py` no cambia. `src/mailquery/backends/base.py` y `src/mailquery/search.py` no cambian.

## Cobertura

`coverage report --include=src/mailquery/backends/outlook.py` tras `coverage run -m unittest discover`:

```
src/mailquery/backends/outlook.py   1102   84   368   45   90.1%
```

## Riesgos y notas

- El valor se lee con los miembros COM ya admitidos (`Columns.Add`, `Table.GetArray`, `PropertyAccessor.GetProperty`); no se añade ningún miembro a la lista blanca.
- Sin respaldo a `PR_CONVERSATION_INDEX`, como fija la unidad.
- La primera corrida de la suite se hizo en paralelo con la de M01 y las pruebas SMOKE compartieron `~/.mailquery`, lo que produjo un salto adicional transitorio; la corrida en serie da `OK (skipped=8)`.
