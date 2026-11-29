# Evidencia cruda — M06

- **Rama:** `feature/cuerpo-sin-citas-m06`, desde `feature/cuerpo-sin-citas-lote-2` en `4b5c9c1`.
- **Línea base:** 1849 tests, `OK (skipped=8)`.
- **Logs:** `/tmp/mailquery-logs/cuerpo-sin-citas/M06/`.

## Grupos del milestone solos

```
$ python -B -m unittest -k doc_22 tests.test_integration
Ran 3 tests ... OK
```

## Suite del gate

```
$ python -B -m unittest discover -s tests -t .
Ran 1889 tests in 174.717s
OK (skipped=9)
```

Los grupos `doc_10_06` y `doc_10_08` que venían fallando desde M04 ya pasan: la skill y
los dos README llevan la lista de campos de `show` con `quoted_chars` y los textos de la
unidad.

## Documentos actualizados

- `README.md` y `README.es.md`: fila mínima con `quoted_chars`, `body.quoted_chars`, el
  marcador, una tabla de "Texto citado en el cuerpo entregado" y los tres casos de uso de
  `--keep-quoted`.
- `skills/mailquery/SKILL.md`: listas de campos con `quoted_chars`, la fila mínima y una
  sección "Quoted text" con el marcador, `quoted_chars`, `--keep-quoted`/`keep_quoted` y
  los tres casos de uso.
- `docs/INTERFACES.md`: `QuoteSegment`, `HtmlText.segments`, `plain_text_quotes`,
  `classify_subject_prefix`, `strip_quoted_text`, `truncate_body` y las claves
  `quote_segments` y `reply_evidence` de `BodyRow` (con la nota de que un plugin no las
  entrega y el núcleo las ignora).
- `docs/recipes/01-new-mail-digest.md` y `docs/recipes/02-search-invoices.md`: sección
  "Texto citado" con el marcador, `quoted_chars` y cuándo pasar `--keep-quoted`.
- `docs/security/threat-model.md`: sección 5.1, contenido oculto tras una marca de cita
  falsa y sus mitigaciones.

## Textos obsoletos buscados (CL-06)

`body_truncated always comes with body_text`, la fila mínima sin `quoted_chars`, el
`body` de `search` y `new` sin `quoted_chars` y `(--fields all gives the previous row)`:
ninguno queda en los documentos consumidores (`test_doc_22_03`).
