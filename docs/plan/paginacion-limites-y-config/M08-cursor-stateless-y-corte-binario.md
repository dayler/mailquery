# M08 — Motor de cursor stateless (`cursor.py`), CLI `--cursor`/`--raw-cursor` y corte binario fila a fila

- **Especificación:** `docs/changes/paginacion-limites-y-config.md` (`AC-166`–`AC-171` completos y `AC-172` CLI/núcleo).
- **Ola / lote:** 6 / 3. **Rama de lote:** `feature/paginacion-limites-y-config-batch-3`. **Rama de milestone:** `feature/paginacion-limites-y-config-m08`, creada desde el tip del lote 3 (tras integrar el lote 2).
- **Commit base:** `c72c03cee55bc7e204d73ca647894143955a021c`. **Línea base de suite:** `Ran 2295 tests in 144.293s — FAILED (failures=14, errors=2, skipped=11)` (16 casos de `tests/test_smoke.py` con `E_PERMISSION` por falta de Full Disk Access).
- **Depende de:** M06 (corte limpio de `config.toml`), M07 (lote 2 integrado). **Usado por:** M09.
- **ACs:** AC-166, AC-167, AC-168, AC-169, AC-170, AC-171, AC-172 (CLI `--cursor`/`--raw-cursor`, validación previa, `cursor.s` vs `max_age`).

## Objetivo

Crear `src/mailquery/cursor.py` con el protocolo de cursor stateless (`mqc1_<base64url>` y `--raw-cursor`), exponer `--cursor` y `--raw-cursor` en `cli.py`, integrar el corte por ancla en `run_search` junto a `since_raw`/`until_raw` en `Filters`, retirar `_retreat_to_second` en favor de corte fila a fila mediante fast-path `len(page)` + búsqueda binaria en `_max_bytes_length`, emitir `next_cursor` y `hint` unificado, y actualizar `tests/test_search.py` (`UT-SR-21`), `tests/test_outlook.py` (`OL-43`) y `tests/test_search_cursor.py` (`UT-SR-32.01`–`.13`).

## Alcance

- Crear `src/mailquery/cursor.py` (`<= 800` líneas) con:
  - Constantes `MAX_SEEN = 5`, `CURSOR_PREFIX = "mqc1_"`, `CURSOR_VERSION = 1`.
  - Dataclass `SearchCursor(version: int, date_received: int | None, seen: tuple[str, ...], query_hash: str, since: int | None)`.
  - `compute_query_hash(...) -> str`: 12 hex minúsculas del SHA-256 del JSON canónico (`sort_keys=True, separators=(",", ":")`) de los filtros normalizados (`subject` con `_filter_terms`, `not_subject` con `_not_subject_groups`, `from`, `not_from`, `to`, `cc`, `text`/`text_any` términos efectivos normalizados, `unread`, `flagged`, `has_attachments`, `include_mailboxes` con `_parse_include_mailboxes`, y `since_raw`/`until_raw` tras `.strip()` o `None`). Excluye presentación/paginación (`limit`, `max_bytes`, `fields`, `strip_links`, `keep_quoted`, `matches`, `log_level`, `compact`, `raw_cursor`).
  - `decode_cursor(token: str, *, raw: bool) -> SearchCursor`: validación estricta (`mqc1_<base64url sin '='>` salvo `raw=True`; JSON compacto válido; claves exactas `{v, d, seen, q, s}`; `v == 1` `int` no `bool`; `d` `int` no `bool` o `None`; `seen` `list[str]` no vacía de 1..5 strings no vacíos; `q` string de 12 hex; `s` `int` no `bool` o `None`). Cualquier error ⇒ `MailqueryError("E_USAGE", exit_code=2)`.
  - `validate_cursor_cli_args(cursor_token: str | None, raw_cursor: bool, *, only_count: bool, group_by: Sequence[str]) -> SearchCursor | None`: rechaza en validación previa (antes de `~/.mailquery` y del store) combinar `--cursor` o `--raw-cursor` con `--count` o `--group-by` ⇒ `E_USAGE`, y decodifica el token si se pasó `--cursor`.
  - `validate_cursor_since_max_age(cursor: SearchCursor, max_age_seconds: int | None, now: float, max_age_text: str) -> None`: valida `cursor.s` (cuando es `int`) contra `now − max_age_seconds` ⇒ `E_TIME_OUT_OF_RANGE` (exit 4).
  - `encode_cursor(...)` y `next_cursor_state(...)`: acumulación de `seen[-5:]` cuando `d` coincide con el cursor previo, reinicio cuando `d` cambia o pasa a `None`.
  - `apply_cursor_slice(rows, cursor: SearchCursor) -> list[...]` con corte por ancla siempre en `same_second` (`last_match_idx + 1:`, continúa si `same_second` está vacío, `E_USAGE` si `same_second` no está vacío y ningún `uid` de `seen` coincide).
