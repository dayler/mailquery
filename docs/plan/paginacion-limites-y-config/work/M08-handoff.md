# Relevo — M08

## Hecho

- `src/mailquery/cursor.py` (420 líneas): token `mqc1_<base64url>` y `--raw-cursor`, hash `q`, `seen` con `MAX_SEEN = 5`, corte por ancla, validadores de CLI y de `max_age`, codificación de `next_cursor`.
- `src/mailquery/search.py` (3365 líneas): `Filters.since_raw`/`until_raw`, cursor por ancla, continuación sin deriva de `since`, `next_cursor` solo con `truncated: true`, `hint` unificado, corte fila a fila y búsqueda binaria en `_max_bytes_length`; retirados `_retreat_to_second` y `_search_bytes_hint`.
- `src/mailquery/cli.py` (3288 líneas): `--cursor`/`--raw-cursor` registrados, validación previa al home y `max_age` tras `config.toml`.
- `tests/test_search_cursor.py` (`UT-SR-32.01`–`.13`, 522 líneas) y actualizaciones de `UT-SR-21` y `OL-43`.
- Commits: `047a924`, `93c97d5`, `d5c74d6`.

## Parte B

- `tests/test_content_wiring.py`, `CompatibilityTests.test_ut_cw_06_01_content_notice_is_the_only_new_key`: la lista esperada del `search` truncado incluye `next_cursor` entre `truncated` y `hint`. Commit `22dda6b`.
- Compuertas corridas: `one tests/test_content_wiring.py` (`Ran 59 — OK`), `suite` (`Ran 2308 — 14 fallos + 2 errores + 11 omitidos, los 16 de smoke de la línea base`), `cov` (`cursor.py 94.1%`, `search.py 94.1%`, `cli.py 92.7%`) y `verify-milestone.py` (`status: PASS`, `clean: True`).

## Siguiente comando

Ninguno: las compuertas del milestone pasan y no quedan fallos abiertos.

## Fallos abiertos

- Ninguno fuera de la línea base. Los 16 casos de `tests/test_smoke.py` (`E_PERMISSION` por falta de Full Disk Access) son de entorno y no son regresiones.
