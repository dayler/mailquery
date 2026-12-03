# Handoff M03-fix

## Hecho

- Corrección aplicada en `src/mailquery/search.py`: `_scan_bodies` adjunta sus avisos
  solo a la fila coincidente (`_scan_body_warnings`) y `_build_messages` los incorpora
  por fila entregada; `run_search` y `_grouped_search` ya no reciben una lista global.
  Los recortes de `--limit`, `--group-by` y `--max-bytes` dejan fuera los avisos de
  filas omitidas.
- Regresiones `UT-SR-30.11`–`UT-SR-30.13` añadidas en `tests/test_warnings_search.py`;
  `UT-SR-30.04` ajustado al caso corregido.
- Evidencia en `evidence/M03-fix.md`; propuestas en `work/M03-fix-proposals.md`.

## Pendiente (fuera del ámbito de escritura)

Actualizar cinco expectativas que fijaban el comportamiento anterior o el tamaño
serializado previo. Ninguna es un fallo del código corregido:

1. `tests/test_fields.py:871-876`
   `DeliveredWarningsTests.test_ut_fld_05_04_body_status_warnings_need_a_delivered_body`:
   la última aserción espera `W_BODY_UNREADABLE` en un `search --text Signed --since 1d
   --fields snippet`. El mensaje S/MIME no coincide con `--text` (cuerpo no legible),
   así que no se entrega y no debe emitir aviso. Cambiar a `assertNotIn` (o mover la
   cobertura a una fila entregada que sí emita el aviso).

2. `tests/test_outlook.py:4926-4946`
   `OutlookContentScanTests.test_ol_24_06_bounded_text_matches_bodies`:
   espera `["W_BODY_UNREADABLE (2)", "W_BODY_NOT_LOCAL"]`, avisos de candidatos no
   entregados. Con la corrección `warnings` queda `[]`; actualizar docstring y
   expectativa, y conservar las aserciones de apertura y `messages_read`.

3. `tests/test_search.py:2433-2452`
   `MessageWarningUidTest.test_ut_sr_18_10_a_text_scan_warning_names_the_uid_of_its_row`:
   busca `--text no-such-term` (cero coincidencias) y espera `W_EMLX_CORRUPT`. Sin
   filas entregadas no hay avisos de cuerpo. Reescribir para fijar que las filas no
   coincidentes no aportan avisos, o eliminar el caso si su premisa ya no aplica.

4. `tests/test_search.py:906-919`
   `SearchTextTest.test_text_narrowed_by_since`: las aserciones de
   `W_EMLX_MISSING`/`W_EMLX_CORRUPT` (líneas 918-919) provienen de candidatos no
   entregados. Cambiarlas a `assertNotIn`; los conteos de `scan` no cambian.

5. `tests/test_search_text_any.py:306-328`
   `TextAnyInteractionTest.test_ut_sr_25_07_text_any_precedes_limit_and_max_bytes`:
   con `text_any=("invoice", "attached")` y `max_bytes=2500`, el resultado real es
   `count == 2`, `truncated is False`, uids `["apple_mail:83210", "apple_mail:2714"]`
   y `warnings == []`. Antes el payload se inflaba con avisos de candidatos omitidos.
   Actualizar esas expectativas o bajar `max_bytes` si se quiere seguir probando el
   recorte.

## Próximo comando

Tras aplicar los cinco ajustes:

```
python3 scripts/run-test.py one tests.test_search tests.test_group_count
python3 scripts/run-test.py suite /tmp/mq-plan-logs/warnings-costly-scan-grouping/m03-fix-suite.log
```

## Fallos abiertos

- `tests.test_search` (2) y el resto de la lista anterior: expectativas desfasadas,
  no defectos de producción.
- `tests/test_smoke.py`: 14 fallos y 2 errores ambientales conocidos (macOS sin Full
  Disk Access), idénticos a la línea base.