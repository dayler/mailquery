# M04 — Documentación de `--max-bytes`

- **Unidad:** `docs/changes/tope-de-bytes.md` (la completa junto con M02 y M03).
- **Oleada / lote:** 2 / 1. **Rama del lote:** `feature/tope-de-bytes-lote-1`. **Rama del milestone:** `feature/tope-de-bytes-m04`, creada desde el tip del lote.
- **Directorio de logs:** `../mailquery-logs/tope-de-bytes/M04/`.
- **Commit base:** `8ecc68b` (tip de `feature/tope-de-bytes-lote-1` al lanzar). **Línea base de la suite:** 1943 tests, `OK (skipped=8)` declarada, sin fallos; en este worktree la corrida basal da `OK (skipped=9)` (un salto dinámico de smoke, ver evidencia), medida en `8ecc68b` (en `develop` `e2b87e5`: 1922 tests).
- **Depende de:** M01 (textos de ayuda en `src/mailquery/cli.py`). **Lo usan:** —.
- **ACs:** — (documentos consumidores de RF-73 / RF-94 y textos obsoletos de CL-06).

## Objetivo

Documentar `--max-bytes` (`max_bytes` en MCP), la continuación con `--until` en `search`, el avance parcial del cursor en `new`, la convivencia con `not_delivered[]` en `show` y la exclusión actualizada de `--count` en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md`, eliminando los textos obsoletos de CL-06 y cubriéndolo con `DOC-24`.

## Alcance

- Actualizar `README.md` y `README.es.md` (mismo contenido en inglés y español, según `CLAUDE.md`):
  - Secciones de `search`, `new`, `show`, `mcp serve` y warnings (`W_RESULTS_TRUNCATED`): documentar `--max-bytes N` (`4096` a `10000000` bytes, sin clave en `config.toml`), `max_bytes` en MCP, continuación con `--until` en `search`, corte por grupo completo en `--group-by`, avance parcial del cursor en `new` y `not_delivered[]` en `show`.
  - Actualizar las menciones a las exclusiones de `--count` para incluir `--max-bytes`.
- Actualizar `skills/mailquery/SKILL.md`:
  - Tabla de comandos y secciones de `search`, `new`, `show` y herramientas MCP: documentar `--max-bytes` / `max_bytes`, la continuación con `--until`, el avance parcial del cursor en `new`, `not_delivered[]` en `show` y la exclusión de `--count` con `--max-bytes` (actualizando la frase `` `--count` cannot be combined with `--fields`, `--group-by` or `--limit` ``).
- Implementar el grupo `DOC-24` en `tests/test_integration.py` verificando la documentación de `--max-bytes` en `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `--help` de `search`/`new`/`show` y la ausencia de los textos obsoletos de CL-06 en esos documentos.

## Fuera de alcance

- Cambios en `src/` (M01, M02, M03).
- `docs/INTERFACES.md`, `docs/config.example.toml`, `docs/recipes/`, `docs/security/threat-model.md` (la unidad los marca `sin cambio`).
- Edición de `docs/tests/`, `docs/changes/` y `docs/prd/` (orquestador; proponer cambios en `work/M04-propuestas.md`).

## Alcance de escritura

- `README.md`
- `README.es.md`
- `skills/mailquery/SKILL.md`
- `tests/test_integration.py`
- `docs/plan/tope-de-bytes/M04-documentacion.md`
- `docs/plan/tope-de-bytes/work/M04-evidencia.md`
- `docs/plan/tope-de-bytes/work/M04-propuestas.md`
- `docs/plan/tope-de-bytes/work/M04-handoff.md`

## Especificación

Rangos de `docs/changes/tope-de-bytes.md` en el commit `cff21c8`:

- `### Requerimientos` (RF-94): líneas 70–94.
- `### Ayuda` y `### Elementos del PRD que cambian` (RF-73): líneas 126–144.
- `## Criterios de aceptación` (ayuda y documentos): líneas 180–181.
- `## Documentos consumidores` y `CL-06`: líneas 236–264.

## Puntos de entrada en el código

En el commit `e2b87e5` (localizar por encabezado si las líneas se movieron):

