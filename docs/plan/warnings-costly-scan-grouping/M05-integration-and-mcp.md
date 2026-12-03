# M05 — Integración de agrupación, `--max-bytes`, `--compact` y paridad MCP

- **Especificación:** `docs/changes/warnings-costly-scan-grouping.md` (completa la verificación funcional y de paridad de la unidad junto con M04).
- **Ola / lote:** 4 / 2. **Rama de lote:** `feature/warnings-costly-scan-grouping-batch-2`. **Rama de milestone:** `feature/warnings-costly-scan-grouping-m05`, creada desde el tip de la rama de lote.
- **Commit base:** `09a428d`. **Línea base de suite:** `Ran 2136 tests`, `FAILED (failures=14, errors=2, skipped=10)`; los 16 fallos/errores están todos en `tests/test_smoke.py` (`E_PERMISSION`, macOS sin Full Disk Access); 0 fallos fuera de `test_smoke.py`. M01-M03 ya están fusionados: `build_success_envelope()` agrupa warnings y `search` emite `W_COSTLY_SCAN` en todas las variantes.
- **Depende de:** M02 (agrupación en `build_success_envelope()`), M03 (emisión de `W_COSTLY_SCAN` en `search.py`). **Usado por:** —.
- **ACs:** AC-142 (extremo a extremo en `search`/`new`/`show`, incluido `--limit`), AC-143 (extremo a extremo en `attachment` y `mailboxes`), AC-144 (`--max-bytes N` en `search` plano y `--group-by`, `new` y `show`), AC-145 (paridad en `--compact` y servidor MCP `mailquery mcp serve`).

## Objetivo

Verificar de punta a punta mediante CLI y servidor MCP la agrupación homogénea de warnings, la interacción con `--limit` y `--max-bytes` (incluyendo grupos omitidos), la salida con `--compact` y la paridad MCP con `W_COSTLY_SCAN` y warnings agrupados mediante `UT-OUT-06` y `UT-MCP-23` en `tests/test_warnings_integration.py`, e incrementar la versión pre-release alpha (`3.0.0a5` → `3.0.0a6`) en `src/mailquery/__init__.py`.

## Alcance

- Crear `tests/test_warnings_integration.py` (≤ 1.050 líneas) con:
  - Grupo **`UT-OUT-06`** (`UT-OUT-06.01`…`UT-OUT-06.10`):
    - Agrupación punta a punta vía `cli.main` en `search` (verificando también que elementos omitidos por `--limit` no suman a `<N>` ni aparecen en los ítems), `new` y `show` (verificando también el tope de 60.000 caracteres y formas `for uid` según D-08) con `N >= 2` mensajes repetidos (`W_SENDER_AUTH_FAILED`, `W_EXTERNAL_LINKS`, warnings de cuerpo) y `N == 1` (`W_REPLY_TO_MISMATCH`), orden de primera aparición y ausencia de tope artificial.
    - Agrupación punta a punta en `attachment` con `N >= 2` adjuntos con contenido activo (`W_ATTACHMENT_ACTIVE_CONTENT (<N>): <sanitized_name_1> (<motivo_1>), ...`).
    - Agrupación punta a punta en `mailboxes` y `search` con `N >= 2` stores excluidos (`W_STORE_EXCLUDED (<N>): <store_1> (<reason_1>), ...`).
    - Interacción con `--max-bytes N` en `search --max-bytes N`, `search --group-by ... --max-bytes N`, `new --max-bytes N` y `show --max-bytes N`: agrupación calculada exclusivamente sobre elementos entregados (mensajes o grupos omitidos no suman a `<N>` ni aparecen en los ítems), tamaño UTF-8 serializado ≤ `N` midiendo la forma agrupada definitiva, y conservación de `W_COSTLY_SCAN` en `search --text --max-bytes N` (plano y agrupado).
    - Paridad de `mailquery --compact` frente a la CLI estándar (warnings parseados idénticos con `W_COSTLY_SCAN` y códigos agrupados).
  - Grupo **`UT-MCP-23`** (`UT-MCP-23.01`…`UT-MCP-23.02`):
    - Invocación real a través de `mailquery mcp serve` (`tools/call` de `search`) verificando que el JSON parseado de `warnings[]` con `W_COSTLY_SCAN` y warnings agrupados es idéntico al de la CLI estándar.
    - Verificación en MCP (`tools/call` de `show` o `mailboxes`) con warnings agrupados idénticos al CLI estándar.
