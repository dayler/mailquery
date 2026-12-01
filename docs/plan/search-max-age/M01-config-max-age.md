# M01 — Configuración `[search].max_age` y error `E_TIME_OUT_OF_RANGE`

- **Spec:** `docs/changes/search-max-age.md` (contribuye sin completarla solo).
- **Ola / lote:** 1 / 1. **Rama de lote:** `feature/search-max-age-batch-1`. **Rama de milestone:** `feature/search-max-age-m01`, creada desde la punta de la rama de lote.
- **Commit base:** (inyectado por el orquestador al lanzar; cópialo aquí en tu primer commit). **Baseline de la suite:** (inyectado por el orquestador al lanzar, con fallos y skips conocidos; cópialo aquí).
- **Depende de:** ninguno. **Usado por:** M02, M03.
- **ACs:** AC-126 (validación de `[search].max_age` en `config.toml`; `doctor` se verifica en M02).

## Objetivo

Añadir la propiedad `[search].max_age` (default `"1y"`, rango `1d`–`100y` o `"none"`) a `config.py` y sustituir `E_UNBOUNDED_SCAN` por `E_TIME_OUT_OF_RANGE` (exit 4) en `errors.py`.

## Alcance

- Añadir `DEFAULT_SEARCH_MAX_AGE = "1y"`, `DEFAULT_SEARCH_MAX_AGE_SECONDS = 365 * 86400`, límites `MIN_SEARCH_MAX_AGE_SECONDS = 86400` (`1d`) y `MAX_SEARCH_MAX_AGE_SECONDS = 100 * 365 * 86400` (`100y`), y los campos `max_age: str` y `max_age_seconds: int | None` en `SearchConfig`.
- Implementar `_parse_max_age()` en `src/mailquery/config.py`: acepta `"none"` (case-insensitive, `max_age_seconds = None`) o `<N>(d|w|mo|y)` (case-insensitive, `N >= 1`, `w=7d`, `mo=30d`, `y=365d`) en `[1d, 100y]`; cualquier otro tipo, formato, unidad o valor fuera de rango lanza `E_CONFIG_INVALID` (exit 2) con el formato y rango válidos en `hint`.
- Actualizar `_parse_search()` en `src/mailquery/config.py` para aceptar `max_age` junto a `default_limit` y `max_scan`, y actualizar la lista de claves admitidas en `_unknown_key`.
- En `src/mailquery/errors.py`, añadir `"E_TIME_OUT_OF_RANGE"` en `_EXIT_ERRORS[4]`. (Mantener temporalmente `"E_UNBOUNDED_SCAN"` solo si algún test existente falla antes de M02, o verificar si `test_cli.py` lo comprueba; ver Nota en Alcance de tests: en `M01` se **añade** `"E_TIME_OUT_OF_RANGE"` a `_EXIT_ERRORS[4]` y `M02` retira `"E_UNBOUNDED_SCAN"` cuando actualiza `search.py` y los tests de `E_UNBOUNDED_SCAN` para mantener la suite verde tras M01).
- Añadir el grupo `UT-CFG-08` en `tests/test_config.py`.

## Fuera de alcance

- Hacer `--since` obligatorio, validar `max_age` en `search`, retirar `E_UNBOUNDED_SCAN` y probar `doctor` (M02).
- Actualizar `docs/config.example.toml`, READMEs y `SKILL.md` (M03).
- Actualizar `mcp_server.py` (M04).

## Alcance de escritura

- `src/mailquery/config.py`
- `src/mailquery/errors.py`
- `tests/test_config.py`
- `docs/plan/search-max-age/M01-config-max-age.md`
- `docs/plan/search-max-age/work/M01-handoff.md`
- `docs/plan/search-max-age/work/M01-proposals.md`

## Especificación

Rangos de `docs/changes/search-max-age.md` (commit de referencia al cerrar Fase 0):

- `### Requerimientos` (`RF-96`, líneas 40–60)
- `### Configuración (\`[search].max_age\`)` (líneas 62–68)
- `## Criterios de aceptación` (`AC-126`, línea 107)

