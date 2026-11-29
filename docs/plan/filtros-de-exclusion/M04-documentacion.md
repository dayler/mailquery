# M04 — Documentación de filtros de exclusión

- **Unidad:** `docs/changes/filtros-de-exclusion.md` (la completa junto con M01, M02 y M03).
- **Oleada / lote:** 2 / 1. **Rama del lote:** `feature/filtros-de-exclusion-lote-1`. **Rama del milestone:** `feature/filtros-de-exclusion-m04`, creada desde el tip del lote.
- **Commit base:** `c4e8ff9`. **Línea base de la suite:** 1976 tests, `OK (skipped=8)`, 0 fallos en `c4e8ff9`.
- **Depende de:** M01 (`search --help` ya incluye `--not-from` y `--not-subject`). **Lo usan:** —.
- **ACs:** criterios de documentación de RF-73 / RF-95 y limpieza de textos obsoletos de CL-06 en documentos consumidores.

## Objetivo

Actualizar `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `docs/INTERFACES.md` para documentar `--not-from` y `--not-subject` (`not_from` y `not_subject` en MCP), eliminar los textos obsoletos de CL-06 en esos archivos y cubrirlos con `DOC-25`.

## Alcance

- **`README.md` y `README.es.md` (mismo contenido en ambos, en inglés y español):**
  - Documentar `--not-from` y `--not-subject` (`not_from` y `not_subject` en MCP) en la sección de `search` (y en la referencia MCP si corresponde).
  - Explicar: su repetición (descarta el mensaje que coincide con cualquier valor, frente a los filtros positivos que son AND), que solo existen en `search`, que no acotan `--text` ni `--to`/`--cc`, y recomendar patrones de dominio o dirección completos para evitar exclusiones demasiado amplias.
- **`skills/mailquery/SKILL.md` (en inglés):**
  - Documentar `--not-from` y `--not-subject` (`not_from` y `not_subject` en MCP), su repetición, que solo existen en `search`, que no acotan y la recomendación de patrones de dominio o dirección completos.
  - Eliminar el texto obsoleto `"repeatable flags are AND"` (CL-06, línea 92–93).
- **`docs/INTERFACES.md` (en español):**
  - Actualizar el punto 6 de decisiones técnicas (L2447–2449) eliminando `"Repetir un flag también es AND"` (CL-06) para distinguir filtros positivos y filtros de exclusión, y el punto 7 (L2450–2453) dejando claro que las exclusiones no acotan.
- **`tests/test_integration.py`:** añadir el grupo `DOC-25`.

## Fuera de alcance

- Cambios en `src/` (M01) o en `docs/prd/` (conciliación en fase 3).
- Edición de `docs/tests/` y `docs/changes/` (orquestador).
- `docs/config.example.toml`, `docs/recipes/` y `docs/security/threat-model.md` (sin cambio según la unidad).

## Alcance de escritura

- `README.md`
- `README.es.md`
- `skills/mailquery/SKILL.md`
- `docs/INTERFACES.md`
- `tests/test_integration.py`
- `docs/plan/filtros-de-exclusion/M04-documentacion.md`
- `docs/plan/filtros-de-exclusion/work/M04-evidencia.md`
- `docs/plan/filtros-de-exclusion/work/M04-propuestas.md`
- `docs/plan/filtros-de-exclusion/work/M04-handoff.md`

## Especificación

Rangos de `docs/changes/filtros-de-exclusion.md` en el commit `cff21c8`:

- `### Ejemplos` y `### Ayuda`: líneas 75–109.
- RF-73 en `### Elementos del PRD que cambian` y `### Riesgos`: líneas 114 y 129.
- Criterios de aceptación de documentación: líneas 145–147.
- `## Documentos consumidores` y CL-06 del checklist: líneas 193–208 y 220.

## Puntos de entrada en el código

En el commit `cff21c8` (si las líneas se movieron, localizar por búsqueda):

- `README.md`: sección `### mailquery search` (L554–L581).
- `README.es.md`: sección `### mailquery search` (L565–L592).
- `skills/mailquery/SKILL.md`: líneas 89–109 (`Search filters`).
- `docs/INTERFACES.md`: puntos 6 y 7 (L2447–L2453).
- `tests/test_integration.py`: grupo `DOC-19` (L2321–L2380) como referencia de estilo de tests de documentación.