- Incrementar la versión pre-release alpha en `src/mailquery/__init__.py` de `"3.0.0a5"` a `"3.0.0a6"` (solo la línea `__version__`, según `docs/changes/PROTOCOLO.md` §Pre-release; sin cambios en PRD ni documentos consumidores).
- Si alguna prueba de integración descubre un fallo en `src/` (fuera de `__version__`), detenerse y devolver fuera de alcance al orquestador nombrando archivo y corrección.

## Fuera de alcance

- Modificaciones de lógica en `src/` (M01, M02, M03); en `src/` solo se actualiza `__version__` en `src/mailquery/__init__.py`.
- Documentación de usuario y skill (M04).
- Edición directa de documentos compartidos (`docs/tests/*`, `docs/changes/*`, `docs/prd/*`).

## Ámbito de escritura

- `src/mailquery/__init__.py` (solo `__version__`: `"3.0.0a5"` → `"3.0.0a6"`)
- `tests/test_warnings_integration.py` (nuevo)
- `docs/plan/warnings-costly-scan-grouping/M05-integration-and-mcp.md`
- `docs/plan/warnings-costly-scan-grouping/evidence/M05.md`
- `docs/plan/warnings-costly-scan-grouping/work/M05-handoff.md`
- `docs/plan/warnings-costly-scan-grouping/work/M05-proposals.md`

## Especificación

Rangos de `docs/changes/warnings-costly-scan-grouping.md` en commit `cc41094`:

- `### Contrato de salida`: líneas 81–120.
- `## Criterios de aceptación` — `AC-142`, `AC-143`, `AC-144`, `AC-145`: líneas 138–144.

## Puntos de entrada en el código

En commit `cc41094` (solo lectura, para reutilizar fixtures/helpers de test):

- `tests/test_active_content.py`: `AttachmentTestBase`, `active_content_samples` y el grupo `UT-ACT-05` (localizar los helpers por nombre; `UT-ACT-05` en las líneas 419–533).
- `tests/test_content_wiring.py`: helpers de fixtures de contenido no confiable (mensajes con `Authentication-Results`, URLs y `Reply-To`).
- `tests/test_outlook.py`: helpers de stores excluidos (`W_STORE_EXCLUDED`, líneas 3556–3600, 3797–3850).
- `tests/test_mcp_server.py`: helpers de arranque e invocación `tools/call` de `mailquery mcp serve`.
- `src/mailquery/cli.py`: `main` y `_show_call` (líneas 773 y 1182).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04:** Colocar `UT-OUT-06` y `UT-MCP-23` en el archivo nuevo `tests/test_warnings_integration.py` para no hacer crecer `tests/test_integration.py` ni `tests/test_mcp_server.py`.
- **D-08:** Verificar en `show` multi-uid la extracción de `<motivo>` para `W_BODY_UNREADABLE` y `W_EMLX_CORRUPT` (`... in <uid>` y `... for uid <uid>...`).
- **D-09:** Incrementar `__version__` en `src/mailquery/__init__.py` de `"3.0.0a5"` a `"3.0.0a6"`. Nota local: `test_tc_06_02_version_matches_metadata_and_entry_points_resolve` falla en intérpretes del host con una distribución previa de `mailquery` instalada; localmente se verifica el resto de `tests.test_packaging` (incluido `test_tc_06_01` y `test_tc_06_03`) y `test_tc_06_02` queda validado en CI (sin distribución previa instalada).

## Partes de ejecución

Este milestone se ejecuta en dos partes secuenciales en el mismo worktree y rama, para respetar los límites de telemetría (`tool-call-budget` 100 y `peak-context-tokens` 150.000):

