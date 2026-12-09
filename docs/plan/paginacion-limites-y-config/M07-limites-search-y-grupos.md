# M07 — Límites de `search` (`500`/`200`) y `GROUP_MAX_GROUPS = 100`

- **Especificación:** `docs/changes/paginacion-limites-y-config.md` (completa `AC-173`, `AC-174`).
- **Ola / lote:** 5 / 2 (en paralelo con M06). **Rama de lote:** `feature/paginacion-limites-y-config-batch-2`. **Rama de milestone:** `feature/paginacion-limites-y-config-m07`, creada desde el tip del lote.
- **Commit base:** `0299e6f35cd2044867cf1f8bc17e6ad0bc0d33d8`. **Línea base de suite:** `Ran 2277 tests in 140.493s — FAILED (failures=14, errors=2, skipped=11)`.
- **Depende de:** M05. **Usado por:** M08.
- **ACs:** AC-173 (`search --limit` 500 metadatos / 200 cuerpo, `--text ""` mantiene 500, `default_limit` 1..200), AC-174 (`GROUP_MAX_GROUPS = 100`, 101 truncado, `--limit 0..50` sin cambio).

## Objetivo

Elevar el límite de `search --limit` a `500` para búsquedas solo de metadatos (conservando `200` cuando hay términos efectivos en `--text`/`--text-any` o campos `snippet`/`body`/`all` en `--fields`), mover la comprobación de `--limit` a la validación previa de CLI, y subir `GROUP_MAX_GROUPS` de `50` a `100` sin aumentar las líneas de los archivos legacy `search.py`, `cli.py`, `test_cli.py` ni `test_group_count.py`.

## Alcance

- En `src/mailquery/search.py` (sin crecer sobre `3.373`):
  - Definir `SEARCH_MAX_LIMIT_METADATA = 500` y `SEARCH_MAX_LIMIT_BODY = 200` (conservar alias/constante `SEARCH_MAX_LIMIT` solo si lo importan módulos existentes o actualizar puntos internos manteniendo compatibilidad).
  - Calcular el tope máximo efectivo en función de si existe algún término efectivo en `text`/`text_any` (usando `_filter_terms`) o si `fields` contiene `snippet`, `body` o `all`; aplicar `500` o `200` también en `run_search`.
  - Cambiar `GROUP_MAX_GROUPS = 100` (manteniendo `GROUP_MAX_LIMIT = 50` intacto).
- En `src/mailquery/cli_validation.py` (`<= 800`) y `src/mailquery/cli.py` (sin crecer sobre `3.290`):
  - Validar `--limit` de `search` en la validación previa (antes de crear `~/.mailquery`, leer `config.toml` o abrir el store), distinguiendo máximo `500` (metadatos, incluidos `--text ""` / `--text-any "   "` sin términos efectivos) frente a `200` (escaneo/lectura de cuerpo), devolviendo `E_USAGE` (exit 2) con `message = f"invalid --limit value: {value!r} (max {maximum})"` y `hint = f"valid range: 1..{maximum}"` (`cli.py:2213-2217`) indicando el máximo efectivo (`500` o `200`) en ambos campos conforme a `RF-109`. No tocar `_search_hint` (`search.py:3331-3334`) en M07 para no romper `tests/test_search.py:596, 2837, 3278` (se sustituye completo en M08).
  - Actualizar obligatoriamente `src/mailquery/cli.py` L519 (`help` de `--limit` en `search`) para documentar ambos límites (`500` en metadatos / `200` con cuerpo) sin el literal obsoleto `"max 200"`.
  - Verificar que `commands.search.default_limit` conserva el rango `1..200`.
- Actualizar `tests/test_group_count.py` (sin crecer sobre `1.830`, ajustando `UT-GRP-04`, `UT-GRP-11.06` L1458–L1474 y `UT-GRP-13` de `50` a `100` grupos; sin tocar `DOC-11.01`, que cambia junto con `cli_help.py` en M10).
- Actualizar `UT-MD-08.04` en `tests/test_multidriver.py` (`L1148–L1170`: pasar de `51` a `101` hilos y afirmar `len(payload["groups"]) == 100` (`GROUP_MAX_GROUPS`), sin crecer sobre `1.596`).
- Actualizar `LimitValidationTests.test_search_limit_out_of_range` en `tests/test_cli.py` (L573–L583, ajustado al nuevo máximo `500` en búsqueda solo de metadatos, verificando `(max 500)` en `message` y `"1..500"` en `hint`, sin crecer sobre `4.567`).
- Crear `tests/test_search_limits.py` (`UT-SR-31` y `UT-GRP-14`).

