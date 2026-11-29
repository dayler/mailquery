# Evidencia cruda — M03 (núcleo, CLI, documentación y goldens)

- **Commit base:** `65d28ba` (tip de `feature/agrupar-por-conversacion-lote-1`, con M01 y M02 integrados).
- **Línea base de la suite:** `develop` en `e549de4`, 1717 tests, OK (skipped=8), sin fallos conocidos.
- **Intérprete:** `/Users/dayler/dev/github/mailquery/.venv/bin/python` (desviación de entorno, ver `REGISTRO.md`).
- **Logs:** `/tmp/mailquery-logs/agrupar-por-conversacion/M03/`.

## Suite completa

```
/Users/dayler/dev/github/mailquery/.venv/bin/python -B -m unittest discover -s tests -t .
Ran 1736 tests in 201.387s
OK (skipped=8)
```
Commit medido: `95e83ec` con la implementación, los tests y la documentación. Una corrida previa del mismo árbol dio `OK (skipped=9)` por una prueba SMOKE que depende del correo real del equipo; la corrida siguiente, sin otro proceso tocando `~/.mailquery`, dio los 8 saltos conocidos.

## Grupos solos

- `-k ut_fld_08`: 5 tests OK.
- `-k ut_grp_11`: 7 tests OK.
- `-k doc_10`: 8 tests OK; `-k doc_11`: 3 tests OK.
- `-k test_fields`: 41 OK; `-k test_group_count`: 57 OK; `-k test_search`: OK; `-k test_outlook`: 278 OK (skipped=1, salto conocido).
- `-k test_tc_01`: 11 OK; `-k test_tc_02`: 7 OK; `-k test_tc_03`: 2 OK.

## Goldens

Ocho goldens de `show` cambian, cada uno con una sola línea añadida (`"conversation_id": null,` justo después de `"message_id"`):

`tests/fixtures/expected/show_2714.json`, `show_2714_with_cache.json`, `show_83170.json`, `show_83180.json`, `show_smime_encrypted.json`, `outlook/show.json`, `outlook/show_header_only.json`, `outlook/show_smime.json`.

`show_not_in_scope_error.json` no cambia porque es un error sin objeto `message`. `show_2714_with_cache.json` no estaba en la lista del brief y también lleva el campo.

## Tests nuevos y cambiados

- Nuevos `UT-FLD-08.01` a `.05` (AC-82, núcleo/CLI) en `tests/test_fields.py`.
- Nuevos `UT-GRP-11.01` a `.07` (AC-83) en `tests/test_group_count.py`.
- Cambiados: `MESSAGE_KEYS` y `ShowTest.SHOW_KEYS` (`UT-SR-11.01`, `tests/test_search.py`), `_SHOW_FIELDS` (`OL-20.01`, `tests/test_outlook.py`), `_check_full_list_shape` (`tests/test_smoke.py`) y los ocho goldens de `show` (`TC-01`, `TC-02`). `UT-GRP-03.01` y `DOC-11.01` no necesitaron edición: derivan el `hint` y la lista de claves de `GROUP_KEYS`, que ya incluye `thread`.

## Diff contra la base del lote

```
git diff --check 65d28ba   -> sin salida (exit 0)
git diff --stat 65d28ba
 README.es.md                                       |  23 ++-
 README.md                                          |  19 +-
 skills/mailquery/SKILL.md                          |  28 ++-
 src/mailquery/cli.py                               |   6 +-
 src/mailquery/search.py                            |  28 ++-
 tests/fixtures/expected/outlook/show.json          |   1 +
 tests/fixtures/expected/outlook/show_header_only.json | 1 +
 tests/fixtures/expected/outlook/show_smime.json    |   1 +
 tests/fixtures/expected/show_2714.json             |   1 +
 tests/fixtures/expected/show_2714_with_cache.json  |   1 +
 tests/fixtures/expected/show_83170.json            |   1 +
 tests/fixtures/expected/show_83180.json            |   1 +
 tests/fixtures/expected/show_smime_encrypted.json  |   1 +
 tests/test_fields.py                               | 133 ++++++++++++++
 tests/test_group_count.py                          | 204 +++++++++++++++++++++
 tests/test_outlook.py                              |   3 +-
 tests/test_search.py                               |   2 +
 tests/test_smoke.py                                |   7 +-
```

## Cobertura

`coverage run -m unittest discover` y `coverage report --include=src/mailquery/search.py,src/mailquery/cli.py`:

```
src/mailquery/cli.py       1091   75  342  23  92.7%
src/mailquery/search.py    1223   55  450  26  94.4%
```

## Riesgos y notas

- `UT-GRP-11.07` usa la carpeta `Sent` insertada en el `Envelope Index` del fixture (el almacén sintético no trae una carpeta de enviados) y la incluye con `--include-mailbox`, que es el caso que fija el brief.
- `UT-GRP-11.06` inserta 51 mensajes sin `.emlx` en el `Envelope Index`; la agrupación solo lee metadatos.
- `_format_conversation_id` es la única puerta del campo: valida con `uid_module.is_valid_native_id` y devuelve `None` sin error ni warning.