- Modificar `src/mailquery/search.py` (sin crecer sobre `3.373` líneas; idealmente encoger al retirar `_retreat_to_second`):
  - Añadir a `Filters` (`L241–L259`) los campos opcionales `since_raw: str | None = None, until_raw: str | None = None` para alimentar `compute_query_hash` sin alterar los timestamps resueltos.
  - Eliminar `_retreat_to_second` (L3116) y toda lógica de bloque del primer segundo; cortar siempre fila a fila (mínimo 1 fila).
  - En `_max_bytes_length` (L3296): evaluar `len(page)` en `O(1)` primero (si cabe íntegra con `truncated=False`, devolver `len(page)` sin recortar); si excede `max_bytes`, ejecutar búsqueda binaria en `1..len(page) - 1` garantizando respuesta `<= max_bytes` o `1` elemento mínimo.
  - En `run_search(filters, ..., cursor_token: str | None = None, raw_cursor: bool = False)`: cuando `cursor is None`, usar `effective_since = int(filters.since)` desde la página 1 si `filters.since is not None`; cuando `cursor is not None`, consultar a los drivers con `effective_since = cursor.s` (evitando deriva si `--since 2w` se repite en página 2+) y conservar `cursor.s` como campo `s` de cualquier `next_cursor` emitido; calcular `effective_until = min(filters.until, cursor.d + 1)` si `filters.until is not None` o `cursor.d + 1` si `filters.until is None` cuando `d` es entero (manteniendo `filters.until` si `d` es `None`), aplicar `apply_cursor_slice`, emitir `next_cursor` justo después de `truncated` y antes de `hint` solo cuando `truncated: True` (omitirlo cuando `False`, incluso en `--count` y `--group-by`), emitir el `hint` unificado sin duplicar el token y `hint: null` si una página posterior con `--cursor` devuelve `count: 0`.
- Modificar `src/mailquery/cli.py` (sin crecer sobre `3.290` líneas):
  - Registrar `--cursor TOKEN` (`str`) y `--raw-cursor` (`action="store_true"`) en `search` (`build_parser`), llamar a `validate_cursor_cli_args` en la validación previa y a `validate_cursor_since_max_age` tras cargar `config.toml`, poblar `since_raw = args.since.strip()` y `until_raw = args.until.strip()` (si existe) en `Filters`, y pasar `cursor_token` y `raw_cursor` a `run_search`.
- Crear `tests/test_search_cursor.py` (`UT-SR-32.01`–`.13`, cubriendo los 10 escenarios y bordes).
- Actualizar en `tests/test_search.py` (`L596`, `L2614`, `L2755`, `L2784`, `L2837`, `L2839–L2863` `UT-SR-21.05`, `L2864–L2881` `UT-SR-21.06`, `L2908` `UT-SR-21.07`, `L3278`; sin crecer sobre `3.876`) y en `tests/test_outlook.py` (`L7709–L7772` `OL-43.01` y `OL-43.02`; sin crecer sobre `7.772`) los bucles de paginación `--until` → `--cursor` con `next_cursor` y el corte fila a fila.

## Fuera de alcance

- Ocultar `raw_cursor`, actualizar `SERVER_INSTRUCTIONS` e inyectar `commands.mcp.max_bytes` en `mcp_server.py` (M09).
- Documentación de usuario (`cli_help.py`, `SKILL.md`, `README*`, `docs/INTERFACES.md`) (M10).

## Alcance de escritura

- `src/mailquery/cursor.py` (nuevo, `<= 800`)
- `src/mailquery/search.py` (sin crecer sobre `3.373`)
- `src/mailquery/cli.py` (sin crecer sobre `3.290`)
- `tests/test_search_cursor.py` (nuevo, `<= 1.050`)
- `tests/test_search.py` (`UT-SR-21` y `_truncated_hint`, sin crecer sobre `3.876`)
- `tests/test_outlook.py` (solo `OL-43.01` y `OL-43.02`, sin crecer sobre `7.772`)
- `tests/test_content_wiring.py` (solo `UT-CW-06.01`; alcance ampliado por el orquestador al partir el trabajo restante de M08, 2026-12-09)
- `docs/plan/paginacion-limites-y-config/M08-cursor-stateless-y-corte-binario.md`
- `docs/plan/paginacion-limites-y-config/evidence/M08.md`
- `docs/plan/paginacion-limites-y-config/work/M08-handoff.md`
- `docs/plan/paginacion-limites-y-config/work/M08-proposals.md`

