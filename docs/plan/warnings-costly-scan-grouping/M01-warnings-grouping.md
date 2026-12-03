# M01 — Módulo `warnings.py` y pruebas unitarias `UT-OUT-05`

- **Especificación:** `docs/changes/warnings-costly-scan-grouping.md` (contribuye sin completarla solo).
- **Ola / lote:** 1 / 1. **Rama de lote:** `feature/warnings-costly-scan-grouping-batch-1`. **Rama de milestone:** `feature/warnings-costly-scan-grouping-m01`, creada desde el tip de la rama de lote.
- **Commit base:** `fb1b5ac`. **Línea base de suite:** a `cc41094`: `Ran 2108 tests`, `FAILED (failures=14, errors=2, skipped=10)`; los 16 fallos/errores están en `tests/test_smoke.py` (`E_PERMISSION`, macOS sin Full Disk Access); 0 fallos fuera de `test_smoke.py`.
- **Depende de:** —. **Usado por:** M02, M03, M04.
- **ACs:** AC-140 (primitiva `costly_scan_warning` y `assemble_search_warnings`), AC-142 (primitivas de agrupación por código), AC-143 (extractores de `W_ATTACHMENT_ACTIVE_CONTENT` y `W_STORE_EXCLUDED`).

## Objetivo

Crear el módulo autocontenido `src/mailquery/warnings.py` con las primitivas de `W_COSTLY_SCAN`, ensamblaje ordenado de warnings de `search` y agrupación homogénea de warnings repetidos, y cubrirlas exhaustivamente con `UT-OUT-05` en `tests/test_warnings.py`.

## Alcance

- Crear `src/mailquery/warnings.py` (≤ 800 líneas, anidación ≤ 4, ancho ≤ 120):
  - Constantes `COSTLY_SCAN_MIN_READS = 150`, `COSTLY_SCAN_MIN_DURATION_MS = 3000`, `W_COSTLY_SCAN`.
  - Función `costly_scan_warning(scan: Mapping[str, Any]) -> str | None`: dispara cuando `scan.get("mode") == "text"` y (`messages_read >= 150` o `duration_ms >= 3000`), formateando `duration_ms / 1000` redondeado a 1 decimal (`W_COSTLY_SCAN: read <messages_read> bodies in <seconds> s; filter these results or use show UID instead of rescanning`).
  - Función `assemble_search_warnings(scope_warnings: Sequence[str], scan: Mapping[str, Any], *, truncated_warning: str | None = None, message_warnings: Sequence[str] = ()) -> list[str]`: construye la lista de warnings de `search` en el orden: `scope_warnings` → `truncated_warning` (si hay) → `costly_scan_warning(scan)` (si aplica) → `message_warnings`.
  - Función `group_warnings(warnings: Sequence[str], *, attachments: Sequence[Mapping[str, Any]] | None = None) -> list[str]`:
    - Si un código `W_*` aparece `N == 1` vez, conserva su texto exacto sin cambios.
    - Si aparece `N >= 2` veces, colapsa todas sus entradas en la posición de su primera aparición como `W_CODE (<N>): <item_1>, <item_2>, ..., <item_N>` sin tope fijo de ítems.
    - Extractores compactos por código según RF-100 (`W_SENDER_AUTH_FAILED`, `W_EXTERNAL_LINKS`, `W_SCRIPT_LINK`, `W_LONG_URL`, `W_NON_ASCII_DOMAIN`, `W_HIDDEN_CONTENT`, `W_REPLY_TO_MISMATCH`, `W_HTML_NO_TEXT`, `W_ATTACHMENTS_UNAVAILABLE`, `W_BODY_NOT_LOCAL`, `W_EMLX_MISSING`, `W_BODY_UNREADABLE`, `W_EMLX_CORRUPT`, `W_ATTACHMENT_ACTIVE_CONTENT` resolviendo `sanitized_name` desde `attachments` por `index`, `W_STORE_EXCLUDED`, y respaldo `<detalle>` para cualquier otro código repetido).
    - Para `W_BODY_UNREADABLE` y `W_EMLX_CORRUPT`, aplicar la regla `D-08` (`... in <uid>` y `... for uid <uid>...`).
  - Helper `warning_code(warning: Any) -> str` que extrae el código `W_*` tanto de formas individuales (`W_CODE: ...`) como agrupadas (`W_CODE (N): ...`).
