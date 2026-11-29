# M06 — Documentación

- **Unidad:** `docs/changes/cuerpo-sin-citas.md` (la completa junto con M05).
- **Oleada / lote:** 4 / 2. **Rama del lote:** `feature/cuerpo-sin-citas-lote-2`. **Rama del milestone:** `feature/cuerpo-sin-citas-m06`, creada desde el tip de la rama del lote.
- **Commit base:** `4b5c9c1` (`feature/cuerpo-sin-citas-lote-2`). **Línea base de la suite:** 1849 tests, `OK (skipped=8)`.
- **Depende de:** M04 (`--keep-quoted`, `quoted_chars`, ayudas de `cli.py`), integrado en el lote 2. **Lo usan:** nadie.
- **ACs:** AC-108 (paridad documental), AC-92, RF-73 y documentos consumidores de la unidad.

## Objetivo

Actualizar todos los documentos consumidores fuera de `docs/tests/` (`README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`, recetas y `docs/security/threat-model.md`) y verificar con `DOC-22` que no quedan textos obsoletos.

## Alcance

- `README.md` y `README.es.md` (mismo contenido en inglés y español): documentar el corte de texto citado por defecto en `show`, `search` y `new`, el marcador `[quoted text omitted: N chars]`, `quoted_chars`, `body.quoted_chars` y cuándo usar `--keep-quoted` (mensaje sospechoso, `quoted_chars` alto cuando falta contexto del hilo, o parte nueva que remite a la cita).
- `skills/mailquery/SKILL.md`: mismas reglas, lista actualizada de campos de `show` con `quoted_chars`, `body.quoted_chars` y guía de uso de `--keep-quoted` / `keep_quoted`.
- `docs/INTERFACES.md`: documentar `QuoteSegment`, `HtmlText.segments`, `output.plain_text_quotes`, y las claves `NotRequired` `quote_segments` y `reply_evidence` en `BodyRow` (aclarando que los plugins no las entregan).
- `docs/recipes/01-new-mail-digest.md` y `docs/recipes/02-search-invoices.md`: explicar el corte por defecto, `quoted_chars` y cuándo pasar `--keep-quoted`.
- `docs/security/threat-model.md`: añadir el riesgo de contenido oculto tras una marca de cita falsa o envolvente HTML sin prueba de respuesta, con sus mitigaciones (marcador, `quoted_chars`, `W_HIDDEN_CONTENT` sobre cuerpo completo y `--keep-quoted`).
- Grupo nuevo `DOC-22` en `tests/test_integration.py` que verifica la documentación y la ausencia de textos obsoletos de `CL-06` en documentos consumidores.

## Fuera de alcance

- `docs/prd/` (se actualiza en la conciliación de fase 3) y `docs/tests/` (lo escribe el orquestador).
- Código de `src/`.

## Alcance de escritura

`README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`, `docs/recipes/01-new-mail-digest.md`, `docs/recipes/02-search-invoices.md`, `docs/security/threat-model.md`, `tests/test_integration.py` (solo grupo `DOC-22` y actualizaciones de `DOC-01`/`DOC-04` si corresponde); este archivo, `docs/plan/cuerpo-sin-citas/work/M06-handoff.md`, `docs/plan/cuerpo-sin-citas/work/M06-propuestas.md`, `docs/plan/cuerpo-sin-citas/work/M06-evidencia.md`.

## Especificación

Rangos de `docs/changes/cuerpo-sin-citas.md` en el commit `cff21c8`:

- "Contrato de salida" y "Contrato del driver": 210-240.
- "Ayuda": 246-267.
- "Riesgos": 350-354.
- Criterios: AC-108 (385), lista final de documentación (391).
- "Documentos consumidores" y `CL-06`: 465-500.

## Puntos de entrada en el código

Commit `cff21c8`:

- `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`, `docs/recipes/01-new-mail-digest.md`, `docs/recipes/02-search-invoices.md`, `docs/security/threat-model.md`.
- `tests/test_integration.py`: grupos `DOC-*`.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-08.** M06 cierra la deuda documental del lote 2.

## Fases

**Tabla: Fases de M06**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` | 🟢 |
| 2 | Actualizar `docs/INTERFACES.md`, recetas y `docs/security/threat-model.md` | 🟢 |
| 3 | Tests `DOC-22` en `tests/test_integration.py` | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `DOC-22 — Documentación de cuerpo sin texto citado` en `tests/test_integration.py` (Requisitos: RF-73, RF-93, AC-108, AC-92); definición en `docs/tests/docs-packaging.md`:

- **.01 P.** `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y las recetas mencionan `--keep-quoted`, `[quoted text omitted: N chars]` y `quoted_chars`, y explican los tres casos de uso de `--keep-quoted`.
- **.02 P.** `docs/INTERFACES.md` documenta `quote_segments`, `reply_evidence`, `QuoteSegment` y `plain_text_quotes`; `docs/security/threat-model.md` cubre marcas de cita falsas.
- **.03 N.** Ningún documento consumidor conserva textos obsoletos de `CL-06` (`body_truncated always comes with body_text`, fila mínima de `show` sin `quoted_chars`, `body` sin `quoted_chars`).

Comando: `-k doc_22`.

## Documentación

Todos los archivos de "Alcance de escritura" fuera de `tests/`.

## Actualizaciones de la unidad

Propón al orquestador marcar `actualizado` los documentos consumidores (`README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`, `docs/recipes/`, `docs/security/threat-model.md`) y quitar `[pendiente]` de `DOC-22` en `docs/tests/`.

## Gates

Los de `REGLAS.md`: suite completa, `-k doc_22`, `-k doc_14`, `-k doc_15`, `git diff --check`.

## Datos crudos de evidencia

Los de `REGLAS.md`, más el resultado de la búsqueda de textos obsoletos de `CL-06` en los documentos consumidores.

## Definition of Done

- `DOC-22` pasa solo y en la suite; `doc_14` y `doc_15` pasan.
- `README.md` y `README.es.md` mantienen paridad de contenido; todas las tablas y figuras nuevas llevan título.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Fases en 🟢; `work/M06-propuestas.md` y `work/M06-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M06**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1–4 | `DOC-22` verde; suite 1889 tests `OK`; `doc_10_06`/`doc_10_08` ya pasan; evidencia en `work/M06-evidencia.md`. |
