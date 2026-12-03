# Evidencia M03-fix — avisos de cuerpo del escaneo solo de filas entregadas

- **Commit base:** `95af084`.
- **Rama:** `feature/warnings-costly-scan-grouping-fix`.
- **Commits de implementación:** el commit que añade código, tests y estos artefactos.

## Problema corregido

`_scan_bodies` acumulaba los avisos de cuerpo de **todas** las filas candidatas antes
de comprobar `--text`/`--text-any`, y `run_search` los reenviaba completos a
`assemble_search_warnings`. Con `--limit`/`--max-bytes`, las filas omitidas y las no
coincidentes aportaban ítems a `warnings[]`, violando RF-100 y AC-142/AC-144.

## Cambio

- `src/mailquery/search.py`: `_scan_bodies` ya no devuelve una lista global de avisos.
  Guarda los avisos de cada fila en la fila coincidente (`_scan_body_warnings`) y
  devuelve `(matched, messages_read)`.
- `_build_messages` antepone esos avisos, por fila, al grupo de avisos de esa fila
  solo cuando `loads_body` o `include_matches`. Como el corte de `--limit`/`--max-bytes`
  ya selecciona `row_warnings[:length]` (plano) y `group_warnings[:count]`
  (`--group-by`), las filas omitidas dejan de aportar ítems.
- Se elimina el parámetro `scan_body_warnings` de `_grouped_search` y la variable
  global de `run_search`.
- `src/mailquery/search.py`: 3.391 → 3.386 líneas totales (tope 3.392).

## Suite completa

Comando (venv del repositorio, log fuera del checkout):

```
python3 scripts/run-test.py cov /tmp/mq-plan-logs/warnings-costly-scan-grouping/m03-fix-cov.log --include="src/mailquery/search.py"
```

- `exit=1`; `Ran 2154 tests in 161.240s`; `FAILED (failures=19, errors=2, skipped=11)`.
- Línea base informada: `Ran 2148 tests`, `FAILED (failures=14, errors=2, skipped=11)`.
- Fallos/errores nuevos fuera de `tests/test_smoke.py` (5), todos por expectativas de
  tests que fijaban el comportamiento anterior o un tamaño serializado que ahora cambia:
  - `tests.test_fields.DeliveredWarningsTests.test_ut_fld_05_04_body_status_warnings_need_a_delivered_body`
  - `tests.test_outlook.OutlookContentScanTests.test_ol_24_06_bounded_text_matches_bodies`
  - `tests.test_search.MessageWarningUidTest.test_ut_sr_18_10_a_text_scan_warning_names_the_uid_of_its_row`
  - `tests.test_search.SearchTextTest.test_text_narrowed_by_since`
  - `tests.test_search_text_any.TextAnyInteractionTest.test_ut_sr_25_07_text_any_precedes_limit_and_max_bytes`
- Los 14 fallos y 2 errores restantes son los conocidos de `tests/test_smoke.py`
  (macOS sin Full Disk Access), idénticos a la línea base.
- Estos 5 tests están fuera del ámbito de escritura de la corrección; se detallan en
  `work/M03-fix-handoff.md`.

## Grupos ejecutados solos

**Tabla: Puertas de grupo**

| Comando | Resultado |
|---|---|
| `python3 scripts/run-test.py one discover -s tests -t . -k ut_sr_30` | `exit=0`, `Ran 13 tests`, `OK` |
| `python3 scripts/run-test.py one discover -s tests -t . -k ut_out_06` | `exit=0`, `Ran 10 tests`, `OK` |
| `python3 scripts/run-test.py one tests.test_search tests.test_group_count` | `exit=1`, `Ran 241 tests`, 2 fallos (los dos de `test_search` listados arriba) |

## Cobertura

`src/mailquery/search.py`: **94.2 %** (1.297 sentencias, 60 sin cubrir, 456 ramas,
23 ramas parciales). Umbral 85 %.

## Goldens

Ninguno.

## Tests nuevos y criterios

**Tabla: Cobertura de las regresiones**

| Test | AC | Qué fija |
|---|---|---|
| `UT-SR-30.11` | AC-142 | `--text --fields body --limit 1` y `--limit 2`: solo los avisos de cuerpo de las filas entregadas; `(N)` cuenta solo entregadas; `--group-by from --limit 1` hace lo mismo. |
| `UT-SR-30.12` | AC-144 | `--max-bytes 4096` con 20 candidatos: los avisos y `(N)` cuentan solo las filas del payload recortado. |
| `UT-SR-30.13` | AC-142 | Página completa `--fields body`: los avisos de todas las filas entregadas siguen presentes (`(4)`). |

`UT-SR-30.04` se ajusta para fijar el caso corregido: con `--limit 1` y con
`--max-bytes` solo quedan `W_STORE_EXCLUDED`, `W_RESULTS_TRUNCATED` y
`W_COSTLY_SCAN`; las filas omitidas no aportan avisos.

## Diff y líneas

- `git diff --check 95af084...HEAD`: sin salida (`exit=0`).
- `git diff --stat 95af084...HEAD`: ver la sección de diff del commit final.
- Conteo exacto (incluye líneas en blanco): `src/mailquery/search.py` 3.386;
  `tests/test_warnings_search.py` 530 (tope 1.050).

## Riesgos y pendientes

- Pendiente fuera de ámbito: actualizar las 5 expectativas de tests listadas para que
  reflejen RF-100/AC-142/AC-144 (y el nuevo tamaño serializado en `--max-bytes`).
- Deuda aceptada: ninguna en `warnings.py` ni `output.py`; no se tocaron.
- Decisiones aplicadas: D-03 (tope de líneas de `search.py`), D-06 (orden de avisos).