- **Parte A:** crear `tests/test_warnings_integration.py` e implementar `UT-OUT-06.01`…`UT-OUT-06.05` (agrupación E2E en `search` con `--limit`, `new`, `show`, `attachment`, `mailboxes`). Cierra con `-k ut_out_06` en verde para esos casos.
- **Parte B:** añadir `UT-OUT-06.06`…`UT-OUT-06.10` (`--max-bytes` y `--compact`), `UT-MCP-23.01`…`.02` (paridad MCP), incrementar `__version__` a `3.0.0a6` y ejecutar las puertas finales (resto de fases 2–4).

## Fases

**Tabla: Fases de M05**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Implementar `UT-OUT-06.01`…`UT-OUT-06.05` (agrupación E2E en `search` con `--limit`, `new`, `show`, `attachment`, `mailboxes`) | ✅ |
| 2 | Implementar `UT-OUT-06.06`…`UT-OUT-06.10` (`--max-bytes` en `search` plano y `--group-by`, `new`, `show` y paridad `--compact`) | ✅ |
| 3 | Implementar `UT-MCP-23.01`…`UT-MCP-23.02` (paridad de `warnings[]` en servidor MCP) e incrementar `__version__` a `3.0.0a6` en `src/mailquery/__init__.py` | ✅ |
| 4 | Ejecutar `test_packaging.py`, `test_readonly.py`, suite completa, redactar evidencia y propuestas | ✅ |

## Pruebas

- Nuevo grupo **`UT-OUT-06`** en `tests/test_warnings_integration.py` (siguiente ID libre de `UT-OUT`, tras `UT-OUT-05` de M01):
  - `UT-OUT-06.01`: `search` E2E con 3 mensajes `W_SENDER_AUTH_FAILED`, 2 mensajes `W_EXTERNAL_LINKS` y 1 mensaje `W_REPLY_TO_MISMATCH` ⇒ `warnings[]` agrupado en orden de primera aparición y `N == 1` sin agrupar; con `--limit` menor, los mensajes omitidos no suman a `<N>` ni aparecen en los ítems.
  - `UT-OUT-06.02`: `new` E2E con `N >= 2` warnings de mensaje repetidos ⇒ agrupados con formato RF-100.
  - `UT-OUT-06.03`: `show` con varios `uid` y `N >= 2` warnings de mensaje/cuerpo repetidos (incluidas formas `for uid` de D-08) ⇒ agrupados; si se corta por tope de 60.000 caracteres, los omitidos no aparecen en los ítems.
  - `UT-OUT-06.04`: `attachment` E2E con 2+ adjuntos con contenido activo ⇒ una entrada `W_ATTACHMENT_ACTIVE_CONTENT (<N>): <sanitized_name_1> (<motivo_1>), ...`.
  - `UT-OUT-06.05`: `mailboxes` (y `search`) E2E con 2+ stores excluidos ⇒ una entrada `W_STORE_EXCLUDED (<N>): <store_1> (<reason_1>), ...`.
  - `UT-OUT-06.06`: `search --text --max-bytes N` plano con `W_COSTLY_SCAN` y mensajes repetidos omitidos ⇒ los omitidos no suman a `<N>` ni aparecen en la lista, el tamaño UTF-8 real ≤ `N` y `W_COSTLY_SCAN` se conserva.
  - `UT-OUT-06.07`: `new --max-bytes N` con mensajes repetidos omitidos ⇒ solo los entregados entran en el grupo y el tamaño UTF-8 real ≤ `N`.
  - `UT-OUT-06.08`: `show --max-bytes N` con varios `uid` ⇒ solo los mensajes entregados en `messages[]` entran en los warnings agrupados y el tamaño UTF-8 real ≤ `N`.
  - `UT-OUT-06.09`: `mailquery --compact` emite exactamente la misma lista `warnings[]` (tras `json.loads`) que la CLI estándar con `W_COSTLY_SCAN` y warnings agrupados.
  - `UT-OUT-06.10`: `search --text --group-by from --max-bytes N` con grupos omitidos ⇒ los grupos omitidos no suman a `<N>` ni aportan ítems a los warnings agrupados, el tamaño UTF-8 real ≤ `N` y `W_COSTLY_SCAN` se conserva.