## Refactors previos

Ninguno.

## Decisiones aplicables

Ninguna adicional; recordar las reglas de `CLAUDE.md` sobre paridad entre `README.md` y `README.es.md` y títulos en cualquier tabla o figura nueva.

## Fases

**Tabla: Fases de M04**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `README.md` y `README.es.md` con el mismo contenido | 🟢 |
| 2 | Actualizar `skills/mailquery/SKILL.md` y `docs/INTERFACES.md` y verificar ausencia de textos obsoletos de CL-06 | 🟢 |
| 3 | Escribir `DOC-25` en `tests/test_integration.py` | 🟢 |
| 4 | Gates locales, `work/M04-evidencia.md` y `work/M04-propuestas.md` | 🟢 |

## Tests

ID confirmado en la fase 0 (D-10): `DOC-25` (el provisional `DOC-20` estaba ocupado por `agrupar-por-conversacion`).

- **`DOC-25` (`tests/test_integration.py`, catálogo `docs/tests/docs-packaging.md`, requisitos RF-73, RF-95; comando `-k doc_25`):**
  - `.01` (P): `README.md` y `README.es.md` documentan `--not-from`, `--not-subject`, `not_from`, `not_subject`, su semántica de repetición, que solo existen en `search` y la recomendación de patrones de dominio o dirección completos.
  - `.02` (P): `skills/mailquery/SKILL.md` documenta `--not-from`, `--not-subject`, `not_from`, `not_subject`, su repetición, que solo existen en `search` y la recomendación de patrones completos.
  - `.03` (N): no quedan los textos obsoletos de CL-06 en los documentos consumidores, normalizando espacios (`" ".join(text.split())` o regex multilínea `Repetir\s+un\s+flag\s+también\s+es\s+AND` en `docs/INTERFACES.md` y `repeatable\s+flags\s+are\s+AND` en `skills/mailquery/SKILL.md`, ya que el texto se parte en dos líneas).

## Documentación

`README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`.

## Actualizaciones de la unidad

Proponer en `work/M04-propuestas.md`:

- Marcar como `actualizado` en "Documentos consumidores": `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`, `docs/tests/docs-packaging.md`.
- Quitar `[pendiente]` de `DOC-25` en `docs/tests/docs-packaging.md`.

## Gates

Comandos de `REGLAS.md` para:

- `-k doc_25`, `-k doc_14`, `-k doc_15`, `-k test_tc_03`.
- Suite completa.
- Búsqueda multilínea / con espacios normalizados de `Repetir\s+un\s+flag\s+también\s+es\s+AND` en `docs/INTERFACES.md` y `repeatable\s+flags\s+are\s+AND` en `skills/mailquery/SKILL.md` (cero resultados).
- `git diff --check <base del lote>` y `git diff --stat <base del lote>`.

## Datos de evidencia cruda

Los de la sección "Evidencia cruda" de `REGLAS.md` (cobertura: "no aplica"), más la salida vacía de la búsqueda de textos obsoletos de CL-06 en los documentos consumidores.

## Definición de terminado

- Todas las fases de M04 en 🟢.
- `DOC-25`, `-k doc_14`, `-k doc_15` y `-k test_tc_03` verdes; suite completa sin fallos nuevos frente a la línea base.
- Paridad verificada entre `README.md` y `README.es.md`.
- `work/M04-evidencia.md` y `work/M04-propuestas.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M04**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | `README.md` y `README.es.md` documentan `--not-from`/`--not-subject` y sus parámetros MCP con el mismo contenido. |
| 2026-11-29 | 2 | `SKILL.md` e `INTERFACES.md` actualizados; textos obsoletos de CL-06 eliminados (búsqueda con espacios normalizados: cero resultados). |
| 2026-11-29 | 3 | `DOC-25` escrito en `tests/test_integration.py`; `.01`, `.02` y `.03` verdes en solitario. |
| 2026-11-29 | 4 | Gates `-k doc_25`, `-k doc_14`, `-k doc_15`, `-k test_tc_03` y paridad `doc_02` verdes; suite completa: la primera ejecución chocó con otras suites del lote (`~/.mailquery` real) y la repetición con los worktrees inactivos dio `Ran 1979 tests` / `OK (skipped=8)`. |
