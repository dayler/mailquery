# M04 — Documentación

- **Unidad:** `docs/changes/salida-compacta.md` (la completa junto con M03).
- **Oleada / lote:** 2 / 1. **Rama del lote:** `feature/salida-compacta-lote-1`. **Rama del milestone:** `feature/salida-compacta-m04`, creada desde el tip de la rama del lote.
- **Commit base:** el tip de `feature/salida-compacta-lote-1` al lanzar (incluye M01 y M02). **Línea base de la suite:** 1849 tests, `OK (skipped=8)`, más los casos nuevos de M01 y M02. **Directorio de logs:** `/tmp/mailquery-logs/salida-compacta/M04/`. **Worktree:** `/tmp/mailquery-wt/salida-compacta-m04` (crear `.vscode/diff/vulsCount.txt` con `0/0` antes del primer commit).
- **Depende de:** M01 (`mailbox` como cadena), M02 (`--compact` y ayudas CLI), integrados en el lote 1. **Lo usan:** nadie.
- **ACs:** AC-75 (documentación), RF-73, RF-87 y documentos consumidores de la unidad.

## Objetivo

Actualizar `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `docs/INTERFACES.md` para documentar `--compact`, la salida compacta automática del servidor MCP (sin parámetro `compact`) y el formato único `"<etiqueta>/<path>"` de `mailbox`, y verificarlo con `DOC-23`.

## Alcance

- `README.md` y `README.es.md` (mismo contenido en inglés y español): documentar `--compact` como opción global para toda salida JSON, la salida JSON compacta automática en `mailquery mcp serve` (sin parámetro `compact`), y `mailbox` como cadena `"<etiqueta>/<path>"` en `search`, `new`, `show` y `--group-by mailbox`.
- `skills/mailquery/SKILL.md`: documentar `--compact`, la salida compacta automática en MCP y el formato `"<etiqueta>/<path>"` de `mailbox` (incluyendo `--group-by mailbox`).
- `docs/INTERFACES.md`: documentar `dumps_json`/`write_json(..., compact=...)` y el formato `"<etiqueta>/<path>"` de `mailbox` en los contratos que mencione.
- Grupo nuevo `DOC-23` en `tests/test_integration.py` verificando la documentación y la ausencia de textos obsoletos de `CL-06` en documentos consumidores.

## Fuera de alcance

- `docs/prd/` (conciliación de fase 3), `docs/KNOWN-DEFECTS.md` (conciliación de fase 3) y `docs/tests/` (lo escribe el orquestador).
- Código de `src/`.

## Alcance de escritura

`README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`, `tests/test_integration.py` (solo grupo `DOC-23` y actualizaciones de `DOC-01`/`DOC-04`); este archivo, `docs/plan/salida-compacta/work/M04-handoff.md`, `docs/plan/salida-compacta/work/M04-propuestas.md`, `docs/plan/salida-compacta/work/M04-evidencia.md`.

## Especificación

Rangos de `docs/changes/salida-compacta.md` en el commit `cff21c8`:

- "Solución elegida" (documentación): 33.
- RF-93 (documentación): 103.
- "Ayuda": 107-113.
- Criterios: AC-75 (234), lista de documentación (235).
- "Documentos consumidores" y `CL-06`: 293-330.

## Puntos de entrada en el código

Commit `c96132a` (recolocados en la fase 0):

- `README.md` (1171 líneas): `## Commands` (416-426), `### mailquery search` (554-673), `### mailquery new` (674-708), `### mailquery show <uid>` (709-810), `### mailquery mcp serve` (887-931).
- `README.es.md` (1195 líneas): `## Comandos` (424-435), `### mailquery search` (565-687), `### mailquery new` (688-723), `### mailquery show <uid>` (724-825), `### mailquery mcp serve` (904-950).
- `skills/mailquery/SKILL.md` (293 líneas, lectura entera).
- `docs/INTERFACES.md`: `dumps_json`/`write_json` (289-305) y las menciones de `mailbox` en los contratos de `search.py`.
- `tests/test_integration.py`: grupos `DOC-*`.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-05.** M04 cierra la deuda documental del lote 1.

## Fases

**Tabla: Fases de M04**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `docs/INTERFACES.md` | 🟢 |
| 2 | Tests `DOC-23` en `tests/test_integration.py` | 🟢 |
| 3 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `DOC-23 — Documentación de salida compacta y mailbox como cadena` en `tests/test_integration.py` (Requisitos: RF-73, RF-87, RF-92, RF-93, AC-75); definición en `docs/tests/docs-packaging.md`:

- **.01 P.** `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `docs/INTERFACES.md` documentan `--compact`, la salida JSON compacta automática de MCP (sin parámetro `compact`) y `mailbox` como `"<etiqueta>/<path>"` (incluido `--group-by mailbox`).
- **.02 N.** Ningún documento consumidor conserva textos obsoletos de `CL-06` (`"mailbox": {"account":` en ejemplos de `search`/`new`/`show`, `returns the same JSON as the CLI` sin mencionar formato compacto).

Comando: `-k doc_22`.

## Documentación

Todos los archivos de "Alcance de escritura" fuera de `tests/`.

## Actualizaciones de la unidad

Propón al orquestador marcar `actualizado` `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `docs/INTERFACES.md`, quitar `[pendiente]` de `DOC-23` en `docs/tests/` y `[por actualizar]` de `DOC-01.05` y `DOC-04.01`, y pasar a `implementado` RC-09 y RC-13.

## Gates

Los de `REGLAS.md`: suite completa, `-k doc_22`, `-k doc_14`, `-k doc_15`, `git diff --check`.

## Datos crudos de evidencia

Los de `REGLAS.md`, más el resultado de la búsqueda de textos obsoletos de `CL-06` en los documentos consumidores.

## Definition of Done

- `DOC-23` pasa solo y en la suite; `doc_14` y `doc_15` pasan.
- `README.md` y `README.es.md` mantienen paridad de contenido; todas las tablas y figuras nuevas llevan título.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Fases en 🟢; `work/M04-propuestas.md` y `work/M04-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M04**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1–3 | `--compact`, MCP compacto y `mailbox` como cadena en los dos README, la skill y `docs/INTERFACES.md`; `DOC-23` verde. |
