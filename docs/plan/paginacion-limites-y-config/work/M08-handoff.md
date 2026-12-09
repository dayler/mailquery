# Relevo — M08

## Hecho

- `src/mailquery/cursor.py` (420 líneas): token `mqc1_<base64url>` y `--raw-cursor`, hash `q`, `seen` con `MAX_SEEN = 5`, corte por ancla, validadores de CLI y de `max_age`, codificación de `next_cursor`.
- `src/mailquery/search.py` (3365 líneas): `Filters.since_raw`/`until_raw`, cursor por ancla, continuación sin deriva de `since`, `next_cursor` solo con `truncated: true`, `hint` unificado, corte fila a fila y búsqueda binaria en `_max_bytes_length`; retirados `_retreat_to_second` y `_search_bytes_hint`.
- `src/mailquery/cli.py` (3288 líneas): `--cursor`/`--raw-cursor` registrados, validación previa al home y `max_age` tras `config.toml`.
- `tests/test_search_cursor.py` (`UT-SR-32.01`–`.13`, 522 líneas) y actualizaciones de `UT-SR-21` y `OL-43`.
- Commits: `047a924`, `93c97d5`, `d5c74d6`.

## Pendiente (fuera del alcance de escritura)

- `tests/test_content_wiring.py`, `CompatibilityTests.test_ut_cw_06_01_content_notice_is_the_only_new_key`: el fixture con `attachments=True` devuelve `count: 20` y `truncated: true`, por lo que el contrato nuevo añade `next_cursor`. Opciones de arreglo:
  1. Añadir `"next_cursor"` entre `"truncated"` y `"hint"` en la lista esperada del `search`.
  2. Pasar `--limit 500` en esa búsqueda para que no trunque y mantener la lista estable.
- Tras ese cambio, volver a correr la compuerta `suite`: los 16 fallos/errores de `tests/test_smoke.py` son de la línea base (Full Disk Access).

## Siguiente comando

```sh
python3 scripts/run-test.py suite /tmp/mailquery-plan-paginacion-limites-y-config-logs/m08-suite.log
```

## Fallos abiertos

- `UT-CW-06.01` (una lista de claves en `tests/test_content_wiring.py`), ajeno a la línea base y fuera del alcance del brief.
- `tests/test_smoke.py`: 16 casos de entorno de la línea base, sin regresiones.
