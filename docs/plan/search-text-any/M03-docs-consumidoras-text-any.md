# M03 — Documentación consumidora y `DOC-27`

- **Especificación:** `docs/changes/search-text-any.md` (contribuye sin completarla en solitario).
- **Ola / lote:** 1 / 1. **Rama de lote:** `feature/search-text-any-batch-1`. **Rama de milestone:** `feature/search-text-any-m03`, creada desde el tip de la rama de lote (corre en paralelo con M01).
- **Commit base:** `f8d1eb1` (tip de `feature/search-text-any-batch-1`). **Línea base de suite:** 2013 tests, OK (skipped=8), exit 0; sin fallos conocidos; log `/tmp/mailquery-plan-logs/search-text-any/baseline-suite.log`.
- **Depende de:** —. **Usado por:** —.
- **ACs:** AC-133 (documentación en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md`).

## Objetivo

Actualizar los documentos consumidores (`README.md`, `README.es.md` y `skills/mailquery/SKILL.md`) para documentar `--text-any` (`text_any` en MCP), la combinación con `--text` y la pauta anti-inflado de contexto, eliminar afirmaciones obsoletas (`CL-06`), y añadir las pruebas `DOC-27` en `tests/test_packaging.py`.

## Alcance

- Actualizar `README.md` y `README.es.md` en paridad exacta (`CLAUDE.md`):
  - Lista de filtros de `search`: incluir `--text-any` junto a `--text`, aclarando que repetir `--text-any` es `OR` y se combina con `--text` (`AND`).
  - Ejemplos de `search`: incluir un ejemplo con `--since` combinando `--text` y `--text-any`.
  - Sección de rendimiento/escaneo (`[search].max_scan`, `E_SCAN_TOO_LARGE`, Windows `--to`/`--cc`): reflejar que `--text-any` lee cuerpos en una sola pasada igual que `--text` y queda sujeto a `[search].max_scan`.
  - Pauta anti-inflado de contexto: agrupar sinónimos con `--text-any` (`text_any` en MCP), no ampliar `--limit` en búsquedas exploratorias (usar `--count`, `--group-by` o `text` + `text_any`), y pasar a `show` cuando ya hay pocos candidatos.
  - Revisar y corregir cualquier frase obsoleta que diga que `--text` es el único filtro de cuerpo o que los filtros positivos/de cuerpo siempre son `AND` (`CL-06`).
- Actualizar `skills/mailquery/SKILL.md` con los mismos puntos (`--text-any`, `text_any` en MCP, combinación con `--text`, pauta anti-inflado de contexto, sin textos obsoletos).
- En `tests/test_integration.py` (línea 2908, `test_doc_25_02_the_skill_describes_the_exclusions`): actualizar in-place (sin incrementar el total de líneas del archivo legacy) la aserción sobre la redacción de filtros positivos en `SKILL.md` para reflejar la excepción `OR` de `--text-any`, y proponer el ajuste correspondiente de `DOC-25.02` en `work/M03-proposals.md`.
- Añadir el grupo **`DOC-27`** (`DOC-27.01`…`DOC-27.04`) en `tests/test_packaging.py` (622 líneas actuales; mantener ≤ 1,050).

## Fuera de alcance

- Cambios de código en `src/` (M01, M02).
- Ayuda `mailquery search --help` y `SERVER_INSTRUCTIONS` (M02).
- Edición directa de `docs/changes/search-text-any.md`, `docs/tests/*` y `docs/prd/*` (orquestador).

## Alcance de escritura

- `README.md`
- `README.es.md`
- `skills/mailquery/SKILL.md`
- `tests/test_packaging.py` (mantener ≤ 1,050 líneas)
- `tests/test_integration.py` (actualización puntual in-place de línea 2908; mantener ≤ 2,928 líneas)
- `docs/plan/search-text-any/M03-docs-consumidoras-text-any.md`
- `docs/plan/search-text-any/evidence/M03.md`
- `docs/plan/search-text-any/work/M03-handoff.md`
- `docs/plan/search-text-any/work/M03-proposals.md`

## Especificación

Rangos de `docs/changes/search-text-any.md` (unidad aprobada):

- `### Requerimientos` (`RF-97`, guía anti-inflado de contexto): líneas 43–51.
- `### Ayuda y contrato MCP`: líneas 54–59.
- `## Criterios de aceptación` (`AC-133`): líneas 83–84.
- `## Documentos consumidores` y `## Checklist de conciliación` (`CL-06`): líneas 118–143.

## Puntos de entrada en los documentos

Referencias al commit `4dcb1a4` (reubicar por búsqueda si la línea cambió):

- `README.md`: filtros y ejemplos de `search` (líneas 588–650), notas de `--text`/`max_scan` (líneas 750–760), manejo de cuerpo/warnings (líneas 1074–1092).
- `README.es.md`: filtros y ejemplos de `search` (líneas 600–662), notas de `--text`/`max_scan` (líneas 765–776), manejo de cuerpo/warnings (líneas 1096–1115).
- `skills/mailquery/SKILL.md`: sección `## Commands` y filtros de `search` (líneas 92–140).
- `tests/test_packaging.py`: clase de `DOC-26` (al final del archivo, ~líneas 530–622).
- `tests/test_integration.py`: `test_doc_25_02_the_skill_describes_the_exclusions` (líneas 2899–2915).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03:** añadir `DOC-27` a `tests/test_packaging.py` (622 líneas, por debajo del tope de 1,050).
- **R-03:** revisar y eliminar afirmaciones obsoletas (`CL-06`) en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md`.
- **R-04:** todo ejemplo nuevo de `mailquery search` incluye `--since` para no romper `DOC-26.04`.
- Regla de `CLAUDE.md`: toda tabla añadida o modificada lleva título (`**Table: ...**` / `**Tabla: ...**`), verificada por `DOC-26.05`.

## Fases

**Tabla: Fases de M03**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `README.md` y `README.es.md` en paridad exacta, revisando textos obsoletos (`CL-06`) y títulos de tablas | ✅ |
| 2 | Actualizar `skills/mailquery/SKILL.md` con `--text-any`, `text_any` y pauta anti-inflado | ✅ |
| 3 | Escribir `DOC-27.01`…`DOC-27.04` en `tests/test_packaging.py` y ejecutar junto con `DOC-25` y `DOC-26` | ✅ |
| 4 | Compuerta final: suite completa, verificación de líneas y diff, evidencia en `evidence/M03.md` y propuestas en `work/M03-proposals.md` | ✅ |

## Tests

Grupo nuevo **`DOC-27`** (siguiente libre tras `DOC-26`) en `tests/test_packaging.py`:

- `DOC-27.01` (P, AC-133): `README.md` y `README.es.md` documentan `--text-any` (`text_any` en MCP), su semántica `OR` y combinación `AND` con `--text`, su sujeción a `[search].max_scan`, y la pauta anti-inflado (`--limit`, `--count`/`--group-by`, `show`).
- `DOC-27.02` (P, AC-133): `skills/mailquery/SKILL.md` documenta `--text-any`, `text_any`, su combinación con `--text` y la pauta anti-inflado de contexto.
- `DOC-27.03` (P, AC-133): los ejemplos con `--text-any` en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` incluyen `--since` (coherente con `DOC-26.04`).
- `DOC-27.04` (N, CL-06): ninguno de los tres documentos afirma que `--text` es el único filtro de cuerpo ni que repetir cualquier filtro positivo sea siempre `AND` (sin aclarar la excepción de `--text-any`).

Comandos de ejecución (ver `REGLAS.md` para macOS/Linux vs Windows):
- Grupo `DOC-27`: `python -B -m unittest discover -s tests -t . -k doc_27`
- Regresión documental: `python -B -m unittest discover -s tests -t . -k test_packaging`

## Documentación

`README.md`, `README.es.md` y `skills/mailquery/SKILL.md`.

## Actualizaciones de especificación (propuestas)

En `docs/plan/search-text-any/work/M03-proposals.md`, proponer al orquestador:
- Cambiar a `actualizado` las entradas `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` en `## Documentos consumidores` de `docs/changes/search-text-any.md`.
- Entrada de `DOC-27` en `docs/tests/docs-packaging.md`, ajuste de `DOC-25.02` si cambió la aserción en `tests/test_integration.py` y actualización de `AC-133` en `docs/tests/acceptance-matrix.md`.

## Compuertas

- `python -B -m unittest discover -s tests -t . -k doc_27`
- `python -B -m unittest discover -s tests -t . -k doc_26`
- `python -B -m unittest discover -s tests -t . -k doc_25`
- Suite completa (según `REGLAS.md`).
- `git diff --check feature/search-text-any-batch-1...HEAD`
- Conteo de líneas: `tests/test_packaging.py` ≤ 1,050; `tests/test_integration.py` ≤ 2,928.

## Evidencia

La indicada en la sección «Evidencia» de `REGLAS.md` (cobertura: «no aplica — solo documentación y tests»), más conteo de líneas de `tests/test_packaging.py`.

## Definición de Hecho

- `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` actualizados en paridad y sin textos obsoletos (`CL-06`).
- `DOC-27.01`…`DOC-27.04` y `DOC-26` pasan; suite completa sin fallos nuevos frente a la línea base.
- `tests/test_packaging.py` ≤ 1,050 líneas; todas las tablas añadidas o modificadas tienen título.
- `evidence/M03.md` y `work/M03-proposals.md` cometidos en `feature/search-text-any-m03`.

## Registro de progreso

**Tabla: Registro de progreso de M03**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-02 | 1 | `README.md` y `README.es.md` actualizados en paridad: `--text-any` (`text_any` en MCP), OR/AND, `[search].max_scan` y pauta anti-inflado; textos obsoletos de `CL-06` corregidos. |
| 2026-12-02 | 2 | `skills/mailquery/SKILL.md` actualizada: filtros, combinación con `--text`, estrategia y ejemplo con `--since`. |
| 2026-12-02 | 3 | `DOC-27.01`…`DOC-27.04` añadidos en `tests/test_packaging.py`; `DOC-25.02` ajustado in-place en `tests/test_integration.py`; gates `doc_25`, `doc_26` y `doc_27` verdes. |
| 2026-12-02 | 4 | Compuerta final: suite completa `Ran 2017 tests`, `OK (skipped=8)`, exit 0; `git diff --check` limpio; `tests/test_packaging.py` 735 líneas y `tests/test_integration.py` 2 928 (sin crecer). Evidencia y propuestas cometidas. |
