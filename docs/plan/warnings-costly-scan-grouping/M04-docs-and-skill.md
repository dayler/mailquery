# M04 — Documentación de usuario, skill y pruebas `DOC-29`

- **Especificación:** `docs/changes/warnings-costly-scan-grouping.md` (contribuye sin completarla solo).
- **Ola / lote:** 4 / 2. **Rama de lote:** `feature/warnings-costly-scan-grouping-batch-2`. **Rama de milestone:** `feature/warnings-costly-scan-grouping-m04`, creada desde el tip de la rama de lote.
- **Commit base:** `09a428d`. **Línea base de suite:** `Ran 2136 tests`, `FAILED (failures=14, errors=2, skipped=10)`; los 16 fallos/errores son de `tests/test_smoke.py` (macOS sin Full Disk Access) y no hay fallos fuera de `test_smoke.py`.
- **Depende de:** M01 (contrato de agrupación fijado; lote 1 integrado). **Usado por:** — (completa la parte documental de AC-145).
- **ACs:** AC-145 (documentación en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md`).

## Objetivo

Documentar `W_COSTLY_SCAN` y la agrupación homogénea de warnings repetidos en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md`, eliminar textos obsoletos (CL-06) y añadir `DOC-29` en `tests/test_warnings_docs.py`.

## Alcance

- Actualizar `README.md` (inglés) y `README.es.md` (español) con contenido equivalente en el mismo cambio (`CLAUDE.md`):
  - En la sección de `search` (`--count` y `--max-bytes`) y en `## Body and warnings` / `## Cuerpo y warnings`:
    - Documentar `W_COSTLY_SCAN` (disparo con `scan.mode == "text"` y `messages_read >= 150` o `duration_ms >= 3000`, en `search` plano, `--group-by` y `--count`, constantes fijas sin configuración ni cooldown ni estado en disco, posición tras warnings de alcance/`W_RESULTS_TRUNCATED` y antes de warnings de contenido, preservado con `--max-bytes`).
    - Documentar la agrupación homogénea de warnings repetidos en toda la app: `N == 1` conserva `W_CODE: detail`; `N >= 2` colapsa en `W_CODE (<N>): <item_1>, <item_2>, ...` en la posición de primera aparición, sin tope fijo, con los ítems compactos por código (incluyendo `W_ATTACHMENT_ACTIVE_CONTENT` con `sanitized_name` y `W_STORE_EXCLUDED`).
    - Eliminar/corregir afirmaciones obsoletas que digan que cada mensaje o adjunto emite siempre una entrada separada en `warnings[]` aunque el código se repita (CL-06), o que `--count` solo emite warnings de alcance (ahora también puede emitir `W_COSTLY_SCAN`).
  - Mantener título en toda tabla añadida o modificada (`CLAUDE.md`).
- Actualizar `skills/mailquery/SKILL.md` (inglés):
  - Documentar `W_COSTLY_SCAN` y cómo debe reaccionar el agente (filtrar los resultados recibidos o usar `show UID` en lugar de repetir escaneos `--text`).
  - Documentar el formato agrupado `W_CODE (<N>): <item_1>, ...` para `N >= 2` en `search`, `new`, `show`, `attachment` y `mailboxes`.
  - Corregir cualquier frase obsoleta sobre `--count` o entradas separadas por mensaje.
- Crear `tests/test_warnings_docs.py` (≤ 1.050 líneas) con el grupo `DOC-29` (`DOC-29.01`…`DOC-29.03`).

## Fuera de alcance

- Cambios en `src/` (M01, M02, M03, M05) o en `docs/prd/` (el PRD solo cambia al conciliar).
- Pruebas de paridad `--compact` y servidor MCP (M05).
- Edición directa de `docs/tests/*` o `docs/changes/*`.

## Ámbito de escritura

- `README.md`
- `README.es.md`
- `skills/mailquery/SKILL.md`
- `tests/test_warnings_docs.py` (nuevo)
- `docs/plan/warnings-costly-scan-grouping/M04-docs-and-skill.md`
- `docs/plan/warnings-costly-scan-grouping/evidence/M04.md`
- `docs/plan/warnings-costly-scan-grouping/work/M04-handoff.md`
- `docs/plan/warnings-costly-scan-grouping/work/M04-proposals.md`

## Especificación

Rangos de `docs/changes/warnings-costly-scan-grouping.md` en commit `cc41094`:

- `## Requerimiento` — `RF-99` y `RF-100`: líneas 43–79.
- `## Criterios de aceptación` — `AC-145`: línea 144.
- `## Documentos consumidores` y `CL-06`: líneas 181–203.

## Puntos de entrada en el código

En commit `cc41094` (si la línea cambió, localizar por encabezado):

- `README.md`: `--count` en la sección de `search` (líneas 595–637) y en el contrato de salida (línea 750), `attachment` active content (localizar por encabezado), `## Body and warnings` (línea 1144).
- `README.es.md`: `--count` (líneas 608–653 y 767), `## Cuerpo y warnings` (línea 1168).
- `skills/mailquery/SKILL.md`: `## Search strategy` (línea 265), `## show and attachment` (línea 288), `## Security rules` (línea 372).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04:** Escribir `DOC-29` en el archivo nuevo `tests/test_warnings_docs.py` para no hacer crecer archivos de test legados.

## Fases

**Tabla: Fases de M04**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `README.md` y `README.es.md` en paridad, revisando textos obsoletos (CL-06) | ✅ |
| 2 | Actualizar `skills/mailquery/SKILL.md` con `W_COSTLY_SCAN` y formato agrupado | ✅ |
| 3 | Crear `DOC-29.01`…`DOC-29.03` en `tests/test_warnings_docs.py` y ejecutar pruebas documentales y suite completa | ✅ |
| 4 | Redactar evidencia y propuestas | ✅ |

## Pruebas

- Nuevo grupo **`DOC-29`** en `tests/test_warnings_docs.py` (siguiente ID libre de `DOC`, tras `DOC-28` en `docs/tests/docs-packaging.md`):
  - `DOC-29.01`: `README.md` documenta `W_COSTLY_SCAN` (umbrales `150` y `3000` ms / `3 s`, `--group-by` y `--count`, sin estado ni configuración) y el formato agrupado `W_CODE (<N>):` para `N >= 2` (incluyendo `W_ATTACHMENT_ACTIVE_CONTENT` y `W_STORE_EXCLUDED`), sin afirmar que cada mensaje repetido emite siempre una entrada separada.
  - `DOC-29.02`: `README.es.md` documenta el mismo contenido en español con paridad frente a `README.md`.
  - `DOC-29.03`: `skills/mailquery/SKILL.md` documenta `W_COSTLY_SCAN` (recomendando filtrar resultados o usar `show`) y el formato agrupado `W_CODE (<N>):`.
- Comando del grupo: `python -B -m unittest discover -s tests -t . -k doc_29`

## Documentación

`README.md`, `README.es.md`, `skills/mailquery/SKILL.md`.

## Actualizaciones de la especificación

Proponer en `work/M04-proposals.md`:

- Marcar como `actualizado` en "Documentos consumidores": `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`.
- Filas de `docs/tests/docs-packaging.md` (o nota de división si supera 300 líneas) para `DOC-29`.
- Actualización de `docs/tests/acceptance-matrix.md` para `AC-145` (parte documental).
- Verificación de `CL-06` en los documentos consumidores editados.

## Puertas

- Grupo solo: `python -B -m unittest discover -s tests -t . -k doc_29` (exit 0).
- Pruebas documentales existentes: `python -B -m unittest discover -s tests -t . -k test_doc_` (exit 0).
- Suite completa en log (según `RULES.md`): cero fallos nuevos respecto a la línea base.
- `git diff --check feature/warnings-costly-scan-grouping-batch-2...HEAD` sin salida.

## Evidencia

Los puntos de la sección "Evidencia" de `RULES.md`, más: lista de frases obsoletas buscadas y verificadas (CL-06) en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md`.

## Definición de Hecho

- `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` actualizados en paridad y sin textos obsoletos (CL-06).
- `DOC-29.01`…`DOC-29.03` y pruebas `test_doc_*` existentes en verde.
- Suite completa sin regresiones; evidencia en `evidence/M04.md` y propuestas en `work/M04-proposals.md` commiteadas.

## Registro de progreso

**Tabla: Registro de progreso de M04**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-03 | 1 | Ambos README documentan `W_COSTLY_SCAN` y la agrupación; se retiran las frases de "solo warnings de alcance" y de una entrada por adjunto. |
| 2026-12-03 | 2 | `skills/mailquery/SKILL.md` documenta `W_COSTLY_SCAN`, la reacción del agente y el formato agrupado. |
| 2026-12-03 | 3 | `DOC-29.01`…`.03` en `tests/test_warnings_docs.py`; grupo en verde y `test_doc_` en verde. |
| 2026-12-03 | 4 | Suite 2139 tests con los 16 fallos conocidos de `test_smoke.py`; evidencia y propuestas commiteadas. |
