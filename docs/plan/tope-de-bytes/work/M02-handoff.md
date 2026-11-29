# M02 — Handoff

## Hecho (relanzamiento 1, completo)

- Alcance ampliado a `src/mailquery/cli.py` (`f8b6265`) y plan de `work/M02-propuestas.md` §1 aplicado:
  1. `json_utf8_size` importado de `mailquery.output`.
  2. `_show_call` corta la respuesta por bytes con la medición exacta de D-04, respetando el tope de 60.000 caracteres, `failed[]` y `not_delivered[]`, y sin warnings nuevos.
  3. `_SHOW_VALUE_OPTIONS = ("--fields", "--max-bytes")`.
- `src/mailquery/search.py` no se tocó.
- `UT-SR-22.01`–`.06` verdes: `Ran 6 tests` — `OK`.
- `-k ut_sr_21`: `Ran 12 tests` — `OK`; `-k test_tc_03`: `Ran 2 tests` — `OK`.
- Suite completa: `Ran 1949 tests in 186.919s` — `OK (skipped=8)`, sin fallos nuevos frente a la línea base de 1943.
- Cobertura: `search.py` 95.0%, `cli.py` 92.8%, total 93.9%.
- Fases 1–3 del brief en 🟢; Registro de progreso actualizado.

## Pendiente

Ninguno bloqueante en M02. Para la integración del lote:

- Verificar el diff completo de la rama (`git diff 8ecc68b`) y que `docs/changes/tope-de-bytes.md` conserve RC-11 y RC-16 en `pendiente` hasta la conciliación de la unidad.
- `docs/tests/search.md` no necesita cambios: `UT-SR-22` ya estaba definido sin marca `[pendiente]` y los seis casos existen y pasan.

## Próximos comandos (verificación del gate)

```bash
python -B -m unittest discover -s tests -t . -k ut_sr_22
python -B -m unittest discover -s tests -t . -k ut_sr_21
python -B -m unittest discover -s tests -t . -k test_tc_03
python -B -m unittest discover -s tests -t .
python -B -m coverage run -m unittest discover -s tests -t . && python -m coverage report --include=src/mailquery/search.py,src/mailquery/cli.py
git diff --check 8ecc68b && git diff --stat 8ecc68b
```

## Fallos abiertos

Ninguno. `UT-SR-22.01`–`.06` verdes; suite completa `OK (skipped=8)`.

## Archivos

- Evidencia: `docs/plan/tope-de-bytes/work/M02-evidencia.md`
- Propuestas (plan aceptado): `docs/plan/tope-de-bytes/work/M02-propuestas.md`