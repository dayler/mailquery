# M02 — `--since` obligatorio, validación de `max_age` y retiro de `E_UNBOUNDED_SCAN` en CLI y núcleo

- **Spec:** `docs/changes/search-max-age.md` (contribuye sin completarla solo).
- **Ola / lote:** 2 / 1. **Rama de lote:** `feature/search-max-age-batch-1`. **Rama de milestone:** `feature/search-max-age-m02`, creada desde la punta de la rama de lote.
- **Commit base:** (inyectado por el orquestador al lanzar; cópialo aquí en tu primer commit). **Baseline de la suite:** (inyectado por el orquestador al lanzar, con fallos y skips conocidos; cópialo aquí).
- **Depende de:** M01 (`SearchConfig.max_age`, `SearchConfig.max_age_seconds`, `E_TIME_OUT_OF_RANGE`). **Usado por:** M04.
- **ACs:** AC-123, AC-124, AC-125, AC-126 (`doctor`), AC-128 (`search --help` y retiro de `E_UNBOUNDED_SCAN`).

## Objetivo

Hacer `--since` siempre obligatorio en `mailquery search`, validar `--since` y `--until` contra `[search].max_age` emitiendo `E_TIME_OUT_OF_RANGE` (exit 4) antes de abrir el cliente, retirar `E_UNBOUNDED_SCAN` de `search.py` y `errors.py`, actualizar `search --help` y adaptar la suite de tests.

## Alcance

- En `src/mailquery/cli.py`:
  - Marcar `--since` como obligatorio (`required=True`) en `search_parser` y asegurar que su ausencia en `search` (incluido `--count`, `--group-by`, `--text` y con `max_age = "none"`) devuelva `E_USAGE` (exit 2) en la validación previa, sin crear `~/.mailquery`, leer `config.toml` ni abrir el cliente, con un `hint` en inglés que sugiera `--since` (p. ej. `--since 3mo`).
  - Capturar un único `now: datetime` por ejecución de `search` para parsear `--since`/`--until` y compararlos contra `now - max_age_seconds` después de cargar/validar `config.toml` y **antes** de tomar el lock o abrir cualquier driver. Si `since < cutoff` o `until < cutoff`, lanzar `MailqueryError("E_TIME_OUT_OF_RANGE", ...)` (exit 4) nombrando la opción (`--since` o `--until`), el límite activo (`[search].max_age`) y `~/.mailquery/config.toml` (más recomendación `3mo`) en el `hint`.
  - Actualizar la ayuda de `search --help` (`Examples` todos con `--since`; `Notes` documentan `--since` obligatorio, `[search].max_age` default `"1y"` / `"none"`, recomendación `3mo`, y eliminan `E_UNBOUNDED_SCAN`).
- En `src/mailquery/search.py`:
  - Retirar `_require_narrowing_filter` y toda emisión de `E_UNBOUNDED_SCAN`; conservar `[search].max_scan` (`E_SCAN_TOO_LARGE`, exit 4), `scan.candidates`, `scan.messages_read` y la extensión a `--to`/`--cc` en Windows.
- En `src/mailquery/errors.py`:
  - Retirar `"E_UNBOUNDED_SCAN"` de `_EXIT_ERRORS[4]`. (Si `errors.py` no está en el alcance de M03, M02 es el único escritor de `errors.py` en Ola 2).
- Añadir nuevos grupos de tests: `UT-CLI-22` en `tests/test_cli.py` y `UT-SR-24` en `tests/test_search.py`.
- Adaptar todos los tests existentes que invocaban `search` sin `--since` o esperaban `E_UNBOUNDED_SCAN` en: `tests/test_cli.py`, `tests/test_search.py`, `tests/test_group_count.py`, `tests/test_outlook.py`, `tests/test_integration.py`, `tests/test_fields.py`, `tests/test_content_wiring.py`, `tests/test_multidriver.py`, `tests/test_readonly.py`.

## Fuera de alcance

- Documentación en `README.md`, `README.es.md`, `docs/config.example.toml`, `skills/mailquery/SKILL.md` (M03).
- Servidor MCP y `tests/test_mcp_server.py` (M04; nota: si algún test de `test_mcp_server.py` falla tras M02 porque invoca `search` sin `--since`, ese ajuste se hace en M04 — documentarlo en `work/M02-proposals.md` y no salir del alcance de escritura).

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
- `docs/plan/search-max-age/M02-cli-search-max-age.md`
- `docs/plan/search-max-age/work/M02-handoff.md`
- `docs/plan/search-max-age/work/M02-proposals.md`

## Especificación

Rangos de `docs/changes/search-max-age.md`:

- `### Requerimientos` (`RF-96`, líneas 40–60)
- `### Validación, precedencia y errores` (líneas 70–75)
- `## Criterios de aceptación` (`AC-123…AC-126`, `AC-128`, líneas 99–111)

## Puntos de entrada en el código

En el commit `c1aeb78` (localizar por nombre si la línea se movió):

- `src/mailquery/cli.py`: textos de `search --help` (líneas 242–275), `search_parser.add_argument("--since", ...)` (línea 577), `main()` (línea 799), `_execute()` (línea 1750).
- `src/mailquery/search.py`: `parse_relative_time()` (línea 279), `run_search()` (línea 585), `_require_narrowing_filter` / `E_UNBOUNDED_SCAN` (líneas 1705–1746), `_scan_too_large()` (línea 1748).
- `src/mailquery/errors.py`: `_EXIT_ERRORS` (línea 16).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04.** `_build_filters()` y la comprobación contra `[search].max_age` comparten el mismo `now: datetime` capturado una sola vez por invocación de `search`, garantizando que `--since 1y` con `max_age = "1y"` sea válido (`since == now - max_age`).

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Implementar `--since` obligatorio, validación de `max_age` (`E_TIME_OUT_OF_RANGE`), actualización de `search --help` y retiro de `E_UNBOUNDED_SCAN` | ⚪ |
| 2 | Añadir `UT-CLI-22` y `UT-SR-24` | ⚪ |
| 3 | Actualizar llamadas a `search` sin `--since` y casos de `E_UNBOUNDED_SCAN` en la suite de tests del alcance | ⚪ |
| 4 | Correr gates locales, cobertura y escribir propuestas/evidencia | ⚪ |

