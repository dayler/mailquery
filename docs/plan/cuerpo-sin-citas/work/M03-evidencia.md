# Evidencia cruda — M03

- **Rama:** `feature/cuerpo-sin-citas-m03`, desde `feature/cuerpo-sin-citas-lote-1` en `696f1d8`.
- **Línea base de la suite:** 1849 tests en `develop` `c96132a`, `OK (skipped=8)`.
- **Logs:** `/tmp/mailquery-logs/cuerpo-sin-citas/M03/`.

## Grupos del milestone solos

```
$ python -B -m unittest -k ut_bod_06 tests.test_body_sources
Ran 3 tests ... OK
$ python -B -m unittest -k ol_41 tests.test_outlook
Ran 3 tests in 0.034s
OK
$ python -B -m unittest -k ut_bod -k ol_ tests.test_body_sources tests.test_outlook tests.test_emlx
```

## Tests nuevos

- `UT-BOD-06.01` … `.03` en `tests/test_body_sources.py` (clase `AppleMailQuoteSegmentTests`): AC-97, AC-100.
- `OL-41.01` … `.03` en `tests/test_outlook.py` (clase `OutlookQuoteSegmentTests`): AC-97, AC-100. El grupo se llamaba `OL-40` en el brief; `show-varios-uid` ya había tomado ese número (fase 0, D-01).

## Cambios de código

- `src/mailquery/backends/base.py`: `BodyRow` gana `quote_segments` y `reply_evidence` como `NotRequired`.
- `src/mailquery/emlx.py`: `EmlxMessage` gana los dos campos; `_extract_body_text` devuelve los segmentos (HTML por parte, con `QuoteSegment("\n", "own")` entre partes; texto plano con `plain_text_quotes`); `_reply_evidence` lee `In-Reply-To` y `References`.
- `src/mailquery/backends/apple_mail.py`: `load_body` propaga los dos campos.
- `src/mailquery/backends/outlook.py`: constantes `PR_IN_REPLY_TO_ID`, `PR_INTERNET_REFERENCES` y `PR_CONVERSATION_INDEX`; `_item_text` devuelve los segmentos; `_reply_evidence` lee las tres propiedades con `PropertyAccessor.GetProperty` en el mismo ítem y cuenta el índice de conversación como respuesta solo con más de 22 bytes; `_body` propaga los dos campos.
- `tests/fakes/outlook.py`: tres propiedades nuevas en el doble (`in_reply_to`, `internet_references`, `conversation_index`).

## Goldens

Ninguno.

## Decisiones aplicadas

- D-06: las tres propiedades MAPI se leen por `PropertyAccessor.GetProperty` dentro de `_load_body`, sin ampliar la lista blanca COM ni abrir el ítem dos veces.

## Suite del gate

```
$ python -B -m unittest discover -s tests -t .
Ran 1872 tests in 152.378s
OK (skipped=9)
```

1849 de línea base + 10 de M01 + 7 de M02 + 3 de `UT-BOD-06` + 3 de `OL-41`; sin fallos.
