# M01 — Configuración `[search].max_age`

- **Spec:** `docs/changes/search-max-age.md` (contribuye sin completarla solo).
- **Ola / lote:** 1 / 1. **Rama de lote:** `feature/search-max-age-batch-1`. **Rama de milestone:** `feature/search-max-age-m01`, creada desde la punta de la rama de lote.
- **Commit base:** `06558c9` (punta de `feature/search-max-age-batch-1` al lanzar; la rama `feature/search-max-age-m01` se creó desde ella).
- **Baseline de la suite:** 1990 tests, OK (skipped=8), exit 0, sobre `develop` e8734c8 (estado de código idéntico a la punta del lote; 06558c9 solo añade docs de plan).
- **Depende de:** ninguno. **Usado por:** M02.
- **ACs:** AC-126 (validación de `[search].max_age` en `config.toml`; la comprobación en comandos de datos y en `doctor` se verifica en M02).

## Objetivo

Añadir la propiedad `[search].max_age` (default `"1y"`, rango `1d`–`100y` o `"none"`) a `src/mailquery/config.py` con su cobertura unitaria `UT-CFG-08`.

## Alcance

- Añadir `DEFAULT_SEARCH_MAX_AGE = "1y"`, `DEFAULT_SEARCH_MAX_AGE_SECONDS = 365 * 86400`, límites `MIN_SEARCH_MAX_AGE_SECONDS = 86400` (`1d`) y `MAX_SEARCH_MAX_AGE_SECONDS = 100 * 365 * 86400` (`100y`), y los campos `max_age: str` y `max_age_seconds: int | None` en `SearchConfig`.
- Implementar `_parse_max_age()` en `src/mailquery/config.py`: acepta `"none"` (case-insensitive, `max_age_seconds = None`) o `<N>(d|w|mo|y)` (case-insensitive, `N >= 1`, `w=7d`, `mo=30d`, `y=365d`) en `[1d, 100y]`; cualquier otro tipo, formato, unidad o valor fuera de rango lanza `E_CONFIG_INVALID` (exit 2) con el formato y rango válidos en `hint`.
- Actualizar `_parse_search()` en `src/mailquery/config.py` para aceptar `max_age` junto a `default_limit` y `max_scan`, y actualizar la lista de claves admitidas en `_unknown_key`.
- Añadir el grupo `UT-CFG-08` en `tests/test_config.py`.
- Actualizar las dos llamadas a `cli.main(["search"], ...)` en `tests/test_config.py` (líneas 1407 y 1550) para pasar `["search", "--since", "7d"]`, evitando que fallen al hacerse `--since` obligatorio en M02.

## Fuera de alcance

- Añadir `E_TIME_OUT_OF_RANGE` y retirar `E_UNBOUNDED_SCAN` en `src/mailquery/errors.py`, hacer `--since` obligatorio, validar `max_age` en `search` y probar comandos de datos y `doctor` (M02).
- Actualizar `docs/config.example.toml`, READMEs y `SKILL.md` (M03).
- Actualizar `mcp_server.py` (M04).

## Alcance de escritura

- `src/mailquery/config.py`
- `tests/test_config.py`
- `docs/plan/search-max-age/M01-config-max-age.md`
- `docs/plan/search-max-age/evidence/M01.md`
- `docs/plan/search-max-age/work/M01-handoff.md`
- `docs/plan/search-max-age/work/M01-proposals.md`

## Especificación

Rangos de `docs/changes/search-max-age.md` en el commit `1651653`:

- `### Requerimientos` (`RF-96`, líneas 40–59)
- `### Configuración (\`[search].max_age\`)` (líneas 61–67)
- `## Criterios de aceptación` (`AC-126`, línea 106)

## Puntos de entrada en el código

En el commit `1651653` (si la línea se movió, localizar por nombre):

