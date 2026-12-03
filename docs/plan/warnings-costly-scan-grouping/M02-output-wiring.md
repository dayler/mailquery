# M02 — Conexión de agrupación en `output.py` y ajuste de tests legados

- **Especificación:** `docs/changes/warnings-costly-scan-grouping.md` (contribuye sin completarla solo).
- **Ola / lote:** 2 / 1. **Rama de lote:** `feature/warnings-costly-scan-grouping-batch-1`. **Rama de milestone:** `feature/warnings-costly-scan-grouping-m02`, creada desde el tip de la rama de lote.
- **Commit base:** `721efba`. **Línea base de suite:** `Ran 2126 tests`, `FAILED (failures=14, errors=2, skipped=10)`; los 16 fallos/errores están en `tests/test_smoke.py` (`E_PERMISSION`, macOS sin Full Disk Access); 0 fallos fuera de `test_smoke.py`. El grupo `ut_out_05` pasa 18/18. M01 ya está fusionado en esta rama: `src/mailquery/warnings.py` aporta `group_warnings(warnings, *, attachments=None)`.
- **Depende de:** M01 (usa `group_warnings` de `src/mailquery/warnings.py`). **Usado por:** M03, M05.
- **ACs:** AC-142 (punto único en `build_success_envelope()`), AC-143 (paso de `attachments` al agrupador), AC-144 (agrupación aplicada antes de serializar/medir `--max-bytes`).

## Objetivo

Conectar `group_warnings()` dentro de `build_success_envelope()` en `src/mailquery/output.py` (después de `sanitize_text()`, sin aumentar el número de líneas de `output.py`) y actualizar únicamente las aserciones de tests existentes que esperaban warnings repetidos sin agrupar.

## Alcance

- En `src/mailquery/output.py` (1.915 líneas totales en `cc41094`, **no puede crecer**):
  - Importar `group_warnings` desde `mailquery.warnings`.
  - En `build_success_envelope()`, aplicar `group_warnings([sanitize_text(str(w)) for w in ...], attachments=merged.get("attachments"))` antes de devolver `merged`.
  - Verificar que `src/mailquery/output.py` queda en ≤ 1.915 líneas totales.
- Verificar `build_success_envelope()` ejecutando `tests.test_output` y `tests.test_warnings` sin editar `tests/test_warnings.py`.
- Correr la suite completa para identificar exactamente qué tests existentes fallan por esperar `N >= 2` entradas separadas del mismo código en una sola respuesta (p. ej. `UT-ACT-05` en `tests/test_active_content.py` líneas 452–454), y actualizar **solo** esas aserciones en los archivos del ámbito de escritura sin incrementar líneas en archivos por encima de 1.050 líneas. Si fallara algún archivo fuera del ámbito de escritura, detener y entregar fuera de alcance al orquestador según `CLAUDE.md`.

## Fuera de alcance

- Cambios en `src/mailquery/warnings.py` (M01) o `src/mailquery/search.py` (M03).
- Documentación `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` (M04).
- Nuevos tests E2E de agrupación, `--max-bytes`, `--compact` y MCP (M05).
- Edición directa de `docs/tests/*`, `docs/changes/*`, `docs/prd/*`.

## Ámbito de escritura

- `src/mailquery/output.py`
- Solo si sus aserciones fallan por la agrupación: `tests/test_active_content.py`, `tests/test_content_wiring.py`, `tests/test_outlook.py`, `tests/test_search.py`, `tests/test_cli.py`
- `docs/plan/warnings-costly-scan-grouping/M02-output-wiring.md`
- `docs/plan/warnings-costly-scan-grouping/evidence/M02.md`
- `docs/plan/warnings-costly-scan-grouping/work/M02-handoff.md`
- `docs/plan/warnings-costly-scan-grouping/work/M02-proposals.md`

## Especificación

Rangos de `docs/changes/warnings-costly-scan-grouping.md` en commit `cc41094`:

- `## Requerimiento` — `RF-100` (punto único en `build_success_envelope()` y orden respecto a A2 y `--max-bytes`): líneas 58–79.
- `## Criterios de aceptación` — `AC-142`, `AC-143`, `AC-144`: líneas 138–142.

