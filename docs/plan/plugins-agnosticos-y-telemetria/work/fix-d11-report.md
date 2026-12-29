# Fix D-11 — retirar guard transitorio de `cli` en packaging

- **Rama:** `feature/plugins-agnosticos-y-telemetria-fix-d11` | base `9da532b`
- **Alcance:** solo `tests/test_packaging.py`; `src/` y otros tests intactos.

## Cambios

- L31: el `try/except ImportError` que dejaba `cli = None` (antes L31–34) pasa a import estricto `from mailquery import cli`.
- Retirados los 2 decoradores `@unittest.skipIf(cli is None, "the CLI command parser is unavailable")`: DOC-17.03 (def ahora L409) y DOC-28.01 (def ahora L848).
- `grep` de `skipIf|cli is None|cli = None` → 0 referencias al guard.
- Archivo: 1023 → 1018 líneas (≤1050); diff 1 inserción, 6 eliminaciones; sin violaciones nuevas de longitud/anidación (4 líneas >120 preexistentes sin cambios).

## Puertas

- **packaging:** 38 tests OK, 0 skipped, exit 0 (0.35s) — `fix-d11-packaging.log`.
- **suite:** 2613 tests OK, 0 fallos, 11 skips de host, exit 0 (181.6s) — `fix-d11-suite.log`.

## D-11

- Cumplido: guard e `skipIf` transitorios eliminados; DOC-17.03 y DOC-28.01 corren incondicionales (38/38 OK sin skip). Sin masking: `mailquery.cli` importa limpio.

## Logs

- `/tmp/mplan-plugins-agnosticos-y-telemetria/fix-d11-packaging.log`
- `/tmp/mplan-plugins-agnosticos-y-telemetria/fix-d11-suite.log`