## Especificación

Rangos de `docs/changes/paginacion-limites-y-config.md`:

- Bloque 1 (paginación stateless, CLI `--cursor`/`--raw-cursor` y algoritmo): L30–L66
- Bloque 3 (búsqueda binaria): L86–L89
- Requerimientos `RF-108` y `RF-110` (corte binario): L123–L137, L163
- Decisión `ADR-57`: L184–L185
- Criterios `AC-166`–`AC-172`: L190–L203

## Puntos de entrada en el código

- `src/mailquery/search.py`: `Filters` (L241–L259), `run_search` (L571), `_search_payload` / `_truncated_hint` (L760–L810), `_retreat_to_second` (L3116), `_max_bytes_length` (L3296).
- `src/mailquery/cli.py`: `build_parser` (L327), `_execute` (L1725), `_check_max_age` (L2144), `_build_filters` (L2171).
- `tests/test_search.py`: L596, L2614, L2755, L2784, L2837, L2839–L2863 (`UT-SR-21.05`), L2864–L2881 (`UT-SR-21.06`), L2908 (`UT-SR-21.07`), L3278.
- `tests/test_outlook.py`: L7709–L7772 (`OL-43.01`, `OL-43.02`).

## Refactors previos

Extraer toda la lógica y validaciones de cursor a `src/mailquery/cursor.py` para respetar el tope de líneas de `src/mailquery/search.py` (`3.373`) y `src/mailquery/cli.py` (`3.290`). El alcance de `6` archivos (`3` `src/` + `3` `tests/`) queda justificado en `D-06`.

## Decisiones aplicables

- **D-06:** 6 archivos autorizados para evitar roturas intermedias en `UT-SR-21` y `OL-43`.
- **D-08:** `search.py`, `cli.py`, `test_search.py` y `test_outlook.py` no deben crecer.
- **ADR-57:** Corte por ancla siempre en `same_second`, `MAX_SEEN = 5`, cero comparaciones de IDs nativos, fast-path `len(page)` antes de búsqueda binaria.

## Fases

**Tabla: Fases de M08**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Crear `src/mailquery/cursor.py` (codificador, decodificador, hash `q`, `seen`, `apply_cursor_slice`, validadores CLI/max_age) | ✅ |
| 2 | Integrar `Filters.since_raw`/`until_raw`, cursor y corte binario sin `_retreat_to_second` en `search.py`, y registrar `--cursor`/`--raw-cursor` en `cli.py` | ✅ |
| 3 | Crear `tests/test_search_cursor.py` (`UT-SR-32.01`–`.13`), actualizar `UT-SR-21` (`test_search.py`) y `OL-43` (`test_outlook.py`), correr `one`/`suite`/`cov`/`verify-milestone.py` | ✅ (compuerta `suite` con 1 fallo fuera de alcance: `UT-CW-06.01`) |

## Pruebas

