# M04 — Documentación (`README.md`, `README.es.md`, `SKILL.md`) y verificación documental

- **Spec:** `docs/changes/search-matches.md` (completa la implementación de la unidad junto con M01–M03).
- **Ola / lote:** 3 / 1. **Rama del lote:** `feature/search-matches-batch-1`. **Rama del milestone:** `feature/search-matches-m04`, creada desde el tip de la rama del lote.
- **Commit base:** `a8addfb` (tip de `feature/search-matches-batch-1`). **Línea base de la suite:** 2086 tests, OK (skipped=8), exit 0, log `/tmp/mailquery-plan-logs/search-matches/m02-cov.log`; sin fallos conocidos (el conteo de saltos SMOKE puede variar ±1).
- **Depende de:** M02 (`--matches` y ayuda de `search --help` implementados). **Usado por:** ninguno (corre en paralelo con M03).
- **ACs:** AC-139 (`search --help`, `README.md`, `README.es.md` y `skills/mailquery/SKILL.md`).

## Objetivo

Documentar `--matches` (y `matches` en MCP) en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` con paridad inglés/español, eliminar cualquier texto obsoleto de CL-06 y añadir el grupo de verificación documental `DOC-28` en `tests/test_packaging.py`.

## Alcance

- **`README.md` y `README.es.md` (contenido equivalente en inglés y español):**
  - En la sección de `mailquery search`: documentar la bandera `--matches`, sus requisitos (`--text`, incompatible con `--count`, no es valor de `--fields` ni lo incluye `--fields all`), la clave `matches[]` (`pattern`, `in`, `text`, `hits`), el ejemplo de salida JSON de la spec, su interacción con `--keep-quoted`, `--group-by`, `--max-bytes`, `--strip-links` y `[content].url_display` (incluyendo `W_HIDDEN_CONTENT` y señales A5), y la pauta de usarlo con `--text` para ver por qué coincidió cada correo en la misma llamada en lugar de ejecutar `show` por fila o repetir búsquedas de cuerpo.
  - En la sección de presentación de contenido (`[content]`) y MCP: reflejar que `[content].url_display` / `--strip-links` aplican también a `matches[].text` y que la herramienta MCP `search` expone el parámetro booleano `matches`.
  - Verificar y corregir cualquier afirmación obsoleta de que `snippet` es la única vista previa de cuerpo en `search` (CL-06).
- **`skills/mailquery/SKILL.md`:**
  - Documentar `--matches` (`matches` en MCP) en `## Commands`, `## Search strategy` y `## Examples`, explicando que con `--text` se debe usar `--matches` para ver por qué coincidió cada correo en la misma llamada en lugar de abrir cada mensaje con `show` o repetir `search --text`.
  - Incluir `matches[].text` en la regla de contenido no confiable si corresponde.
- **`tests/test_packaging.py` (738 líneas totales actuales, muy por debajo del tope de 1.050):** añadir el grupo `DOC-28`.

## Fuera de alcance

- Cambios en `src/mailquery/` (M01–M02).
- Cambios en `docs/prd/**`, `docs/tests/**` y `docs/changes/search-matches.md` (documentos compartidos del orquestador; se proponen en `work/M04-proposals.md`).

## Ámbito de escritura

- `README.md`
- `README.es.md`
- `skills/mailquery/SKILL.md`
- `tests/test_packaging.py` (≤ 1.050 líneas)
- `docs/plan/search-matches/M04-docs-matches.md`
- `docs/plan/search-matches/evidence/M04.md`
- `docs/plan/search-matches/work/M04-handoff.md`
- `docs/plan/search-matches/work/M04-proposals.md`

## Especificación

Rangos de `docs/changes/search-matches.md` en commit `527b0e1`:

- `### Contrato de salida y ayuda`: líneas 58–85.
- `## Criterios de aceptación` (`AC-139`): línea 109.
- `## Documentos consumidores` y `## Checklist de conciliación` (`CL-06`): líneas 146–172.

## Puntos de entrada en el código y documentación

Commit `527b0e1` (si alguna línea se movió, búscala por encabezado):

