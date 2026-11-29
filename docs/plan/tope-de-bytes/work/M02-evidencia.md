# M02 — Evidencia

## Resultado

- **Estado propuesto:** parcial. Los seis casos de `UT-SR-22` están escritos y verificados contra una implementación del corte, pero **el corte no está implementado en el árbol**: pertenece a `src/mailquery/cli.py`, función `_show_call`, y ese archivo no está en el alcance de escritura del brief. La propuesta exacta, ya validada en memoria contra los tests, está en `work/M02-propuestas.md` §1.
- **Commits:** `9ecacc4` (brief: base y línea base), `2c6de0b` (tests `UT-SR-22`) y el commit de este archivo y de las propuestas.
- **Sin cambios en `src/`:** `run_show` sigue como quedó en M01.

## Gates

**Tabla: Gates ejecutados en M02**

| Gate | Comando | Exit | Resumen |
|---|---|---|---|
| Suite completa (árbol actual, corte pendiente) | `python -B -m unittest discover -s tests -t .` | 1 | `Ran 1949 tests in 162.784s` — `FAILED (failures=6, skipped=9)`. Los 6 fallos son `UT-SR-22.01`–`.06`, rojos porque el corte no existe todavía. `skipped=9` frente a 8 de la línea base: el delta es un salto dinámico de `tests/test_smoke.py` (lee el correo real y en esta sesión corren suites de otros agentes en paralelo); ningún caso de `UT-SR-22` se salta. Log `~/mailquery-logs/tope-de-bytes/M02/suite.log`. |
| `UT-SR-22` aislado (árbol actual) | `python -B -m unittest discover -s tests -t . -k ut_sr_22` | 1 | `Ran 6 tests` — `FAILED (failures=6)`, esperado hasta aplicar la propuesta. Log `~/mailquery-logs/tope-de-bytes/M02/ut_sr_22_unpatched.log`. |
| `UT-SR-22` con la propuesta aplicada en memoria (monkeypatch, sin escribir el repo) | `PYTHONPATH=... python -B .../run_with_proposal.py` | 0 | `Ran 6 tests` — `OK`. Prueba que los literales esperados y la especificación son consistentes con la propuesta. Log `~/mailquery-logs/tope-de-bytes/M02/ut_sr_22_with_proposal.log`. |
| `UT-SR-21` (regresión de la suite tocada) | `python -B -m unittest discover -s tests -t . -k ut_sr_21` | 0 | `Ran 12 tests` — `OK`. Log `~/mailquery-logs/tope-de-bytes/M02/ut_sr_21.log`. |
| `-k test_tc_03` | `python -B -m unittest discover -s tests -t . -k test_tc_03` | 0 | `Ran 2 tests` — `OK`. Log `~/mailquery-logs/tope-de-bytes/M02/test_tc_03.log`. |
| Cobertura de `src/mailquery/search.py` | — | — | **No ejecutada**: el árbol no toca `src/`; la cobertura de `search.py` y `cli.py` debe medirse después de aplicar la propuesta. |
| `git diff --check 8ecc68b` | `git diff --check 8ecc68b` | 0 | Sin avisos. |
| `git diff --stat 8ecc68b` | `git diff --stat 8ecc68b` | — | Antes de este archivo: `2 files changed, 282 insertions(+), 1 deletion(-)` (brief y `tests/test_search.py`). |

## Tests

**Tabla: Casos nuevos de UT-SR-22**

| ID | Método en `tests/test_search.py` | Requisitos / AC | Estado |
|---|---|---|---|
| `UT-SR-22.01` | `test_ut_sr_22_01_show_cuts_by_bytes_without_cut_warnings` | RF-94, AC-114 | Escrito; rojo hasta implementar; verde con la propuesta |
| `UT-SR-22.02` | `test_ut_sr_22_02_uids_past_the_overflow_are_not_read` | RF-94, AC-114 | Escrito; rojo hasta implementar; verde con la propuesta |
| `UT-SR-22.03` | `test_ut_sr_22_03_body_cap_and_byte_cap_cut_whichever_comes_first` | RF-94, AC-114 | Escrito; rojo hasta implementar; verde con la propuesta |
| `UT-SR-22.04` | `test_ut_sr_22_04_headers_without_body_cut_by_max_bytes` | RF-94, AC-114 | Escrito; rojo hasta implementar; verde con la propuesta |
| `UT-SR-22.05` | `test_ut_sr_22_05_failed_uid_over_the_cap_is_not_delivered` | RF-94, AC-114 | Escrito; rojo hasta implementar; verde con la propuesta |
| `UT-SR-22.06` | `test_ut_sr_22_06_first_readable_message_over_the_cap_is_delivered_whole` | RF-94, AC-115 | Escrito; rojo hasta implementar; verde con la propuesta |

Los valores esperados son literales (tamaños 4096, 20000 y 10000000, uids `graph:m0`…, warnings `KEPT-MARKER in graph:m0`, cuerpo `"z" * 5000`); no se importa ninguna constante del módulo bajo prueba. `UT-SR-22.06` comprueba el contenido entregado completo (`body_text`, `subject`, `body_truncated`) y que la respuesta supera `N`.

**Tabla: Otros datos de tests**

| Dato | Valor |
|---|---|
| Goldens creados o cambiados | Ninguno |
| Tests existentes cambiados | Ninguno |
| Suite de referencia (línea base del lote) | 1943 tests, `OK (skipped=8)` en `8ecc68b` (1922/`OK (skipped=8)` en `develop` `e2b87e5`) |

## Decisiones y riesgos

**Tabla: Decisiones aplicadas y pendientes de M02**

| Tipo | Detalle |
|---|---|
| Decisión aplicada | D-04: la medición se hace sobre la envoltura serializada definitiva (`build_success_envelope` + `json_utf8_size`), con `generated_at` fijado una vez en `cli.py` y el modo indentado o `--compact`; incluye `failed[]` y los uids que quedarían en `not_delivered[]`. |
| Bloqueante | El alcance de escritura del brief no incluye `src/mailquery/cli.py`, donde vive `_show_call` (bucle de uids, tope de 60.000 caracteres y `not_delivered[]`). `run_show` es por uid y no puede aplicar el corte. Propuesta completa en `work/M02-propuestas.md` §1. |
| Defecto preexistente | `_SHOW_VALUE_OPTIONS` no incluye `--max-bytes`, así que `show --max-bytes N --fields headers UID` falla con `argument --max-bytes: expected one argument`. Corrección propuesta en `work/M02-propuestas.md` §1.3; los tests usan `--fields` antes de `--max-bytes`, que funciona con o sin la corrección. |
| Ruido de entorno | `skipped=9` frente a 8 de la línea base: salto dinámico de `tests/test_smoke.py` sobre el correo real, con las suites de otros agentes de la oleada corriendo en paralelo. No hay saltos nuevos en `tests/test_search.py`. |
| Pendiente al cerrar | Aplicar la propuesta (decisión de alcance del orquestador), repetir `-k ut_sr_22`, `-k test_tc_03`, la suite completa y la cobertura de `src/mailquery/search.py`/`src/mailquery/cli.py`, y actualizar esta evidencia. |