## Fuera de alcance

- `--cursor`, `next_cursor` y retirada de `_retreat_to_second` (M08).
- Ayuda ampliada en `src/mailquery/cli_help.py` (`Notes` de `search --help`, `at most 100 groups`) y `DOC-11.01` (`test_group_count.py:1523`) — pertenecen a M10.

## Alcance de escritura

- `src/mailquery/search.py` (sin crecer sobre `3.373`)
- `src/mailquery/cli.py` (sin crecer sobre `3.290`)
- `src/mailquery/cli_validation.py` (`<= 800`)
- `tests/test_group_count.py` (sin crecer sobre `1.830`, `UT-GRP-04`, `UT-GRP-11.06`, `UT-GRP-13`)
- `tests/test_multidriver.py` (sin crecer sobre `1.596`, solo `UT-MD-08.04` L1148–L1170)
- `tests/test_cli.py` (sin crecer sobre `4.567`, solo `LimitValidationTests.test_search_limit_out_of_range`)
- `tests/test_search_limits.py` (nuevo, `<= 1.050`)
- `docs/plan/paginacion-limites-y-config/M07-limites-search-y-grupos.md`
- `docs/plan/paginacion-limites-y-config/evidence/M07.md`
- `docs/plan/paginacion-limites-y-config/work/M07-handoff.md`
- `docs/plan/paginacion-limites-y-config/work/M07-proposals.md`

## Especificación

Rangos de `docs/changes/paginacion-limites-y-config.md`:

- Bloque 2 (`SEARCH_MAX_LIMIT` y `GROUP_MAX_GROUPS`): L68–L76
- Requerimiento `RF-109`: L139–L151
- Criterios `AC-173` y `AC-174`: L204–L207

## Puntos de entrada en el código

- `src/mailquery/search.py`: `SEARCH_MAX_LIMIT` (L62), `NEW_MAX_LIMIT` (L63), `GROUP_MAX_GROUPS` (L71), `GROUP_MAX_LIMIT` (L75), `run_search` (L571+).
- `src/mailquery/cli.py`: `--limit` (L519), `_execute` (L1725), `_build_filters` (L2171), `_validate_limit` (L2209).
- `src/mailquery/search_filters.py`: `_filter_terms` (L49–L72).
- `tests/test_group_count.py`: `UT-GRP-04` (L785–L815), `UT-GRP-11.06` (L1458–L1474), `UT-GRP-13` (L1700–L1810).
- `tests/test_multidriver.py`: `test_ut_md_08_04_limit_and_group_cap` (L1148–L1170).
- `tests/test_cli.py`: `LimitValidationTests.test_search_limit_out_of_range` (L573–L583).

## Refactors previos

Ninguno (alcance de 7 archivos justificado en `D-05` por el acoplamiento entre validación previa CLI, constantes de `search.py` y los tests de límite/tope de grupos en `test_group_count.py`, `test_multidriver.py` y `test_cli.py`).

## Decisiones aplicables

- **D-05:** 7 archivos autorizados para M07; actualización obligatoria de `cli.py:519`; `_search_hint` queda para M08.
- **D-08:** `search.py`, `cli.py`, `test_cli.py`, `test_group_count.py` y `test_multidriver.py` no pueden crecer sobre su línea base.

## Fases

**Tabla: Fases de M07**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Implementar topes `500`/`200` y `GROUP_MAX_GROUPS = 100` en `search.py`, `cli_validation.py` y `cli.py` (incluida L519) | ✅ |
| 2 | Actualizar `tests/test_group_count.py` (`UT-GRP-04`, `UT-GRP-11.06`, `UT-GRP-13`), `tests/test_multidriver.py` (`UT-MD-08.04`) y `tests/test_cli.py` (`L573–L583`), y crear `tests/test_search_limits.py` | ✅ |
| 3 | Correr compuerta (`one`, `suite`, `cov`, `verify-milestone.py`), redactar evidencia y propuestas | ✅ |

## Pruebas

