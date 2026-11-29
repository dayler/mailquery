# Evidencia cruda — M04

- **Rama:** `feature/cuerpo-sin-citas-m04`, desde `feature/cuerpo-sin-citas-lote-2` en `1d2fd39`.
- **Línea base:** 1849 tests en `develop` `c96132a`, `OK (skipped=8)`.
- **Logs:** `/tmp/mailquery-logs/cuerpo-sin-citas/M04/`.

## Grupos del milestone solos

```
$ python -B -m unittest -k ut_sr_20 tests.test_search          # 6 tests, OK
$ python -B -m unittest -k ut_fld_10 tests.test_fields         # 3 tests, OK
$ python -B -m unittest -k ut_cw_15 tests.test_content_wiring  # 3 tests, OK
$ python -B -m unittest -k ut_cli_18 tests.test_cli            # 2 tests, OK
```

## Suite completa del gate

`suite2.log`: `Ran 1886 tests`, `FAILED (failures=4, skipped=8)`. Los cuatro fallos son
`test_doc_10_06_...` y `test_doc_10_08_...` (dos variantes de README), que D-08 admite como
fallos temporales esperados hasta M06.

## Tests nuevos

- `UT-SR-20.01`…`.06` (clase `QuotedBodyTests`, `tests/test_search.py`): AC-97, AC-100,
  AC-101, AC-103, AC-105, AC-106.
- `UT-FLD-10.01`…`.03` (clase `QuotedCharsFieldTests`, `tests/test_fields.py`): AC-107, AC-89.
- `UT-CW-15.01`…`.03` (clase `QuotedBodySignalTests`, `tests/test_content_wiring.py`): AC-105, AC-106.
- `UT-CLI-18.01`…`.02` (clase `KeepQuotedOptionTests`, `tests/test_cli.py`): AC-108, AC-92.

## Tests existentes cambiados

- `UT-FLD-09.01`, `.02`, `.05`, `UT-FLD-04.02`: la fila mínima de `show` y `--fields body_text`
  incluyen `quoted_chars`.
- `UT-CLI-16.20`: el texto de `--fields` de `show` es el de la unidad.
- `UT-SR-11.01`: `SHOW_KEYS` incluye `quoted_chars` después de `body_truncated`.
- `UT-CW-06.01`: `SHOW_MESSAGE_FIELDS` incluye `quoted_chars`.
- `OL-20.01`…`.07` y `UT-SR-05.01`…`.08`: el objeto `body` incluye `quoted_chars: 0`.
- `test_new_dispatch_peek_and_limit`: el despacho pasa `keep_quoted=False`.
- `TC-01.03`: el `body` del golden incluye `quoted_chars`.
- Los `test_ut_cw_15_*` y `test_ut_sr_20_*` usan `In-Reply-To` en el `.emlx` como prueba de respuesta.

## Goldens regenerados

`tests/fixtures/expected/show_2714.json`, `show_2714_with_cache.json`, `show_83170.json`,
`show_83180.json`, `show_smime_encrypted.json`, `outlook/show.json`,
`outlook/show_header_only.json`, `outlook/show_smime.json`: una línea nueva
`"quoted_chars": 0` después de `body_truncated` y ningún otro cambio.

## Código

- `src/mailquery/search.py`: `quoted_chars` en `SHOW_FIELDS`, `SHOW_DEFAULT_FIELDS`,
  `_SHOW_BODY_READ_FIELDS` y en el acoplamiento de `body_text`; `keep_quoted` en
  `run_search`, `run_new`, `run_show` y `_grouped_search`; `_stripped_body` aplica el
  corte (segmentos del driver nativo o `plain_text_quotes` del cuerpo del plugin, con
  `reply_evidence=False`); `_body_payload` y el mensaje de `show` llevan `quoted_chars`;
  el cuerpo de `show` se trunca con `output.truncate_body`.
- `src/mailquery/cli.py`: `--keep-quoted` en `search`, `new` y `show` con el texto de la
  unidad; el texto de `--fields` de `show` es el de la unidad; el epílogo de `show`
  nombra `quoted_chars`.

## Cobertura

```
src/mailquery/search.py   1266 stmts   94.6%
src/mailquery/cli.py      1251 stmts   93.2%
src/mailquery/output.py   1198 stmts   86.9%
```

(`cov-report.log`.) La corrida de cobertura terminó con los tres fallos de documentación
que admite D-08 y ningún otro.