- `README.md`: `### mailquery search` (L569, cláusula de exclusión de `--count` L649–L650), `### mailquery new` (L693), `### mailquery show` (L728), `### mailquery mcp serve` (L922), `## Body and warnings` (L976).
- `README.es.md`: `### mailquery search` (L582, cláusula de exclusión de `--count` L665–L666), `### mailquery new` (L708), `### mailquery show` (L744), `### mailquery mcp serve` (L940), `## Cuerpo y warnings` (L996).
- `skills/mailquery/SKILL.md`: `## MCP tools` (L69), `## Commands` (L81, `--count` L180) y la sección `show` and `attachment` (L199).
- `tests/test_integration.py`: grupos `DOC-18` y `DOC-19` como referencia de estilo.

## Refactors previos

Ninguno.

## Decisiones aplicables

- Paridad estricta entre `README.md` y `README.es.md` (`CLAUDE.md`).
- Toda tabla o figura añadida o modificada lleva su título (`**Table: ...**` / `**Tabla: ...**`, `CLAUDE.md`).

## Fases

**Tabla: Fases de M04**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` | 🟢 |
| 2 | Escribir `DOC-24` en `tests/test_integration.py` | 🟢 |
| 3 | Gates locales, `work/M04-evidencia.md` y `work/M04-propuestas.md` | 🟢 |

## Tests

IDs confirmados en la fase 0 (D-11): `DOC-24` sigue libre; su definición `[pendiente]` está en `docs/tests/docs-packaging.md`.

- **`DOC-24` (`tests/test_integration.py`, requisitos RF-73, RF-94; comando `-k doc_24`):**
  - `.01` (P): `README.md` y `README.es.md` documentan `--max-bytes` (`max_bytes` en MCP), la continuación con `--until` en `search`, el avance parcial del cursor en `new` y `not_delivered[]` en `show`; la cláusula de exclusión de `--count` incluye `--max-bytes` y no contiene `` `--fields`, `--group-by` or `--limit` `` en `README.md` ni `` `--fields`, `--group-by` ni `--limit` `` en `README.es.md`.
  - `.02` (P): `skills/mailquery/SKILL.md` documenta `--max-bytes`, `max_bytes`, `--until`, cursor parcial en `new`, `not_delivered[]` en `show`, incluye `--max-bytes` en la exclusión de `--count` y ya no contiene `` `--fields`, `--group-by` or `--limit` `` ni `--count cannot be combined with --fields, --group-by or --limit`.
  - `.03` (P): `search --help`, `new --help` y `show --help` muestran el texto literal de `--max-bytes` y `search --help` ya no contiene `it cannot be combined with --fields, --group-by or --limit`.

## Documentación

`README.md`, `README.es.md` y `skills/mailquery/SKILL.md`.

## Actualizaciones de la unidad

Proponer en `work/M04-propuestas.md`:

- Marcar `actualizado` en "Documentos consumidores": `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`.
- Filas de conciliación a las que contribuye: RC-07 (READMEs y skill).
- Quitar `[pendiente]` de `DOC-24` en `docs/tests/docs-packaging.md`.

## Gates

Comandos de `REGLAS.md` para:

- `-k doc_24`, `-k doc_01`, `-k doc_02`, `-k doc_03`, `-k doc_04`, `-k doc_05`, `-k test_tc_03`.
- Suite completa.
- `git diff --check <base del lote>` y `git diff --stat <base del lote>`.

## Datos de evidencia cruda

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: resultado de la búsqueda de los textos obsoletos de CL-06 en `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `src/mailquery/cli.py`.

## Definición de terminado

- Todas las fases de M04 en 🟢.
- `DOC-24`, `DOC-01` a `DOC-05` y `-k test_tc_03` verdes; suite completa sin fallos nuevos frente a la línea base.
- `work/M04-evidencia.md` y `work/M04-propuestas.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M04**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | — | Base `8ecc68b` y línea base de 1943 tests copiados al brief en el primer commit; fase 1 iniciada. |
| 2026-11-29 | 1 | `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan `--max-bytes`/`max_bytes`, la continuación con `--until`, el avance parcial del cursor en `new`, `not_delivered[]` en `show`, el corte por grupo completo y la exclusión con `--count`; retirados los textos obsoletos. |
| 2026-11-29 | 2 | `DOC-24` (`.01`–`.03`) escrito en `tests/test_integration.py`; los tres casos pasan solos. |
| 2026-11-29 | 3 | Gates de grupo verdes (`doc_24`, `doc_01`–`doc_05`, `test_tc_03`), suite completa 1946 tests `OK (skipped=8)` frente a la base 1943 `OK (skipped=9)`, `git diff --check` limpio; `work/M04-evidencia.md`, `work/M04-propuestas.md` y `work/M04-handoff.md` confirmados. |