- `src/mailquery/config.py`: `SearchConfig` (línea 133), `_parse_search` (línea 476).
- `tests/test_config.py`: grupo `UT-CFG-07` al final del archivo.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03.** `SearchConfig` expone `max_age: str = "1y"` y `max_age_seconds: int | None` (`365 * 86400` por defecto; `None` cuando `"none"`), siguiendo el patrón de `NewConfig.lookback` y `NewConfig.lookback_seconds`.

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Añadir `SearchConfig.max_age`, `SearchConfig.max_age_seconds` y `_parse_max_age` en `src/mailquery/config.py` | 🟢 |
| 2 | Añadir tests `UT-CFG-08` en `tests/test_config.py` | 🟢 |
| 3 | Correr gates locales, cobertura y escribir propuestas/evidencia | 🟢 |

## Tests

- **Nuevo grupo `UT-CFG-08` (`tests/test_config.py`, cubre AC-126 y `RF-96`):**
  - `UT-CFG-08.01`: ausencia de `config.toml` o de `[search].max_age` ⇒ `max_age == "1y"`, `max_age_seconds == 365 * 86400`.
  - `UT-CFG-08.02`: unidades válidas (`1d`, `2w`, `3mo`, `1y`, `100y`, mayúsculas `3MO`) ⇒ segundos exactos (`d=86400`, `w=7d`, `mo=30d`, `y=365d`).
  - `UT-CFG-08.03`: `"none"` y `"NONE"` ⇒ `max_age_seconds is None`.
  - `UT-CFG-08.04`: valores inválidos (`"0d"`, `"10min"`, `"2h"`, `"101y"`, `""`, `"abc"`, `90`, `false`) ⇒ `E_CONFIG_INVALID` (exit 2) con formato y rango en `hint`.
  - `UT-CFG-08.05`: clave desconocida en `[search]` ⇒ `E_CONFIG_INVALID` nombrando `max_age` en el `hint`.
- **Comando del grupo (con `PYTHON="$(git rev-parse --git-common-dir)/../.venv/bin/python"`):** `"$PYTHON" -B -m unittest discover -s tests -t . -v -k ut_cfg_08`

## Documentación

Ninguna (la cubre M03).

## Actualizaciones de spec propuestas

Proponer en `work/M01-proposals.md`:

- Avance de `RC-12` (`[search].max_age` implementado).
- Entrada del grupo `UT-CFG-08` en `docs/tests/cli-config.md` y en `docs/tests/acceptance-matrix.md` (AC-126).

## Gates

Con `PYTHON="$(git rev-parse --git-common-dir)/../.venv/bin/python"` (ver `RULES.md`):

- `"$PYTHON" -B -m unittest discover -s tests -t . -v -k ut_cfg_08`
- Suite completa redirigida a `/tmp/mailquery-plan-logs/search-max-age/m01-suite.log`.
- Cobertura en `src/mailquery/config.py`.
- `git diff --check feature/search-max-age-batch-1...HEAD`

## Datos brutos de evidencia

Los indicados en la sección "Evidencia bruta" de `RULES.md`.

## Definition of Done

- `SearchConfig.max_age` y `SearchConfig.max_age_seconds` implementados con default `"1y"`, soporte `1d`–`100y` y `"none"`, y validación estricta `E_CONFIG_INVALID`.
- `UT-CFG-08` en verde en solitario y suite completa en verde sin nuevos fallos.
- Cobertura de `src/mailquery/config.py` ≥ 85 %, `git diff --check` limpio, propuestas y handoff commiteados.

## Registro de progreso

**Tabla: Registro de progreso de M01**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-01 | 1–2 | Commit base `06558c9` y baseline (1990 OK, skipped=8, exit 0 sobre `develop` e8734c8) registrados. Implementados `SearchConfig.max_age`/`max_age_seconds` y `_parse_max_age` con `"none"` y duraciones 1d–100y; `_parse_search` acepta `max_age`; grupo UT-CFG-08 (5 casos) verde en solitario; llamadas `cli.main(["search"])` actualizadas a `--since 7d`. |
| 2026-12-01 | 3 | Gates verdes: suite completa 1995 tests OK exit 0 (skipped=8 confirmado; una ejecución dio 9 por un skip de ventana temporal en smoke, véase evidencia); cobertura de `src/mailquery/config.py` 97.5 % (≥ 85 %); `git diff --check` limpio y diff limitado al alcance. Evidencia, propuestas y handoff commiteados. |
