# Evidencia cruda — M02

- **Rama:** `feature/cuerpo-sin-citas-m02`, desde `feature/cuerpo-sin-citas-lote-1` en `698424d`.
- **Línea base de la suite:** `develop` en `c96132a`, 1849 tests, `OK (skipped=8)`.
- **Logs:** `/tmp/mailquery-logs/cuerpo-sin-citas/M02/`.

## Grupos del milestone solos

```
$ python -B -m unittest -k ut_cnt_12 tests.test_content
Ran 7 tests ... OK
$ python -B -m unittest -k ut_cnt tests.test_content
Ran 91 tests in 1.051s
OK
```

## Tests nuevos

`UT-CNT-12.01` … `.07` en `tests/test_content.py` (clase `QuoteCutTests`): AC-93, AC-94,
AC-96, AC-97, AC-98, AC-99, AC-100 y AC-102. Los esperados son literales
(`"[quoted text omitted: 30 chars]"`, `"a b"`, `"Gracias.\n\n[quoted text omitted: 49 chars]\n\nUn saludo."`)
y ninguno se importa del módulo probado; el recuento se comprueba además contra el
número que declara el propio marcador.

## API añadida en `output.py`

- `StrippedBody(text, quoted_chars)`.
- `strip_quoted_text(segments, *, reply_evidence, subject, keep_quoted=False)`.
- `truncate_body(text, max_chars) -> (text, cut)` y `quoted_marker(chars)`.
- `make_snippet` deja de partir un marcador.

## Goldens

Ninguno (los goldens de `show`/`search` cambian con M04).

## Decisiones aplicadas

- D-05: el motor de corte y el truncado seguro viven en `output.py`.

## Cambios de comportamiento del extractor

- Un `wrap` dentro de un tramo `cut` produce su propio segmento: sin prueba de
  respuesta el separador se conserva como texto y la envolvente se quita (AC-96), y
  con prueba el núcleo quita desde el primer `cut` hasta el final, con lo que el
  marcador es único (AC-98).

## Suite del gate

```
$ python -B -m unittest discover -s tests -t .
Ran 1866 tests in 162.347s
OK (skipped=9)
```

1849 de línea base + 10 de M01 + 7 de M02; sin fallos. Los saltos son los ocho de la
infraestructura más `PKG-01.02`, que se salta cuando la distribución instalada no expone el
grupo de entry points (`src/mailquery.egg-info` ausente o desactualizado al arrancar); no es
un test nuevo ni un debilitamiento. Las SMOKE sobre el buzón real se ejecutaron en local y
pasaron; CI salta las suyas.