## Puntos de entrada en el código

En commit `cc41094` (si la línea cambió, localizar por nombre):

- `src/mailquery/output.py`: `build_success_envelope` (línea 1859).
- `src/mailquery/warnings.py`: `group_warnings` (creado en M01).
- `tests/test_active_content.py`: `UT-ACT-05` (líneas 419–533; la aserción con dos `W_ATTACHMENT_ACTIVE_CONTENT` se localiza por nombre).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03:** Mantener `src/mailquery/output.py` en ≤ 1.915 líneas totales (crecimiento ≤ 0).
- **D-05:** Pasar `attachments=merged.get("attachments")` a `group_warnings()` desde `build_success_envelope()`.

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Conectar `group_warnings()` en `build_success_envelope()` (`src/mailquery/output.py`) sin incrementar líneas | ✅ |
| 2 | Ejecutar tests de salida, contenido activo y contenido no confiable; actualizar aserciones legadas rotas por agrupación dentro del ámbito de escritura | ✅ |
| 3 | Correr suite completa, verificar conteos de líneas y cobertura de `output.py`, redactar evidencia y propuestas | 🟡 (fallo fuera de alcance) |

## Pruebas

- Sin casos nuevos (las primitivas están en `UT-OUT-05` de M01 y la integración E2E en `UT-OUT-06` de M05).
- Comandos de verificación dirigida:
  - `python -B -m unittest tests.test_output tests.test_warnings tests.test_active_content tests.test_content_wiring`
  - Suite completa al log según `RULES.md`.

## Documentación

Ninguna (cubierta en M04).

## Actualizaciones de la especificación

Proponer en `work/M02-proposals.md`:

- Marcas `[por actualizar]` y nuevo texto `Verifica` en `docs/tests/` para cualquier caso legado cuya aserción haya cambiado por la agrupación (p. ej. `UT-ACT-05` en `docs/tests/attachments-engine.md`).

## Puertas

- Tests dirigidos en verde (exit 0).
- Suite completa en log (según `RULES.md`): cero fallos nuevos respecto a la línea base.
- Cobertura en `src/mailquery/output.py,src/mailquery/warnings.py` ≥ 85 %.
- `git diff --check feature/warnings-costly-scan-grouping-batch-1...HEAD` sin salida.
- Conteo exacto de líneas (incluyendo líneas en blanco): `src/mailquery/output.py` ≤ 1.915 y ningún archivo de test legado > 1.050 líneas tocado ha crecido.

## Evidencia

Los puntos de la sección "Evidencia" de `RULES.md`, más: tabla con conteo exacto de líneas antes/después de `src/mailquery/output.py` y cada archivo de test modificado, y lista exacta de casos legados actualizados.

## Definición de Hecho

- `build_success_envelope()` agrupa warnings saneados en todos los comandos de éxito sin aumentar las líneas de `output.py`.
- Toda la suite pasa sin regresiones respecto a la línea base.
- Evidencia en `evidence/M02.md` y propuestas en `work/M02-proposals.md` commiteadas.

## Registro de progreso

**Tabla: Registro de progreso de M02**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-03 | 1 | `group_warnings` conectado tras `sanitize_text` con `attachments=merged.get("attachments")`; `output.py` 1915 → 1915 líneas. |
| 2026-12-03 | 2 | Aserciones legadas actualizadas en los cuatro archivos del ámbito que fallaban; grupos dirigidos en verde. |
| 2026-12-03 | 3 | Suite 2126 tests; único fallo nuevo `UT-MD-09.02` en `tests/test_multidriver.py`, fuera de alcance; cobertura 96.1 % / 100 %. |
| 2026-12-03 | Integración (orquestador) | Corregido `tests/test_multidriver.py::UT-MD-09.02` (fuera del ámbito del subagente) para aceptar la forma agrupada `W_EMLX_MISSING (2): graph:P1, ...` y la individual; el archivo pasa de 1597 a 1596 líneas (no crece). Las propuestas de catálogo (`work/M02-proposals.md`) se aplican en la conciliación de la Fase 3. |