- Crear `tests/test_warnings.py` (≤ 1.050 líneas) con el grupo `UT-OUT-05` (`UT-OUT-05.01`…`UT-OUT-05.09`).

## Fuera de alcance

- Conexión de `group_warnings()` en `src/mailquery/output.py` y actualización de tests legados (M02).
- Integración de `assemble_search_warnings()` en `src/mailquery/search.py` (M03).
- Documentación `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` (M04).
- Pruebas punta a punta multi-comando, `--max-bytes`, `--compact` y MCP (M05).
- Edición directa de documentos compartidos (`docs/tests/*`, `docs/changes/*`, `docs/prd/*`).

## Ámbito de escritura

- `src/mailquery/warnings.py` (nuevo)
- `tests/test_warnings.py` (nuevo)
- `docs/plan/warnings-costly-scan-grouping/M01-warnings-grouping.md`
- `docs/plan/warnings-costly-scan-grouping/evidence/M01.md`
- `docs/plan/warnings-costly-scan-grouping/work/M01-handoff.md`
- `docs/plan/warnings-costly-scan-grouping/work/M01-proposals.md`

## Especificación

Rangos de `docs/changes/warnings-costly-scan-grouping.md` en commit `cc41094`:

- `## Requerimiento` — `RF-99`: líneas 43–56.
- `## Requerimiento` — `RF-100`: líneas 58–79.
- `### Contrato de salida`: líneas 81–120.
- `## Criterios de aceptación` — `AC-142`, `AC-143`: líneas 138–140.

## Puntos de entrada en el código

En commit `cc41094` (solo lectura, para alinear extractores con los textos emitidos):

- `src/mailquery/output.py`: constantes `W_*` (líneas 1756–1768) y `content_warnings` (líneas 1773–1808).
- `src/mailquery/attachments/__init__.py`: `W_ATTACHMENT_ACTIVE_CONTENT` (líneas 103–105).
- `src/mailquery/cli.py`: `_run_attachment` (líneas 2003–2118; construcción de `attachments` y `warnings` en su tramo final).
- `src/mailquery/search.py`: `_message_warning_uid` (líneas 1997–2023), `_store_excluded_warning` (líneas 2788–2792).
- `src/mailquery/backends/apple_mail.py` (líneas 953–985), `src/mailquery/backends/outlook.py` (líneas 143–148, 1302–1316, 2363), `src/mailquery/emlx.py` (líneas 135–190, 502).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03:** Alojar `W_COSTLY_SCAN`, `assemble_search_warnings()` y `group_warnings()` en `src/mailquery/warnings.py`.
- **D-04:** Escribir los tests unitarios en el archivo nuevo `tests/test_warnings.py`.
- **D-05:** Resolver `sanitized_name` de `W_ATTACHMENT_ACTIVE_CONTENT` a partir de `attachments` por `index` al agrupar `N >= 2` ocurrencias, manteniendo intacto `N == 1` y usando `attachment <index>` como respaldo si el índice no está en `attachments`.
- **D-06:** `assemble_search_warnings()` coloca `W_COSTLY_SCAN` tras `scope_warnings` y `W_RESULTS_TRUNCATED`, y antes de cualquier warning de cuerpo/contenido.
- **D-08:** Para `W_BODY_UNREADABLE` y `W_EMLX_CORRUPT`: en formas `... in <uid>`, `<motivo>` es el texto previo a ` in <uid>`; en formas `... for uid <uid>...`, se extrae `<uid>` tras `for uid ` y `<motivo>` resulta de quitar `for uid <uid>` y colapsar espacios múltiples.

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Implementar `src/mailquery/warnings.py` (`costly_scan_warning`, `assemble_search_warnings`, `group_warnings`, extractores y `warning_code`) | ✅ |
| 2 | Implementar `UT-OUT-05.01`…`UT-OUT-05.09` en `tests/test_warnings.py` y ejecutar caso por caso | ✅ |
| 3 | Correr suite completa, medir cobertura de `warnings.py`, redactar evidencia y propuestas | ✅ |

## Pruebas

