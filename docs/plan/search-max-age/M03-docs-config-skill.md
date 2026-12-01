# M03 — Documentación, `config.example.toml`, skill y verificación documental

- **Spec:** `docs/changes/search-max-age.md` (contribuye sin completarla solo).
- **Ola / lote:** 3 / 1. **Rama de lote:** `feature/search-max-age-batch-1`. **Rama de milestone:** `feature/search-max-age-m03`, creada desde la punta de la rama de lote.
- **Commit base:** eb00f3b (punta de `feature/search-max-age-batch-1` al lanzar; incluye M01 y M02 integrados: `--since` obligatorio, `[search].max_age`, `E_TIME_OUT_OF_RANGE`, `E_UNBOUNDED_SCAN` retirado).
- **Baseline de la suite:** sobre la punta del lote `eb00f3b`: 2004 tests, failures=3, skipped=9 — los únicos fallos son los transitorios de MCP en `tests/test_mcp_server.py` (`test_ut_mcp_09_02`, `test_ut_mcp_13_01`, `test_ut_mcp_13_02`) que cierra M04 en esta misma ola; el resto está en verde. Detalle en `/tmp/mailquery-plan-logs/search-max-age/batch1-after-m02.log`.
- **Depende de:** M02 (incluye `[search].max_age` de M01 y la actualización de `DOC-25.01`/`DOC-25.02` en `tests/test_integration.py`). **Usado por:** ninguno.
- **ACs:** AC-128 (documentación de usuario, ejemplo de configuración, skill y ausencia de textos obsoletos).

## Objetivo

Documentar `--since` obligatorio, `[search].max_age` (default `"1y"`, `"none"` para desactivar), `E_TIME_OUT_OF_RANGE` y la recomendación de `3mo` en `docs/config.example.toml`, `README.md`, `README.es.md` y `skills/mailquery/SKILL.md`, retirar toda mención a `E_UNBOUNDED_SCAN` y añadir la verificación automática `DOC-26`.

## Alcance

- `docs/config.example.toml`: añadir `# max_age = "1y"` en `[search]` con rango `1d..100y` o `"none"` y comentario recomendando `--since 3mo` antes de preguntar al usuario (en inglés, según `CLAUDE.md`).
- `README.md` y `README.es.md` (contenido equivalente en ambos idiomas, según `CLAUDE.md`):
  - Documentar `--since` como obligatorio en `search` (y parámetro `since` obligatorio en MCP).
  - Documentar `[search].max_age` (default `"1y"`, rango `1d`–`100y`, `"none"` para desactivar, sin flag de anulación en CLI ni MCP).
  - Documentar `E_TIME_OUT_OF_RANGE` (exit 4) y retirar toda referencia a `E_UNBOUNDED_SCAN`.
  - Documentar la recomendación de empezar con `--since 3mo` y no superar los 3 meses sin consultar antes al usuario.
  - Asegurar que todos los ejemplos de `mailquery search` incluyan `--since` (p. ej. corregir `mailquery search --from proveedor --group-by from` y `mailquery search --unread --count`).
- `skills/mailquery/SKILL.md`:
  - Actualizar la tabla de comandos (`mailquery search --since TIME ...`) y todos los ejemplos de `search` (incluido `mailquery search --unread --count` → añadir `--since`).
  - Documentar `[search].max_age` (default `"1y"`), `E_TIME_OUT_OF_RANGE` y la regla operativa para el agente: empezar con `--since 3mo` y preguntar al usuario antes de buscar más atrás; nunca intentar saltar `[search].max_age`.
  - Retirar referencias a `E_UNBOUNDED_SCAN`.
- `tests/test_packaging.py`: añadir grupo `DOC-26` que compruebe todo lo anterior en `docs/config.example.toml`, `README.md`, `README.es.md` y `skills/mailquery/SKILL.md`.
- `tests/test_install_scripts.py`: verificar que las pruebas del ejemplo de configuración siguen pasando con `max_age = "1y"`.

## Fuera de alcance

- `src/mailquery/*`, `docs/prd/*`, `docs/changes/search-max-age.md` y `docs/tests/*` (no pertenecen a este milestone).

## Alcance de escritura

- `docs/config.example.toml`
- `README.md`
- `README.es.md`
- `skills/mailquery/SKILL.md`
- `docs/INTERFACES.md` (solo la línea ~1256: `SearchConfig` pasa a `SearchConfig(default_limit, max_scan, max_age, max_age_seconds)`; decisión del orquestador en `DECISIONS.md`)
- `tests/test_packaging.py`
- `tests/test_install_scripts.py`
- `docs/plan/search-max-age/M03-docs-config-skill.md`
- `docs/plan/search-max-age/evidence/M03.md`
- `docs/plan/search-max-age/work/M03-handoff.md`
- `docs/plan/search-max-age/work/M03-proposals.md`

## Especificación

Rangos de `docs/changes/search-max-age.md` en el commit `1651653`:

- `### Requerimientos` (`RF-96`, punto "Recomendación de 3 meses en documentación y ayuda", línea 56)
- `### Configuración (\`[search].max_age\`)` (líneas 61–67)
- `## Criterios de aceptación` (`AC-128`, línea 110)