- Nuevo archivo `tests/test_search_limits.py` con dos grupos nuevos:
  - `UT-SR-31` (`Requisitos: RF-109, AC-173`):
    - `.01` (B): `search` solo metadatos con `--limit 500` ⇒ exit `0` y devuelve hasta 500 filas.
    - `.02` (B): `search` solo metadatos con `--limit 501` ⇒ `E_USAGE` (exit 2) en validación previa sin crear `~/.mailquery` ni abrir el store, nombrando `500` en `message` (`(max 500)`) y `hint` (`1..500`).
    - `.03` (B): `--text foo --limit 200` y `--text foo --limit 201` ⇒ 200 OK, 201 `E_USAGE` nombrando `200` en `message` (`(max 200)`) y `hint` (`1..200`).
    - `.04` (B): `--text-any a,b --limit 201` ⇒ `E_USAGE` nombrando `200` en `message` y `hint`.
    - `.05` (B): `--fields snippet`, `--fields body` y `--fields all` con `--limit 200` ⇒ exit `0`, y con `--limit 201` ⇒ `E_USAGE` nombrando `200` en `message` y `hint`.
    - `.06` (B): `--text ""` / `--text-any "   "` / `--text "\u200b"` (sin términos efectivos) con `--limit 500` ⇒ permitido (`500`).
    - `.07` (N): `commands.search.default_limit = 201` en `config.toml` sigue rechazándose con `E_CONFIG_INVALID` (`1..200`).
  - `UT-GRP-14` (`Requisitos: RF-109, AC-174`):
    - `.01` (B): 100 grupos distintos en `--group-by from` ⇒ todos entregados, `truncated: false`.
    - `.02` (B): 101 grupos distintos ⇒ entrega 100, `truncated: true`, `W_RESULTS_TRUNCATED: 1 more group(s); refine the filters`.
    - `.03` (B): `--group-by from --limit 50` (máximo por grupo) OK; `--limit 51` ⇒ `E_USAGE` (sin cambio).
    - `.04` (B): 101 grupos + `--max-bytes` pequeño cuenta todos los grupos omitidos en `W_RESULTS_TRUNCATED`.
- Actualizar `tests/test_group_count.py` (`UT-GRP-04`, `UT-GRP-11.06`, `UT-GRP-13`), `tests/test_multidriver.py` (`UT-MD-08.04`) y `tests/test_cli.py` (`LimitValidationTests.test_search_limit_out_of_range`).
- Comandos: `python3 scripts/run-test.py one tests/test_search_limits.py`, `python3 scripts/run-test.py one tests/test_group_count.py`, `python3 scripts/run-test.py one discover -s tests -t . -k ut_md_08_04`, `python3 scripts/run-test.py one discover -s tests -t . -k LimitValidationTests`.

## Documentación

Ayuda breve de `--limit` en `src/mailquery/cli.py:519` (la documentación ampliada en `cli_help.py` va en M10).

## Actualizaciones de especificación

Proponer en `work/M07-proposals.md`: definiciones finales de `UT-SR-31` (`docs/tests/search.md`) y `UT-GRP-14` + actualización de `UT-GRP-04`/`11.06`/`13` (`docs/tests/groups.md`), actualización de `UT-MD-08.04` (`docs/tests/plugin-runtime.md:175`), actualización de `LimitValidationTests` (`docs/tests/cli-config.md`), retiro de `[pendiente]` en `docs/tests/TEST-CATALOG.md`, y `docs/tests/acceptance-matrix.md`.

## Compuertas

- `python3 scripts/run-test.py one tests/test_search_limits.py`
- `python3 scripts/run-test.py one tests/test_group_count.py`
- `python3 scripts/run-test.py one discover -s tests -t . -k ut_md_08_04`
- `python3 scripts/run-test.py one discover -s tests -t . -k LimitValidationTests`
- `python3 scripts/run-test.py suite /tmp/mailquery-plan-paginacion-limites-y-config-logs/m07-suite.log`
- `python3 scripts/run-test.py cov /tmp/mailquery-plan-paginacion-limites-y-config-logs/m07-cov.log --include=src/mailquery/search.py,src/mailquery/cli_validation.py,src/mailquery/cli.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La de `RULES.md`, incluyendo conteo de líneas de `search.py` (<= 3373), `cli.py` (<= 3290), `test_cli.py` (<= 4567) y `test_group_count.py` (<= 1830).

## Definición de hecho

- Límites `500`/`200` y `100` grupos implementados, validados antes de tocar el store, con todos los tests y la suite completa en verde.

## Bitácora de progreso

**Tabla: Bitácora de progreso de M07**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-09 | 1–2 | Topes `500`/`200`, `GROUP_MAX_GROUPS = 100`, validación previa, tests actualizados y `test_search_limits.py` en verde |
| 2026-12-09 | 3 | `suite` con los 16 fallos conocidos; `cov` 92.7%/94.2%/100%; `verify-milestone.py` PASS |
