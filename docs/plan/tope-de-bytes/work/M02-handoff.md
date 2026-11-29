# M02 — Handoff

## Hecho

- Brief con el commit base `8ecc68b` y la línea base (1943 tests, `OK (skipped=8)`; 1922 en `develop`) en el primer commit.
- `UT-SR-22.01`–`.06` escritos en `tests/test_search.py` (`ShowMaxBytesTests`), con valores literales y sin constantes importadas del módulo bajo prueba.
- Propuesta completa y validada del corte en `work/M02-propuestas.md` §1: los 6 casos pasan con esa implementación aplicada en memoria.
- `-k ut_sr_21` y `-k test_tc_03` verdes; suite completa con 6 fallos, exactamente `UT-SR-22`, por faltar el corte.

## Pendiente y bloqueo

El corte corresponde a `src/mailquery/cli.py`, función `_show_call`, que no está en el alcance de escritura del brief (`src/mailquery/search.py`, `tests/test_search.py`). `run_show` procesa un solo uid; el bucle de uids, el tope de 60.000 caracteres y `not_delivered[]` viven en `_show_call` desde `show-varios-uid`. Hace falta que el orquestador amplíe el alcance y aplique:

1. `json_utf8_size` en el import de `mailquery.output` de `cli.py`.
2. El cuerpo de `_show_call` de `work/M02-propuestas.md` §1.2.
3. `_SHOW_VALUE_OPTIONS = ("--fields", "--max-bytes")` (`work/M02-propuestas.md` §1.3).

No hace falta tocar `src/mailquery/search.py`: sus parámetros `max_bytes`/`compact`/`generated_at` de M01 quedan como plumbing y el corte se mide en la respuesta completa.

## Próximos comandos (tras aplicar la propuesta)

```bash
python -B -m unittest discover -s tests -t . -k ut_sr_22
python -B -m unittest discover -s tests -t . -k test_tc_03
python -B -m unittest discover -s tests -t .
python -B -m coverage run -m unittest discover -s tests -t . && python -m coverage report --include=src/mailquery/search.py,src/mailquery/cli.py
git diff --check 8ecc68b && git diff --stat 8ecc68b
```

## Fallos abiertos

- `UT-SR-22.01`–`.06`: `FAILED` en el árbol actual por falta del corte (esperado). Con la propuesta: `OK`.
- Suite actual: `Ran 1949 tests` — `FAILED (failures=6, skipped=9)`; el `skipped=9` es el salto dinámico de `tests/test_smoke.py` sobre el correo real (olas de agentes en paralelo), no un salto nuevo de este cambio.

## Archivos

- Evidencia: `docs/plan/tope-de-bytes/work/M02-evidencia.md`
- Propuestas: `docs/plan/tope-de-bytes/work/M02-propuestas.md`