- `README.md`: `### Content presentation ([content])` (L372–L389), `### mailquery search` (L587–L695), sección MCP (buscar `tools/list` / `search`).
- `README.es.md`: `### Presentación del contenido ([content])` (L377–L395), `### mailquery search` (L600–L710), sección MCP (L1055–L1075).
- `skills/mailquery/SKILL.md`: `## Commands` (L84–L160), `## Search strategy` (L244–L258), `## Examples` (L286–L308), `## Security rules` (L341–L385).
- `tests/test_packaging.py`: pruebas `test_doc_*` existentes (buscar `def test_doc_`).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04:** `DOC-28` se añade en `tests/test_packaging.py` (738 líneas totales, ≤ 1.050), manteniendo los límites de `CLAUDE.md`.
- **Regla de `CLAUDE.md` sobre READMEs:** todo cambio en `README.md` se aplica en paralelo y con el mismo contenido a `README.es.md`; toda tabla nueva lleva título `**Table: ...**` / `**Tabla: ...**`.

## Fases

**Tabla: Fases de M04**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` y comprobar ausencia de textos obsoletos (CL-06) | ✅ |
| 2 | Escribir y pasar `DOC-28.01`…`DOC-28.04` en `tests/test_packaging.py` y verificar `DOC-01`…`DOC-05` | ✅ |
| 3 | Ejecutar suite completa y escribir evidencia y propuestas | ✅ |

## Tests

Nuevo grupo en `tests/test_packaging.py` (próximo ID libre `DOC-28`):

- `DOC-28.01` (P): `mailquery search --help` contiene `--matches` con el texto literal del contrato (`include a context snippet and hit count for each --text match (requires --text; not valid with --count)`).
- `DOC-28.02` (P): `README.md` y `README.es.md` documentan `--matches` (`matches` en MCP), las claves de `matches[]` (`pattern`, `in`, `text`, `hits`), la incompatibilidad con `--count`/ausencia de `--text` y la pauta de usarlo con `--text` para evitar `show` por fila o búsquedas repetidas.
- `DOC-28.03` (P): `skills/mailquery/SKILL.md` documenta `--matches` (`matches` en MCP) y la pauta de usarlo con `--text` en lugar de `show` por fila o repetir `search --text`.
- `DOC-28.04` (N): ni `README.md`, ni `README.es.md`, ni `skills/mailquery/SKILL.md` afirman que `snippet` sea la única vista previa de cuerpo en `search` (CL-06).

Comando unitario: `tests.test_packaging`.

## Documentación

`README.md`, `README.es.md` y `skills/mailquery/SKILL.md` (dentro del ámbito de escritura de M04).

## Actualizaciones de spec

En `work/M04-proposals.md`: proponer quitar la marca `[pendiente]` de `DOC-28` en `docs/tests/docs-packaging.md` (registrado en Fase 0), actualizar `docs/tests/acceptance-matrix.md` (`AC-139`), marcar como `actualizado` `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` en "Documentos consumidores" de `docs/changes/search-matches.md`, y aportar la verificación de `CL-06`.

## Gates

Ver `RULES.md`:

- Grupos en solitario: `tests.test_packaging` y `tests.test_integration` (`-k test_doc_`).
- Suite completa dirigida a log (sin nuevos fallos respecto a la línea base).
- `git diff --check feature/search-matches-batch-1...HEAD && git diff --stat feature/search-matches-batch-1...HEAD`.
- Conteo de líneas de `tests/test_packaging.py` ≤ 1.050.

## Evidencia

La de `RULES.md`, más resultado de búsqueda de textos obsoletos de CL-06 en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md`.

## Definition of Done

- `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` actualizados y coherentes; sin regresiones en `DOC-01`…`DOC-27`.
- `DOC-28.01`…`DOC-28.04` y suite completa en verde.
- `evidence/M04.md` y `work/M04-proposals.md` comprometidos en `feature/search-matches-m04`.

## Registro de progreso

**Tabla: Registro de progreso de M04**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-02 | 1 | README.md, README.es.md y SKILL.md actualizados con `--matches`; CL-06 verificado en documentos consumidores |
| 2026-12-02 | 2 | DOC-28.01–DOC-28.04 en verde; `tests.test_packaging` 36 tests OK (skipped=1); `tests.test_integration -k test_doc_` 44 OK |
| 2026-12-02 | 3 | Suite completa: 2090 tests, OK (skipped=9), exit 0; evidencia y propuestas escritas |
