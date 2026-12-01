# M02 — `--since` obligatorio, validación de `max_age`, error `E_TIME_OUT_OF_RANGE` y retiro de `E_UNBOUNDED_SCAN` en CLI y núcleo

- **Spec:** `docs/changes/search-max-age.md` (contribuye sin completarla solo).
- **Ola / lote:** 2 / 1. **Rama de lote:** `feature/search-max-age-batch-1`. **Rama de milestone:** `feature/search-max-age-m02`, creada desde la punta de la rama de lote.
- **Commit base:** 4ee4826 (punta de `feature/search-max-age-batch-1` al lanzar; incluye M01 integrado con `SearchConfig.max_age` / `max_age_seconds`).
- **Baseline de la suite:** sobre la punta del lote 4ee4826: 1995 tests, OK (skipped=8), exit 0 (baseline 1990 OK/skipped=8 en `develop` e8734c8 + 5 tests nuevos UT-CFG-08 de M01; los skips son los habituales de plataforma y los de ventana temporal de smoke pueden fluctuar 8↔9 sin ser fallos).
- **Depende de:** M01 (`SearchConfig.max_age`, `SearchConfig.max_age_seconds`). **Usado por:** M03, M04.
- **ACs:** AC-123, AC-124, AC-125, AC-126 (comandos de datos y `doctor`), AC-128 (`search --help` y retiro de `E_UNBOUNDED_SCAN`).

## Objetivo

Añadir `E_TIME_OUT_OF_RANGE` (exit 4) y retirar `E_UNBOUNDED_SCAN` en `errors.py` y `search.py`, hacer `--since` siempre obligatorio en `mailquery search`, validar `--since` y `--until` contra `[search].max_age` antes de abrir el cliente, actualizar `search --help` y adaptar los tests afectados.

## Alcance

- En `src/mailquery/errors.py`:
  - Sustituir `"E_UNBOUNDED_SCAN"` por `"E_TIME_OUT_OF_RANGE"` en `_EXIT_ERRORS[4]`.
- En `src/mailquery/cli.py`:
  - Marcar `--since` como obligatorio (`required=True`) en `search_parser` y asegurar que su ausencia en `search` (incluido `--count`, `--group-by`, `--text` y con `max_age = "none"`) devuelva `E_USAGE` (exit 2) en la validación previa, sin crear `~/.mailquery`, leer `config.toml` ni abrir el cliente, con un `hint` en inglés que sugiera `--since` (p. ej. `--since 3mo`).
  - Capturar un único `now: datetime` por ejecución de `search`: parsear `--since` y `--until` (`E_BAD_TIME`, exit 2) en la validación previa (`_main()`, **antes** de crear `~/.mailquery` o leer `config.toml`), y después de cargar/validar `config.toml` y **antes** de tomar `RunLock` o abrir cualquier driver (`_run_command()`), comparar los instantes resueltos contra `now - max_age_seconds`. Si `since < cutoff` o `until < cutoff`, lanzar `MailqueryError("E_TIME_OUT_OF_RANGE", ...)` (exit 4) nombrando la opción (`--since` o `--until`), el límite activo (`[search].max_age`) y `~/.mailquery/config.toml` (más recomendación `3mo`) en el `hint`.
  - Actualizar la ayuda de `search --help` (`Examples` todos con `--since`; `Notes` documentan `--since` obligatorio, `[search].max_age` default `"1y"` / `"none"`, `E_TIME_OUT_OF_RANGE` (exit 4), recomendación `3mo`, y eliminan `E_UNBOUNDED_SCAN`).
- En `src/mailquery/search.py`:
  - Retirar `_require_bounded_scan` y toda emisión de `E_UNBOUNDED_SCAN`; conservar `[search].max_scan` (`E_SCAN_TOO_LARGE`, exit 4), `scan.candidates`, `scan.messages_read` y la extensión a `--to`/`--cc` en Windows.
