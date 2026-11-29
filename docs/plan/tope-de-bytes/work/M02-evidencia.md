# M02 — Evidencia

## Resultado

- **Estado propuesto:** completo. El corte por `--max-bytes` de `show` está implementado en `src/mailquery/cli.py`, función `_show_call`; `src/mailquery/search.py` no cambió (`run_show` sigue por uid, como quedó en M01).
- **Cambios aplicados** (plan aceptado en `work/M02-propuestas.md` §1, tras ampliar el alcance en `f8b6265`):
  1. `json_utf8_size` en el import de `mailquery.output` de `cli.py`.
  2. Cuerpo nuevo de `_show_call`: mide cada candidato con `build_success_envelope("show", ...)` + `json_utf8_size(..., compact=compact)` (D-04), con `generated_at` ya fijado y los uids restantes incluidos en `not_delivered[]`; corta por el primero de los dos topes (60.000 caracteres de cuerpo o bytes); el primer mensaje legible se entrega completo; un fallo posterior que ya no cabe pasa a `not_delivered[]` en lugar de `failed[]`; no añade warnings por el corte.
  3. `_SHOW_VALUE_OPTIONS = ("--fields", "--max-bytes")`, para que `--max-bytes` consuma su valor al reordenar los uids y el orden de las opciones deje de importar.
- **Commits sobre `8ecc68b`:** tres de la primera sesión, `f8b6265` del orquestador y los de implementación y cierre de este relanzamiento.

## Gates

**Tabla: Gates del relanzamiento 1**

| Gate | Comando | Exit | Resumen |
|---|---|---|---|
| `UT-SR-22` | `python -B -m unittest discover -s tests -t . -k ut_sr_22` | 0 | `Ran 6 tests in 0.362s` — `OK`. Log `~/mailquery-logs/tope-de-bytes/M02/ut_sr_22_final.log`. |
| `UT-SR-21` (regresión) | `python -B -m unittest discover -s tests -t . -k ut_sr_21` | 0 | `Ran 12 tests in 0.422s` — `OK`. Log `~/mailquery-logs/tope-de-bytes/M02/ut_sr_21_final.log`. |
| `test_tc_03` | `python -B -m unittest discover -s tests -t . -k test_tc_03` | 0 | `Ran 2 tests in 1.955s` — `OK`. Log `~/mailquery-logs/tope-de-bytes/M02/test_tc_03_final.log`. |
| Suite completa | `python -B -m unittest discover -s tests -t .` | 0 | `Ran 1949 tests in 186.919s` — `OK (skipped=8)`. Sin fallos y con los mismos 8 saltos de la línea base (1943 tests / `OK (skipped=8)`); los 6 tests nuevos no añaden saltos. Log `~/mailquery-logs/tope-de-bytes/M02/suite_final.log`. |
| Cobertura | `python -B -m coverage run -m unittest discover -s tests -t .` y `python -m coverage report --include=src/mailquery/search.py,src/mailquery/cli.py` | 0 | `Ran 1949 tests` — `OK (skipped=8)`; informe: `search.py` **95.0%**, `cli.py` **92.8%**, total 93.9%. Logs `~/mailquery-logs/tope-de-bytes/M02/coverage_run.log` y `~/mailquery-logs/tope-de-bytes/M02/coverage_report.log`. |
| Espacios | `git diff --check 8ecc68b` | 0 | Sin avisos. |
| Resumen del diff | `git diff --stat 8ecc68b` | — | Seis archivos: `src/mailquery/cli.py`, `tests/test_search.py`, el brief y los tres archivos de `work/`. La cifra exacta de líneas la da el comando; los commits de cierre de la evidencia añaden solo líneas de `work/`. |

## Tests

**Tabla: Casos de UT-SR-22**

| ID | Método en `tests/test_search.py` | Requisitos / AC | Estado |
|---|---|---|---|
| `UT-SR-22.01` | `test_ut_sr_22_01_show_cuts_by_bytes_without_cut_warnings` | RF-94, AC-114 | Verde |
| `UT-SR-22.02` | `test_ut_sr_22_02_uids_past_the_overflow_are_not_read` | RF-94, AC-114 | Verde |
| `UT-SR-22.03` | `test_ut_sr_22_03_body_cap_and_byte_cap_cut_whichever_comes_first` | RF-94, AC-114 | Verde |
| `UT-SR-22.04` | `test_ut_sr_22_04_headers_without_body_cut_by_max_bytes` | RF-94, AC-114 | Verde |
| `UT-SR-22.05` | `test_ut_sr_22_05_failed_uid_over_the_cap_is_not_delivered` | RF-94, AC-114 | Verde |
| `UT-SR-22.06` | `test_ut_sr_22_06_first_readable_message_over_the_cap_is_delivered_whole` | RF-94, AC-115 | Verde |

Los valores esperados son literales (tamaños 4096, 20000 y 10000000, uids `graph:m0`…, warnings `KEPT-MARKER in graph:m0`, cuerpo `"z" * 5000`); no se importa ninguna constante del módulo bajo prueba. `UT-SR-22.06` comprueba el contenido entregado completo (`body_text`, `subject`, `body_truncated`) y que la respuesta supera `N`.

**Tabla: Otros datos de tests**

| Dato | Valor |
|---|---|
| Goldens creados o cambiados | Ninguno |
| Tests existentes cambiados | Ninguno |
| Línea base del lote | 1943 tests, `OK (skipped=8)` en `8ecc68b` (1922 / `OK (skipped=8)` en `develop` `e2b87e5`) |
| Lectura contra la línea base | 1943 + 6 = 1949 tests; sin fallos; `skipped=8` igual que la línea base |

## Decisiones y riesgos

**Tabla: Decisiones aplicadas y pendientes de M02**

| Tipo | Detalle |
|---|---|
| Decisión aplicada | D-04: medición exacta sobre la envoltura serializada definitiva, con `generated_at` fijado una vez en `cli.py` y el modo indentado o `--compact`; incluye `failed[]` y los uids que quedarían en `not_delivered[]`. |
| Defecto corregido | `_SHOW_VALUE_OPTIONS` no incluía `--max-bytes`, así que `show --max-bytes N --fields headers UID` fallaba con `argument --max-bytes: expected one argument`; ahora el orden de las opciones no importa. |
| Sin cambios en `src/mailquery/search.py` | El corte se mide sobre la respuesta completa, que solo conoce `_show_call`; los parámetros `max_bytes`/`compact`/`generated_at` de M01 en `run_show` quedan como plumbing. |
| Ruido de entorno | Las corridas de `tests/test_smoke.py` dependen del correo real y de las suites de otros agentes en paralelo; en esta corrida el conteo de saltos coincidió con la línea base (8). Es un dato variable, no un fallo del milestone. |
| Contribución a la unidad | M02 contribuye a RC-11 (corte en `show` y convivencia con 60.000 caracteres y `failed[]`/`not_delivered[]`) y RC-16 (AC-114 y parte `show` de AC-115); ninguna fila se completa sola con este milestone. |