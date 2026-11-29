# Evidencia cruda — M01 (modelo interno y backend Apple Mail)

- **Commit base:** `7270890` (tip de `feature/agrupar-por-conversacion-lote-1`).
- **Línea base de la suite:** `develop` en `e549de4`, 1717 tests, OK (skipped=8), sin fallos conocidos.
- **Intérprete:** `/Users/dayler/dev/github/mailquery/.venv/bin/python` (desviación de entorno, ver `REGISTRO.md`).
- **Logs:** `/tmp/mailquery-logs/agrupar-por-conversacion/M01/`.

## Suite completa

```
/Users/dayler/dev/github/mailquery/.venv/bin/python -B -m unittest discover -s tests -t .
Ran 1720 tests in 174.343s
OK (skipped=8)
```
Commit medido: `f23bac1` con la implementación y los tests de `UT-BE-05`.

## Grupos solos

- `-k ut_be_05`: `Ran 3 tests ... OK` (`M01/ut_be_05.log`).
- `-k test_backends`: `Ran 39 tests ... OK` (`M01/backends.log`).
- `-k test_tc_03`: `Ran 2 tests ... OK` (`M01/tc03.log`).

## Goldens

Ninguno: `conversation_id` queda `None` por defecto en el fixture, así que ningún golden cambia.

## Tests nuevos y cambiados

- Nuevos `UT-BE-05.01` a `UT-BE-05.03` en `tests/test_backends.py` (AC-82, AC-84): decimal para positivos y negativos `< -1`, `NULL`/`0`/`-1` como `None`, y `Envelope Index` sin la columna que abre y emite `null`.
- Tests existentes cambiados: ninguno.

## Diff contra la base del lote

```
git diff --check 7270890   -> sin salida (exit 0)
git diff --stat 7270890
 src/mailquery/backends/apple_mail.py | 31 ++++++++++++++++++++++++++++---
 src/mailquery/backends/base.py       |  3 +++
 tests/fixtures/make_fixtures.py      | 11 ++++++++---
 tests/test_backends.py               | 89 +++++++++++++++++++++++++++++++++++++++++++++
```

`src/mailquery/store.py` no cambia; `REQUIRED_COLUMNS["messages"]` sigue sin `conversation_id`.

## Cobertura

`coverage run -m unittest discover` y `coverage report --include=src/mailquery/backends/base.py,src/mailquery/backends/apple_mail.py`:

```
src/mailquery/backends/apple_mail.py   421  41  126  17  88.7%
src/mailquery/backends/base.py         130   2    0   0  98.5%
TOTAL                                  551  43  126  17  90.5%
```

## Riesgos y notas

- La detección de columna se hace con `PRAGMA table_info("messages")` en cada consulta de metadatos; una tabla sin la columna proyecta `NULL` y no falla con `E_SCHEMA_UNSUPPORTED`.
- `_conversation_id` es defensivo: un valor no entero también da `None`.
- La primera corrida de la suite se hizo en paralelo con la de M02 y las pruebas SMOKE compartieron `~/.mailquery`, lo que produjo dos fallos de instantánea ajenos al cambio; la corrida en serie da `OK (skipped=8)`.