- Añadir nuevos grupos de tests: `UT-CLI-22` en `tests/test_cli.py` y `UT-SR-24` en `tests/test_search.py`.
- Actualizar `UT-CLI-09.01`, `DOC-25.01` y `DOC-25.02` (retirar las tres aserciones obsoletas de acotamiento de `--text` en `tests/test_integration.py` líneas 2876, 2883 y 2906) y demás aserciones de `E_UNBOUNDED_SCAN` en `tests/test_cli.py`, `tests/test_integration.py` y `tests/test_outlook.py`, y añadir `--since` en todas las llamadas a `search` de: `tests/test_cli.py`, `tests/test_search.py`, `tests/test_group_count.py`, `tests/test_outlook.py`, `tests/test_integration.py`, `tests/test_fields.py`, `tests/test_content_wiring.py`, `tests/test_multidriver.py`, `tests/test_readonly.py`, `tests/test_logging.py`, `tests/test_mailboxes.py`, `tests/test_plugins.py`, `tests/test_uid.py` y las llamadas CLI de `tests/test_smoke.py`.

## Fuera de alcance

- Documentación en `README.md`, `README.es.md`, `docs/config.example.toml`, `skills/mailquery/SKILL.md` (M03).
- Servidor MCP, `tests/test_mcp_server.py` y la llamada MCP de `tests/test_smoke.py` (M04; se admiten de forma transitoria en M02 y se cierran en M04).

## Alcance de escritura

- `src/mailquery/cli.py`
- `src/mailquery/search.py`
- `src/mailquery/errors.py`
- `tests/test_cli.py`
- `tests/test_search.py`
- `tests/test_group_count.py`
- `tests/test_outlook.py`
- `tests/test_integration.py`
- `tests/test_fields.py`
- `tests/test_content_wiring.py`
- `tests/test_multidriver.py`
- `tests/test_readonly.py`
- `tests/test_logging.py`
- `tests/test_mailboxes.py`
- `tests/test_plugins.py`
- `tests/test_uid.py`
- `tests/test_smoke.py` (solo llamadas CLI)
- `docs/plan/search-max-age/M02-cli-search-max-age.md`
- `docs/plan/search-max-age/evidence/M02.md`
- `docs/plan/search-max-age/work/M02-handoff.md`
- `docs/plan/search-max-age/work/M02-proposals.md`

## Especificación

Rangos de `docs/changes/search-max-age.md` en el commit `1651653`:

- `### Requerimientos` (`RF-96`, líneas 40–59)
- `### Validación, precedencia y errores` (líneas 69–73)
- `## Criterios de aceptación` (`AC-123…AC-126`, `AC-128`, líneas 98–110)

## Puntos de entrada en el código

En el commit `1651653` (localizar por nombre si la línea se movió):

- `src/mailquery/cli.py`: textos de `search --help` (líneas 242–275), `_ArgumentParser.error()` (línea 395), `search_parser.add_argument("--since", ...)` (línea 577), `main()` (línea 799), `_main()` (línea 825), `_run_command()` (línea 1550), `_execute()` (línea 1750), `_build_filters()` (línea 2213).
- `src/mailquery/search.py`: `parse_relative_time()` (línea 279), `run_search()` (línea 585), `_require_bounded_scan()` (líneas 1702–1746), `_scan_too_large()` (línea 1748).
- `src/mailquery/errors.py`: `_EXIT_ERRORS` (línea 16).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04.** `_build_filters()` y la comprobación contra `[search].max_age` comparten el mismo `now: datetime` capturado una sola vez por invocación de `search`, garantizando que `--since 1y` con `max_age = "1y"` sea válido (`since == now - max_age`).

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Sustituir `E_UNBOUNDED_SCAN` por `E_TIME_OUT_OF_RANGE` en `errors.py`, implementar `--since` obligatorio y validación de `max_age` en `cli.py`, actualizar `search --help` y retirar `_require_bounded_scan` en `search.py` | ✅ |
| 2 | Añadir `UT-CLI-22` y `UT-SR-24` | ✅ |
| 3 | Actualizar `UT-CLI-09.01`, llamadas a `search` sin `--since` y casos de `E_UNBOUNDED_SCAN` en todos los archivos de test del alcance | ✅ |
| 4 | Correr gates locales, cobertura y escribir propuestas/evidencia | ✅ |

## Tests