- Nuevo grupo **`UT-MCP-23`** en `tests/test_warnings_integration.py` (siguiente ID libre de `UT-MCP`, tras `UT-MCP-22` en `docs/tests/mcp-server.md`):
  - `UT-MCP-23.01`: `mailquery mcp serve` (`tools/call` de `search`) devuelve `warnings[]` parseado idéntico al CLI estándar con `W_COSTLY_SCAN` y warnings agrupados.
  - `UT-MCP-23.02`: `mailquery mcp serve` (`tools/call` de `show` o `mailboxes`) devuelve `warnings[]` agrupado idéntico al CLI estándar.
- Comandos de los grupos:
  - `python -B -m unittest discover -s tests -t . -k ut_out_06`
  - `python -B -m unittest discover -s tests -t . -k ut_mcp_23`

## Documentación

Ninguna (cubierta en M04).

## Actualizaciones de la especificación

Proponer en `work/M05-proposals.md`:

- Filas de `docs/tests/log-output.md` (`UT-OUT-06`), `docs/tests/mcp-server.md` (`UT-MCP-23`) y `docs/tests/acceptance-matrix.md` (`AC-142`…`AC-145`).
- Propuesta de estado `implementado` en la tabla de conciliación (`RC-01`…`RC-08`) y en los documentos consumidores restantes (`docs/tests/TEST-CATALOG.md`, `docs/tests/acceptance-matrix.md`, `docs/tests/search.md`, `docs/tests/log-output.md` — señalando D-02 respecto a `docs/tests/output.md`).

## Puertas

- Grupos solos:
  - `python -B -m unittest discover -s tests -t . -k ut_out_06` (exit 0).
  - `python -B -m unittest discover -s tests -t . -k ut_mcp_23` (exit 0).
- Gate de empaquetado/versión: `python -B -m unittest tests.test_packaging` (exit 0 en intérpretes sin `mailquery` preinstalado; si el intérprete del host tiene una distribución anterior instalada, solo se admite el fallo conocido de `test_tc_06_02_version_matches_metadata_and_entry_points_resolve`, pasando `test_tc_06_01`, `test_tc_06_03` y el resto del módulo, con `test_tc_06_02` verificado en CI).
- Gate de solo lectura: `python -B -m unittest tests.test_readonly` (exit 0).
- Suite completa en log (según `RULES.md`): cero fallos nuevos respecto a la línea base (salvo el fallo conocido de `test_tc_06_02_version_matches_metadata_and_entry_points_resolve` si el intérprete del host tiene una distribución previa de `mailquery` instalada, verificado en CI).
- `git diff --check feature/warnings-costly-scan-grouping-batch-2...HEAD` sin salida.

## Evidencia

Los puntos de la sección "Evidencia" de `RULES.md`, más: salida de `tests/test_readonly.py` y conteo exacto de líneas de `tests/test_warnings_integration.py` (≤ 1.050).

## Definición de Hecho

- `UT-OUT-06.01`…`UT-OUT-06.10` y `UT-MCP-23.01`…`UT-MCP-23.02` en verde.
- `__version__` en `src/mailquery/__init__.py` actualizado a `"3.0.0a6"` y gate de `tests.test_packaging` cumplido (sin fallos nuevos fuera del fallo conocido de `test_tc_06_02` si hay distribución previa en el host).
- `tests/test_readonly.py` y suite completa sin regresiones.
- Evidencia en `evidence/M05.md` y propuestas en `work/M05-proposals.md` commiteadas.

## Registro de progreso

**Tabla: Registro de progreso de M05**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-03 | A | Creado `tests/test_warnings_integration.py` con `UT-OUT-06.01`…`.05`; `-k ut_out_06` en verde (`Ran 5 tests`). Commit `5a480ad`. |
| 2026-12-03 | B | `UT-OUT-06.06`…`.10` y `UT-MCP-23.01`…`.02` en verde (`Ran 10 tests`, `Ran 2 tests`); `__version__` a `3.0.0a6`; empaquetado, solo lectura, suite (2148 pruebas, mismos 16 fallos de `test_smoke`) y cobertura (94,4 %). |