## Puntos de entrada en el código

- `docs/config.example.toml`: bloque `[search]` (líneas 34–36).
- `README.md` y `README.es.md`: secciones `mailquery search`, configuración `[search]`, errores y ejemplos.
- `skills/mailquery/SKILL.md`: tabla de comandos (línea 92), ejemplos de `search` (líneas 263–268).
- `tests/test_packaging.py`: último grupo `DOC-16` (línea 395).

## Refactors previos

Ninguno.

## Decisiones aplicables

- Recomendación de `3mo` en documentación (`README.md`, `README.es.md`, `docs/config.example.toml`, `skills/mailquery/SKILL.md`); tope duro configurable en `[search].max_age` con default `"1y"` y `"none"` para desactivar.

## Fases

**Tabla: Fases de M03**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `docs/config.example.toml`, `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` | 🟢 |
| 2 | Añadir `DOC-26` en `tests/test_packaging.py` y verificar `tests/test_install_scripts.py` | 🟢 |
| 3 | Correr gates locales y escribir propuestas/evidencia | 🟢 |

## Tests

- **Nuevo grupo `DOC-26` (`tests/test_packaging.py`, cubre AC-128):**
  - `DOC-26.01`: `docs/config.example.toml` declara `max_age = "1y"` en `[search]`, documenta `"none"` y `3mo`, y pasa `load_config()` al descomentar `[search]`.
  - `DOC-26.02`: `README.md` y `README.es.md` documentan `--since` obligatorio, `[search].max_age`, `E_TIME_OUT_OF_RANGE`, la recomendación de `3mo`, y no contienen `E_UNBOUNDED_SCAN`.
  - `DOC-26.03`: `skills/mailquery/SKILL.md` documenta `--since` obligatorio, `[search].max_age`, `E_TIME_OUT_OF_RANGE`, la recomendación de preguntar al usuario antes de pasar de `3mo`, y no contiene `E_UNBOUNDED_SCAN`.
  - `DOC-26.04`: todos los ejemplos de `mailquery search ` en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` incluyen `--since`.
  - `DOC-26.05`: ninguna tabla añadida o modificada carece de título (`**Table: ...**` / `**Tabla: ...**`).
- **Comando del grupo (con `PYTHON="$(git rev-parse --git-common-dir)/../.venv/bin/python"`):** `"$PYTHON" -B -m unittest discover -s tests -t . -v -k doc_26`

## Documentación

`docs/config.example.toml`, `README.md`, `README.es.md` y `skills/mailquery/SKILL.md`.

## Actualizaciones de spec propuestas

Proponer en `work/M03-proposals.md`:

- Pasar a `actualizado` en `docs/changes/search-max-age.md` ("Documentos consumidores"): `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/config.example.toml`.
- Añadir `DOC-26` en `docs/tests/docs-packaging.md` y en `docs/tests/acceptance-matrix.md` (AC-128).

## Gates

Con `PYTHON="$(git rev-parse --git-common-dir)/../.venv/bin/python"` (ver `RULES.md`):

- `"$PYTHON" -B -m unittest discover -s tests -t . -v -k doc_26`
- `"$PYTHON" -B -m unittest discover -s tests -t . -v -k test_install_scripts`
- Suite completa redirigida a `/tmp/mailquery-plan-logs/search-max-age/m03-suite.log`: cero fallos nuevos salvo, mientras `M04` no esté integrado en el lote, los fallos transitorios esperados en `tests/test_mcp_server.py` y el caso MCP de `tests/test_smoke.py` (que cierra `M04` en Ola 3).
- `git diff --check feature/search-max-age-batch-1...HEAD`

## Datos brutos de evidencia

Los indicados en la sección "Evidencia bruta" de `RULES.md`.

## Definition of Done

- Los 4 documentos de usuario reflejan `--since` obligatorio, `[search].max_age`, `E_TIME_OUT_OF_RANGE` y la recomendación de `3mo`, sin `E_UNBOUNDED_SCAN` ni ejemplos de `search` sin `--since`.
- `DOC-26` y `test_install_scripts` en verde; suite completa en verde (salvo, mientras `M04` no esté integrado en el lote, los fallos transitorios esperados de MCP que cierra `M04`); `git diff --check` limpio.

## Registro de progreso

**Tabla: Registro de progreso de M03**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-01 | 1–2 | Commit base `eb00f3b` y baseline (2004 tests, failures=3=MCP transitorios, skipped=9) registrados. Actualizados `docs/config.example.toml`, `README.md`, `README.es.md`, `SKILL.md` e `INTERFACES.md:1256`; grupos `DOC-26` (5 casos, verde) y `test_install_scripts` (26, verde) en solitario. |
| 2026-12-01 | 3 | Suite completa sobre `ea8a827`: 2009 tests (2004 + 5 DOC-26), failures=3 (solo los MCP transitorios `test_ut_mcp_09_02`, `test_ut_mcp_13_01`, `test_ut_mcp_13_02`), skipped=9; `git diff --check` limpio; propuestas, evidencia y nota commiteadas. |
