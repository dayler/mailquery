# Evidencia cruda — M01

- **Rama:** `feature/cuerpo-sin-citas-m01`, desde `feature/cuerpo-sin-citas-lote-1` en `d090751`.
- **Commit base de la suite:** `c96132a` en `develop`, 1849 tests, `OK (skipped=8)`.
- **Logs:** `/tmp/mailquery-logs/cuerpo-sin-citas/M01/`.

## Grupos del milestone solos

```
$ python -B -m unittest -k ut_cnt_10 -k ut_cnt_11 tests.test_content
Ran 10 tests ... OK
$ python -B -m unittest -k ut_cnt tests.test_content
Ran 84 tests in 1.043s
OK
```

## Suite completa

Ver `suite.log` de este directorio; línea de resumen en el commit del gate.

## Tests nuevos

- `UT-CNT-10.01` … `.06` en `tests/test_content.py` (clase `QuoteMarkHtmlTests`), AC-98, AC-99, AC-100, AC-101, AC-102.
- `UT-CNT-11.01` … `.04` en `tests/test_content.py` (clase `PlainQuoteMarkTests`), AC-100, AC-101, AC-102, AC-104.
- Esperados literales (`"own"`, `"wrap"`, `"cut"`, `"plain_wrap"`) y textos fijos; ningún esperado se importa del módulo probado.

## Fixtures anonimizados creados en `tests/fixtures/quotes/`

42 archivos: `apple_mail.html`, `thunderbird.html`, `roundcube.html`, `gmail.html`,
`gmail_prefixed.html`, `yahoo.html`, `protonmail.html`, `outlook_mobile.html`,
`outlook_new.html`, `outlook_web.html`, `outlook_desktop_es.html`,
`outlook_desktop_pt.html`, `outlook_desktop_no_headers.html`, `hr_headers.html`,
`hr_no_headers.html`, `hr_hidden.html`, `blockquote_bare.html`, `gmail_forward.html`,
`apple_forward.html`, `wrap_forward_behind_attribution.html`, `own_forward.html`,
`attribution_en.txt`, `attribution_es.txt`, `interleaved.txt`, `original_{en,es,fr,de,it,pt}.txt`,
`attribution_no_quote_{fr,de,it,pt}.txt`, `underscore_headers.txt`, `underscore_no_headers.txt`,
`forward_{en,fr,de,it,pt}.txt`, `forward_apple_es.txt`. Dominios `example.com`, nombres y
fechas inventados; ningún dato real.

## Goldens

Ninguno.

## Decisiones aplicadas

- D-05 (marcado en M01), D-07 (fixtures anonimizados).

## Deuda y riesgos

- El marcado no decide el corte: `wrap`, `plain_wrap` y `cut` quedan como marcas para M02.
- `HtmlText.segments` tiene valor por defecto `()`, así que las llamadas existentes que
  construyen `HtmlText(text, hidden_chars)` siguen funcionando.

## Suite del gate

```
$ python -B -m unittest discover -s tests -t .
Ran 1859 tests in 157.601s
OK (skipped=9)
```

- 1849 tests de la línea base + 10 nuevos; sin fallos.
- Una corrida paralela con `-v` (`suite-v.log`) marcó tres SMOKE sobre el buzón real
  (`test_smoke_install_04_real_mailquery_home_unchanged`,
  `test_smoke_new_07_within_p95_budget`, `test_smoke_new_10_doctor_failures`) por los
  presupuestos de tiempo y el estado vivo del store; la corrida sin `-v` del gate pasa.