## Tests

- **Nuevo grupo `UT-CLI-22` (`tests/test_cli.py`, cubre AC-123, AC-124, AC-126, AC-128):**
  - `UT-CLI-22.01`: `search` sin `--since` (y con `--from`, `--unread`, `--text`) ⇒ `E_USAGE` (exit 2) con `--since 3mo` en `hint`, sin crear `~/.mailquery` ni leer `config.toml`.
  - `UT-CLI-22.02`: `search --count` y `search --group-by from` sin `--since` ⇒ `E_USAGE` (exit 2).
  - `UT-CLI-22.03`: `search` sin `--since` con `[search].max_age = "none"` ⇒ sigue dando `E_USAGE` (exit 2).
  - `UT-CLI-22.04`: `new`, `show`, `attachment`, `mailboxes`, `doctor` no exigen `--since`.
  - `UT-CLI-22.05`: `search --since 2y` (con default `1y`) ⇒ `E_TIME_OUT_OF_RANGE` (exit 4) antes de abrir el cliente, con límite y `~/.mailquery/config.toml` en `hint`.
  - `UT-CLI-22.06`: `doctor --json` con `[search].max_age` inválido ⇒ chequeo `config` falla con `E_CONFIG_INVALID`.
  - `UT-CLI-22.07`: `search --help` documenta `--since` obligatorio, `[search].max_age`, recomendación `3mo`, ejemplos con `--since` y no menciona `E_UNBOUNDED_SCAN`.
- **Nuevo grupo `UT-SR-24` (`tests/test_search.py`, cubre AC-124, AC-125, AC-128):**
  - `UT-SR-24.01`: default `"1y"` sin `config.toml`: `--since 3mo` y `--since 1y` pasan.
  - `UT-SR-24.02`: default `"1y"`: `--since 366d`, `--since 2y`, `--since 2020-01-01` ⇒ `E_TIME_OUT_OF_RANGE` (exit 4).
  - `UT-SR-24.03`: `--since 1mo --until 2020-01-01` (o `--until 2y`) ⇒ `E_TIME_OUT_OF_RANGE` (exit 4).
  - `UT-SR-24.04`: con `E_TIME_OUT_OF_RANGE`, el driver/store nunca se abre.
  - `UT-SR-24.05`: `[search].max_age = "3mo"`: `--since 90d` y `--since 3mo` pasan; `--since 91d` y `--since 4mo` ⇒ `E_TIME_OUT_OF_RANGE`.
  - `UT-SR-24.06`: `[search].max_age = "none"` y `"NONE"`: `--since 10y` y `--since 2000-01-01` pasan.
  - `UT-SR-24.07`: `--since` con formato inválido (`--since foo`) sigue dando `E_BAD_TIME` (exit 2) antes de leer `config.toml`.
  - `UT-SR-24.08`: `search --text factura --since 2w` sin otro filtro no da `E_UNBOUNDED_SCAN` y sigue dando `E_SCAN_TOO_LARGE` (exit 4) si supera `[search].max_scan`.
- **Comandos de grupos:**
  - `python3 -B -m unittest discover -s tests -t . -v -k ut_cli_22`
  - `python3 -B -m unittest discover -s tests -t . -v -k ut_sr_24`

## Documentación

`mailquery search --help` en `src/mailquery/cli.py`.

## Actualizaciones de spec propuestas

Proponer en `work/M02-proposals.md`:

- Filas `RC-01`…`RC-14` correspondientes a CLI/núcleo/errores/ayuda.
- Nuevos grupos `UT-CLI-22` y `UT-SR-24`, retiro de casos de `E_UNBOUNDED_SCAN` (`UT-SR-03`, `UT-GRP-05.05`, `OL-24.01`, `OL-24.02`) en `docs/tests/retired.md` y actualización de `docs/tests/acceptance-matrix.md`.

## Gates

- `python3 -B -m unittest discover -s tests -t . -v -k ut_cli_22`
- `python3 -B -m unittest discover -s tests -t . -v -k ut_sr_24`
- Suite completa (excepto `test_mcp_server.py` si requiere el cambio de M04, reportando el resultado exacto) redirigida a `/tmp/mailquery-plan-logs/search-max-age/m02-suite.log`.
- Cobertura en `src/mailquery/cli.py,src/mailquery/search.py,src/mailquery/errors.py`.
- `git diff --check feature/search-max-age-batch-1...HEAD`

## Datos brutos de evidencia

Los indicados en la sección "Evidencia bruta" de `RULES.md`.

## Definition of Done

- `--since` es obligatorio en `search` (exit 2 `E_USAGE` en validación previa con hint `--since 3mo`).
- `[search].max_age` se valida contra `--since` y `--until` con `now` compartido, emitiendo `E_TIME_OUT_OF_RANGE` (exit 4) antes de abrir el cliente.
- `E_UNBOUNDED_SCAN` retirado de `src/` y reemplazado/actualizado en los tests del alcance.
- `UT-CLI-22` y `UT-SR-24` en verde; cobertura ≥ 85 %; `git diff --check` limpio.

## Registro de progreso

**Tabla: Registro de progreso de M02**

| Fecha | Fase | Nota |
|---|---|---|