- **Nuevo grupo `UT-CLI-22` (`tests/test_cli.py`, cubre AC-123, AC-124, AC-126, AC-128):**
  - `UT-CLI-22.01`: `search` sin `--since` (y con `--from`, `--unread`, `--text`) ⇒ `E_USAGE` (exit 2) con `--since 3mo` en `hint`, sin crear `~/.mailquery` ni leer `config.toml`.
  - `UT-CLI-22.02`: `search --count` y `search --group-by from` sin `--since` ⇒ `E_USAGE` (exit 2).
  - `UT-CLI-22.03`: `search` sin `--since` con `[search].max_age = "none"` ⇒ sigue dando `E_USAGE` (exit 2).
  - `UT-CLI-22.04`: `new`, `show`, `attachment`, `mailboxes`, `doctor` no exigen `--since`.
  - `UT-CLI-22.05`: `search --since 2y` (con default `1y`) ⇒ `E_TIME_OUT_OF_RANGE` (exit 4) antes de abrir el cliente, con el límite activo, recomendación `3mo` y `~/.mailquery/config.toml` en `hint`.
  - `UT-CLI-22.06`: con `[search].max_age` inválido, un comando de datos (`search --since 1w`) devuelve `E_CONFIG_INVALID` (exit 2) con formato y rango válidos en `hint`, y `doctor --json` hace fallar el chequeo `config` con `E_CONFIG_INVALID`.
  - `UT-CLI-22.07`: `search --help` documenta `--since` obligatorio, `[search].max_age`, `E_TIME_OUT_OF_RANGE`, recomendación `3mo`, ejemplos con `--since` y no menciona `E_UNBOUNDED_SCAN`.
- **Nuevo grupo `UT-SR-24` (`tests/test_search.py`, cubre AC-124, AC-125, AC-128 y precedencia de `RF-96`):**
  - `UT-SR-24.01`: default `"1y"` sin `config.toml`: `--since 3mo` y `--since 1y` pasan.
  - `UT-SR-24.02`: default `"1y"`: `--since 366d`, `--since 2y`, `--since 2020-01-01` ⇒ `E_TIME_OUT_OF_RANGE` (exit 4) nombrando `--since` y `[search].max_age`.
  - `UT-SR-24.03`: `--since 1mo --until 2020-01-01` (o `--until 2y`) ⇒ `E_TIME_OUT_OF_RANGE` (exit 4) con mensaje nombrando `--until` y `[search].max_age`.
  - `UT-SR-24.04`: con `E_TIME_OUT_OF_RANGE`, el driver/store nunca se abre.
  - `UT-SR-24.05`: `[search].max_age = "3mo"`: `--since 90d` y `--since 3mo` pasan; `--since 91d` y `--since 4mo` ⇒ `E_TIME_OUT_OF_RANGE`.
  - `UT-SR-24.06`: `[search].max_age = "none"` y `"NONE"`: `--since 10y` y `--since 2000-01-01` pasan.
  - `UT-SR-24.07`: `--since` con formato inválido (`--since foo`) sigue dando `E_BAD_TIME` (exit 2) antes de leer `config.toml`.
  - `UT-SR-24.08`: `search --text factura --since 2w` sin otro filtro no da `E_UNBOUNDED_SCAN` y sigue dando `E_SCAN_TOO_LARGE` (exit 4) si supera `[search].max_scan`.
- **Comandos de grupos (con `PYTHON="$(git rev-parse --git-common-dir)/../.venv/bin/python"`):**
  - `"$PYTHON" -B -m unittest discover -s tests -t . -v -k ut_cli_22`
  - `"$PYTHON" -B -m unittest discover -s tests -t . -v -k ut_sr_24`

## Documentación

`mailquery search --help` en `src/mailquery/cli.py`.

## Actualizaciones de spec propuestas

Proponer en `work/M02-proposals.md`:

- Filas `RC-01`…`RC-14` correspondientes a CLI/núcleo/errores/ayuda.
- Nuevos grupos `UT-CLI-22` y `UT-SR-24`; retiro de casos de `E_UNBOUNDED_SCAN` (`UT-SR-03.01…03`, `UT-SR-23.11`, el caso `E_UNBOUNDED_SCAN` de `UT-GRP-05.05`, `OL-24.01` y `OL-24.02`) en `docs/tests/retired.md` (manteniendo activos `UT-SR-03.04…06` y el caso `E_SCAN_TOO_LARGE` de `UT-GRP-05.05`, actualizados con `--since`); actualización de aserciones en `tests/test_cli.py`, `tests/test_integration.py` y `tests/test_outlook.py`; actualización de `docs/tests/acceptance-matrix.md`.

## Gates

Con `PYTHON="$(git rev-parse --git-common-dir)/../.venv/bin/python"` (ver `RULES.md`):

- `"$PYTHON" -B -m unittest discover -s tests -t . -v -k ut_cli_22`
- `"$PYTHON" -B -m unittest discover -s tests -t . -v -k ut_sr_24`
- Suite completa redirigida a `/tmp/mailquery-plan-logs/search-max-age/m02-suite.log`: cero fallos nuevos salvo los fallos transitorios esperados en `tests/test_mcp_server.py` y en el caso MCP de `tests/test_smoke.py` (que resuelve M04 en Ola 3); listar explícitamente los nombres de los fallos transitorios en la evidencia.
- Cobertura en `src/mailquery/cli.py,src/mailquery/search.py,src/mailquery/errors.py`.
- `git diff --check feature/search-max-age-batch-1...HEAD`

## Datos brutos de evidencia

Los indicados en la sección "Evidencia bruta" de `RULES.md`.

## Definition of Done

- `--since` es obligatorio en `search` (exit 2 `E_USAGE` en validación previa con hint `--since 3mo`).
- `[search].max_age` se valida contra `--since` y `--until` con `now` compartido, emitiendo `E_TIME_OUT_OF_RANGE` (exit 4) antes de abrir el cliente.
- `E_UNBOUNDED_SCAN` retirado de `src/` y sustituido/actualizado en los tests del alcance.
- `UT-CLI-22` y `UT-SR-24` en verde; suite completa en verde salvo los fallos transitorios documentados de MCP (cerrados en M04); cobertura ≥ 85 %; `git diff --check` limpio.

## Registro de progreso

**Tabla: Registro de progreso de M02**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-01 | 1 | Código: `E_TIME_OUT_OF_RANGE` en `_EXIT_ERRORS[4]`; `--since` con `required=True` y hint `--since 3mo`; resolución de `--since`/`--until` en la validación previa con `now` compartido (D-04); comprobación contra `[search].max_age` en `_run_command()` tras cargar `config.toml` y antes de `RunLock`/drivers; `search --help` con `--since` obligatorio, `[search].max_age`, `E_TIME_OUT_OF_RANGE` y recomendación `3mo`; retirados `_require_bounded_scan` y toda emisión de `E_UNBOUNDED_SCAN`. |
| 2026-12-01 | 2 | Grupos nuevos `UT-CLI-22` (7 casos, `tests/test_cli.py`) y `UT-SR-24` (8 casos, `tests/test_search.py`), en verde en solitario. |
| 2026-12-01 | 3 | `UT-CLI-09.01` y `UT-ATC-09.04` actualizados; retirados `UT-SR-03.01…03`, `UT-SR-23.11`, caso `E_UNBOUNDED_SCAN` de `UT-GRP-05.05`, `OL-24.01` y `OL-24.02` (propuestos a `docs/tests/retired.md`); `UT-SR-03.04…06` y caso `E_SCAN_TOO_LARGE` de `UT-GRP-05.05` actualizados con `--since`; `DOC-25.01/02` sin las tres aserciones obsoletas de acotamiento de `--text`; `--since` añadido a todas las llamadas CLI de `search` del alcance. |
| 2026-12-01 | 4 | Gates: grupos en verde; suite 2004 tests con solo los 7 fallos transitorios de MCP esperados (4 de `tests/test_smoke.py` + 3 de `tests/test_mcp_server.py`) y el fallo preexistente de `test_doc_15_08_reconciliation_table` (documento compartido del orquestador, fuera de alcance); cobertura cli 92.8 %, search 94.4 %, errors 97.1 %; `git diff --check` limpio. |