- Nuevo archivo `tests/test_search_cursor.py` (`UT-SR-32`, `Requisitos: RF-108, RF-110, AC-166..AC-172`):
  - `.01` (P): `AC-166` — `--limit` trunca ⇒ `next_cursor` (`mqc1_<base64url>` sin `=`) ubicado entre `truncated` y `hint`, con `hint` literal `"pass --cursor with next_cursor to continue, or narrow the filters / raise --limit"` sin duplicar el token; última página ⇒ `truncated: false` y clave `next_cursor` ausente (nunca `null`/`""`); página 1 con `count: 0` también omite `next_cursor`.
  - `.02` (P): `AC-166` — Página posterior con `--cursor` que devuelve `count: 0` ⇒ `truncated: false`, sin `next_cursor` y `hint: null`.
  - `.03` (P/N): `AC-166` — `search --count` y `search --group-by` (tanto truncado >100 grupos como no truncado) nunca incluyen `next_cursor`.
  - `.04` (P): `AC-167` — `--max-bytes` corta fila a fila sin retroceder al segundo anterior, `hint` literal `"pass --cursor with next_cursor to continue, or narrow the filters / raise --max-bytes"`, si la 1.ª fila sola excede `N` entrega esa 1 fila completa, y fast-path `len(page)` no trunca si cabe entero.
  - `.05` (P): `AC-168` — Ráfaga en el mismo segundo de `12` mensajes con `--limit 3` ⇒ 4 páginas, `len(seen) <= 5` en todos los tokens, 0 duplicados ni omisiones y fin sin `next_cursor` (Escenario 1).
  - `.06` (P): `AC-169` — Pérdida parcial de ancla (`seen[-1]` borrado, `seen[-2]` vivo en `d`) recupera el corte desde `seen[-2]` (Escenario 2).
  - `.07` (P): `AC-169` — `same_second` vacío (único mensaje en `d` borrado o deja de cumplir `--unread`) continúa limpiamente en `< d` sin error (Escenario 3).
  - `.08` (N): `AC-170` — `same_second` no vacío con pérdida total de ancla (`seen` ausente) devuelve siempre `E_USAGE` (exit 2) (Escenario 4).
  - `.09` (P): `AC-171` — Ráfaga `date_received: null` > 5 (en plugin o backend de prueba que emite filas sin fecha) pagina en múltiples páginas sin duplicados ni omisiones (Escenario 5).
  - `.10` (P): `AC-171` — Empate multi-driver en el mismo segundo `d` preserva el orden total entre páginas (Escenario 6).
  - `.11` (P): `AC-171` — `--max-bytes` + `--cursor` en múltiples páginas con búsqueda binaria (incluyendo caso con `len(page)` menor que `len(page)-1`) recorre todo sin duplicados ni omisiones (Escenario 7).
  - `.12` (N): `AC-172` — Validación previa y filtros: token mal formado, versión `2`, bool en `v`/`d`/`s`, JSON crudo sin `--raw-cursor`, `--cursor` o `--raw-cursor` combinado con `--count` o `--group-by`, mismatch de `q`, invariancia de `q` ante `--fields`/`--limit`/`--max-bytes`/`--compact` (Escenario 8).
  - `.13` (P/N): `AC-172` — Anclaje de `--since` relativo (`s = int(since)` desde página 1) aunque avance el reloj + validación de `cursor.s` contra `commands.search.max_age` (`E_TIME_OUT_OF_RANGE`, exit 4) + `--raw-cursor` CLI ida y vuelta (Escenarios 9 y 10 en CLI/núcleo).
- Actualizar `tests/test_search.py` (`UT-SR-21.01`–`.07`, incluidos retroceso eliminado `.06` y hint único `.07`) y `tests/test_outlook.py` (`OL-43.01` y `OL-43.02`).
- Comandos: `python3 scripts/run-test.py one tests/test_search_cursor.py`, `python3 scripts/run-test.py one tests/test_search.py`, `python3 scripts/run-test.py one discover -s tests -t . -k ol_43`.

## Documentación

Ninguna fuera de propuestas a `docs/tests/*`.

## Actualizaciones de especificación

Proponer en `work/M08-proposals.md`: definición completa de `UT-SR-32.01`–`.13` y actualización de `UT-SR-21` (`docs/tests/search.md`), actualización de `OL-43` (`docs/tests/outlook-data.md`), registro de `tests/test_search_cursor.py` en `docs/tests/TEST-CATALOG.md`, y `docs/tests/acceptance-matrix.md`.

## Compuertas

- `python3 scripts/run-test.py one tests/test_search_cursor.py`
- `python3 scripts/run-test.py one tests/test_search.py`
- `python3 scripts/run-test.py one discover -s tests -t . -k ol_43`
- `python3 scripts/run-test.py suite /tmp/mailquery-plan-paginacion-limites-y-config-logs/m08-suite.log`
- `python3 scripts/run-test.py cov /tmp/mailquery-plan-paginacion-limites-y-config-logs/m08-cov.log --include=src/mailquery/cursor.py,src/mailquery/search.py,src/mailquery/cli.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La de `RULES.md`, incluyendo confirmación de que `search.py <= 3373`, `cli.py <= 3290`, `test_search.py <= 3876` y `test_outlook.py <= 7772`.

## Definición de hecho

- Los 10 escenarios de cursor, la CLI `--cursor`/`--raw-cursor`, el corte binario fila a fila sin `_retreat_to_second`, `UT-SR-21`, `OL-43` y toda la suite pasan en verde sin crecimiento de archivos legacy.

## Bitácora de progreso

**Tabla: Bitácora de progreso de M08**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-09 | 1 | `cursor.py` creado (420 líneas; token, `q`, `seen`, corte por ancla, validadores de CLI y de `max_age`). |
| 2026-12-09 | 2 | `search.py` integra cursor, corte fila a fila y búsqueda binaria; `cli.py` registra `--cursor`/`--raw-cursor` y valida antes del home y tras `config.toml`. |
| 2026-12-09 | 3 | `UT-SR-32.01`–`.13` creados, `UT-SR-21` y `OL-43` actualizados; `suite` en 2308 pruebas con 15 fallos + 2 errores, de los que 16 son los de la línea base y uno (`UT-CW-06.01`) queda fuera del alcance de escritura. |