## Puntos de entrada en el código

En el commit `c1aeb78` (si la línea se movió, localizar por nombre):

- `src/mailquery/config.py`: `SearchConfig` (línea 133), `_parse_search` (línea 476).
- `src/mailquery/errors.py`: `_EXIT_ERRORS` (línea 16).
- `tests/test_config.py`: grupo `UT-CFG-07` al final del archivo.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03.** `SearchConfig` expone `max_age: str = "1y"` y `max_age_seconds: int | None` (`365 * 86400` por defecto; `None` cuando `"none"`), siguiendo el patrón de `NewConfig.lookback` y `NewConfig.lookback_seconds`.

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Añadir `E_TIME_OUT_OF_RANGE` en `errors.py` y `SearchConfig.max_age` / `_parse_max_age` en `config.py` | ⚪ |
| 2 | Añadir tests `UT-CFG-08` en `tests/test_config.py` y verificar exit code 4 de `E_TIME_OUT_OF_RANGE` | ⚪ |
| 3 | Correr gates locales, cobertura y escribir propuestas/evidencia | ⚪ |

## Tests

- **Nuevo grupo `UT-CFG-08` (`tests/test_config.py`, cubre AC-126 y `RF-96`):**
  - `UT-CFG-08.01`: ausencia de `config.toml` o de `[search].max_age` ⇒ `max_age == "1y"`, `max_age_seconds == 365 * 86400`.
  - `UT-CFG-08.02`: unidades válidas (`1d`, `2w`, `3mo`, `1y`, `100y`, mayúsculas `3MO`) ⇒ segundos exactos (`d=86400`, `w=7d`, `mo=30d`, `y=365d`).
  - `UT-CFG-08.03`: `"none"` y `"NONE"` ⇒ `max_age_seconds is None`.
  - `UT-CFG-08.04`: valores inválidos (`"0d"`, `"10min"`, `"2h"`, `"101y"`, `""`, `"abc"`, `90`, `false`) ⇒ `E_CONFIG_INVALID` (exit 2) con formato y rango en `hint`.
  - `UT-CFG-08.05`: clave desconocida en `[search]` ⇒ `E_CONFIG_INVALID` nombrando `max_age` en el `hint`.
  - `UT-CFG-08.06`: `exit_code_for("E_TIME_OUT_OF_RANGE") == 4`.
- **Comando del grupo:** `python3 -B -m unittest discover -s tests -t . -v -k ut_cfg_08`

## Documentación

Ninguna (la cubre M03).

## Actualizaciones de spec propuestas

Proponer en `work/M01-proposals.md`:

- Avance parcial de `RC-09` (añadido `E_TIME_OUT_OF_RANGE`) y `RC-12` (`[search].max_age` implementado).
- Entrada del grupo `UT-CFG-08` en `docs/tests/cli-config.md` y en `docs/tests/acceptance-matrix.md` (AC-126).

## Gates

- `python3 -B -m unittest discover -s tests -t . -v -k ut_cfg_08`
- Suite completa redirigida a `/tmp/mailquery-plan-logs/search-max-age/m01-suite.log` (ver `RULES.md`).
- Cobertura en `src/mailquery/config.py,src/mailquery/errors.py`.
- `git diff --check feature/search-max-age-batch-1...HEAD`

## Datos brutos de evidencia

Los indicados en la sección "Evidencia bruta" de `RULES.md`.

## Definition of Done

- `SearchConfig.max_age` y `SearchConfig.max_age_seconds` implementados con default `"1y"`, soporte `1d`–`100y` y `"none"`, y validación estricta `E_CONFIG_INVALID`.
- `E_TIME_OUT_OF_RANGE` mapeado a exit 4 en `errors.py`.
- `UT-CFG-08` en verde en solitario y suite completa en verde sin nuevos fallos.
- Cobertura de módulos tocados ≥ 85 %, `git diff --check` limpio, propuestas y handoff commiteados.

## Registro de progreso

**Tabla: Registro de progreso de M01**

| Fecha | Fase | Nota |
|---|---|---|