- Nuevo grupo **`UT-OUT-05`** en `tests/test_warnings.py` (siguiente ID libre de `UT-OUT`, tras `UT-OUT-04` en `docs/tests/log-output.md`):
  - `UT-OUT-05.01`: `N == 1` conserva cada warning sin cambios (`W_CODE: detalle`).
  - `UT-OUT-05.02`: `W_SENDER_AUTH_FAILED` con `N >= 2` ⇒ `W_SENDER_AUTH_FAILED (<N>): <uid1> (<r1>), <uid2> (<r2>)`.
  - `UT-OUT-05.03`: `W_EXTERNAL_LINKS`, `W_SCRIPT_LINK`, `W_LONG_URL`, `W_NON_ASCII_DOMAIN`, `W_HIDDEN_CONTENT` con `N >= 2` ⇒ `W_CODE (<N>): <uid1> (<n1>), <uid2> (<n2>)`.
  - `UT-OUT-05.04`: `W_REPLY_TO_MISMATCH`, `W_HTML_NO_TEXT`, `W_ATTACHMENTS_UNAVAILABLE`, `W_BODY_NOT_LOCAL`, `W_EMLX_MISSING` con `N >= 2` ⇒ `W_CODE (<N>): <uid1>, <uid2>`.
  - `UT-OUT-05.05`: `W_BODY_UNREADABLE` y `W_EMLX_CORRUPT` (formas `... in <uid>` y `... for uid <uid>...`, incluido S/MIME, según D-08) con `N >= 2` ⇒ `W_CODE (<N>): <uid1> (<motivo1>), <uid2> (<motivo2>)`.
  - `UT-OUT-05.06`: orden por primera aparición intercalando códigos agrupados y únicos; sin tope artificial (p. ej. 25 ítems listados completos).
  - `UT-OUT-05.07`: código desconocido repetido ⇒ `W_UNKNOWN (<N>): <detalle1>, <detalle2>`; `warning_code()` sobre formas individuales y agrupadas.
  - `UT-OUT-05.08`: `W_ATTACHMENT_ACTIVE_CONTENT` con `N >= 2` y `attachments` ⇒ `W_ATTACHMENT_ACTIVE_CONTENT (<N>): <sanitized_name_1> (<motivo_1>), ...`; un solo adjunto conserva el formato individual; respaldo si falta `index`.
  - `UT-OUT-05.09`: `W_STORE_EXCLUDED` con `N >= 2` (con ruta y sin ruta) ⇒ `W_STORE_EXCLUDED (<N>): <store_1> (<reason_1>), ...`; `costly_scan_warning()` en bordes `149`/`150` y `2999`/`3000`, redondeo a 1 decimal, y `assemble_search_warnings()` respetando orden.
- Comando del grupo: `python -B -m unittest discover -s tests -t . -k ut_out_05`

## Documentación

Ninguna (cubierta en M04).

## Actualizaciones de la especificación

Proponer en `work/M01-proposals.md`:

- Filas de `docs/tests/log-output.md` para `UT-OUT-05`.
- Actualización de `docs/tests/acceptance-matrix.md` para `AC-142` y `AC-143` (parte unitaria).

## Puertas

- Grupo solo: `python -B -m unittest discover -s tests -t . -k ut_out_05` (exit 0).
- Suite completa en log (según `RULES.md`): cero fallos nuevos respecto a la línea base.
- Cobertura en `src/mailquery/warnings.py` ≥ 90 %.
- `git diff --check feature/warnings-costly-scan-grouping-batch-1...HEAD` sin salida; `src/mailquery/warnings.py` ≤ 800 líneas y `tests/test_warnings.py` ≤ 1.050 líneas.

## Evidencia

Los puntos de la sección "Evidencia" de `RULES.md`, más: conteo exacto de líneas de `src/mailquery/warnings.py` y `tests/test_warnings.py`.

## Definición de Hecho

- `src/mailquery/warnings.py` creado dentro de los topes de `CLAUDE.md` y sin referencias a documentos de plan/PRD en comentarios.
- `UT-OUT-05.01`…`UT-OUT-05.09` en verde y suite completa sin regresiones.
- Evidencia en `evidence/M01.md` y propuestas en `work/M01-proposals.md` commiteadas.

## Registro de progreso

**Tabla: Registro de progreso de M01**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-03 | 3 | M01 completa: `UT-OUT-05` con 18 tests en verde, suite de 2126 tests con los 16 fallos conocidos de `test_smoke.py`, cobertura 100 % de `warnings.py`. |
