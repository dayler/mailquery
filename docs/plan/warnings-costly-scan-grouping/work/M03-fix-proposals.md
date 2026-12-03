# Propuestas M03-fix

## `docs/tests/search.md` — filas de `UT-SR-30` (extensión)

Añadir al grupo `UT-SR-30` (tras `UT-SR-30.10`):

**Tabla: Filas propuestas para UT-SR-30.11 a UT-SR-30.13**

| ID | Caso | Requisito | Esperado |
|---|---|---|---|
| `UT-SR-30.11` | `search --text ... --fields body --limit 1` y `--limit 2`, más `--group-by from --limit 1` | AC-142 | Solo las filas entregadas aportan avisos de cuerpo; con dos entregadas el aviso agrupado es `(2)` y no nombra las omitidas. |
| `UT-SR-30.12` | `search --text ... --fields body --limit 20 --max-bytes 4096` con 20 candidatos | AC-144 | El payload recortado aporta solo sus filas; `(N)` coincide con el número de mensajes entregados y no aparecen uids omitidos. |
| `UT-SR-30.13` | `search --text ... --fields body --limit 10` (página completa, 4 filas) | AC-142 | Los avisos de cuerpo de las 4 filas entregadas se agrupan como `(4)`. |

Actualizar además la fila de `UT-SR-30.04` para describir el comportamiento corregido:
con `--limit 1` y con `--max-bytes`, los avisos son
`W_STORE_EXCLUDED`, `W_RESULTS_TRUNCATED`, `W_COSTLY_SCAN`; las filas omitidas no
aportan avisos.

## `docs/tests/acceptance-matrix.md`

- `AC-142`: añadir evidencia de `UT-SR-30.11`, `UT-SR-30.13` y del ajuste de
  `UT-SR-30.04` (los elementos omitidos por `--limit` no suman a `(N)` ni aparecen
  como ítems, también al escanear cuerpos con `--text`).
- `AC-144`: añadir evidencia de `UT-SR-30.12` (el recorte de `--max-bytes` mide y
  agrupa solo lo entregado, incluidos los avisos de cuerpo del escaneo).

## Tests fuera de ámbito que deben actualizarse

La corrección invalida cinco expectativas que fijaban el comportamiento anterior.
El detalle está en `work/M03-fix-handoff.md`; resumen:

- `tests.test_fields.DeliveredWarningsTests.test_ut_fld_05_04_body_status_warnings_need_a_delivered_body`
  (última aserción: el mensaje S/MIME no es entregado por `--text`, luego no emite aviso).
- `tests.test_outlook.OutlookContentScanTests.test_ol_24_06_bounded_text_matches_bodies`
  (los avisos esperados procedían de candidatos no entregados).
- `tests.test_search.MessageWarningUidTest.test_ut_sr_18_10_a_text_scan_warning_names_the_uid_of_its_row`
  (una búsqueda sin coincidencias ya no emite avisos de las filas leídas).
- `tests.test_search.SearchTextTest.test_text_narrowed_by_since`
  (los avisos de `.emlx` ausente/corrupto de candidatos no entregados ya no aparecen).
- `tests.test_search_text_any.TextAnyInteractionTest.test_ut_sr_25_07_text_any_precedes_limit_and_max_bytes`
  (al encoger `warnings[]`, `--max-bytes 2500` entrega 2 mensajes, no 1; hay que
  recalcular el corte y los uids esperados).

## `MASTER-PLAN.md` / `LOG.md`

Anotar M03-fix como corrección de revisión sobre la rama
`feature/warnings-costly-scan-grouping-fix`, base `95af084`, con esta evidencia y el
handoff de los cinco tests fuera de ámbito.