# M03 — Emisión de `W_COSTLY_SCAN` en `search.py` y pruebas `UT-SR-30`

- **Especificación:** `docs/changes/warnings-costly-scan-grouping.md` (contribuye sin completarla solo).
- **Ola / lote:** 3 / 1. **Rama de lote:** `feature/warnings-costly-scan-grouping-batch-1`. **Rama de milestone:** `feature/warnings-costly-scan-grouping-m03`, creada desde el tip de la rama de lote.
- **Commit base:** `6da1e83`. **Línea base de suite:** `Ran 2126 tests`, `FAILED (failures=14, errors=2, skipped=10)`; los 16 fallos/errores están en `tests/test_smoke.py` (`E_PERMISSION`, macOS sin Full Disk Access), 0 fallos fuera de `test_smoke.py`.
- **Depende de:** M01 (usa `assemble_search_warnings`, `COSTLY_SCAN_MIN_READS`, `COSTLY_SCAN_MIN_DURATION_MS` de `src/mailquery/warnings.py`), M02 (agrupación conectada en `output.py`). **Usado por:** M05.
- **ACs:** AC-140 (emisión, umbrales, formato, posición, negativos y paridad macOS/Windows/plugin), AC-141 (sin cooldown, sin estado en `~/.mailquery/`, `[search.hints]` ⇒ `E_CONFIG_INVALID`).

## Objetivo

Conectar `assemble_search_warnings()` en las tres variantes de `search` (`search` plano, `--group-by` y `--count`) dentro de `src/mailquery/search.py` sin aumentar el número total de líneas del archivo, y cubrir AC-140 y AC-141 con `UT-SR-30`.

## Alcance

- En `src/mailquery/search.py` (3.392 líneas totales en `cc41094`, **no puede crecer**):
  - Importar `assemble_search_warnings` desde `mailquery.warnings`.
  - Mantener separados `scope_warnings` y `scan_warnings` (los avisos de lectura de cuerpo de `_scan_bodies` cuando `loads_body` es verdadero) para que `W_COSTLY_SCAN` quede siempre después de `scope_warnings` y `W_RESULTS_TRUNCATED`, y antes de cualquier warning de cuerpo o contenido (D-06).
  - Usar `assemble_search_warnings(...)` en:
    1. `run_search()` con `count=True`.
    2. `run_search()` plano (`_standard_payload` y `_cut_payload` de `--max-bytes`).
    3. `_grouped_search()` (`_standard_payload` y `_cut_payload` de `--max-bytes`).
  - Verificar que `src/mailquery/search.py` queda en ≤ 3.392 líneas totales.
- Crear `tests/test_warnings_search.py` (≤ 1.050 líneas) con el grupo `UT-SR-30` (`UT-SR-30.01`…`UT-SR-30.10`).

## Fuera de alcance

- Cambios en `src/mailquery/warnings.py` (M01) o `src/mailquery/output.py` (M02).
- Cambios en `config.py`, `state.py`, `cli.py`, `mcp_server.py` o drivers (RF-99 no añade claves de config, estado ni cambios de protocolo).
- Documentación `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` (M04).
- Pruebas punta a punta de agrupación multi-comando, `--max-bytes` agrupado, `--compact` y MCP (M05).

## Ámbito de escritura

- `src/mailquery/search.py`
- `tests/test_warnings_search.py` (nuevo)
- `docs/plan/warnings-costly-scan-grouping/M03-costly-scan.md`
- `docs/plan/warnings-costly-scan-grouping/evidence/M03.md`
- `docs/plan/warnings-costly-scan-grouping/work/M03-handoff.md`
- `docs/plan/warnings-costly-scan-grouping/work/M03-proposals.md`

## Especificación

Rangos de `docs/changes/warnings-costly-scan-grouping.md` en commit `cc41094`:

- `## Requerimiento` — `RF-99`: líneas 43–56.
- `### Contrato de salida`: líneas 81–120.
- `## Criterios de aceptación` — `AC-140`, `AC-141`: líneas 134–136.

## Puntos de entrada en el código

En commit `cc41094` (si la línea cambió, localizar por nombre):

- `src/mailquery/warnings.py`: `assemble_search_warnings`, `costly_scan_warning`, `COSTLY_SCAN_MIN_READS`, `COSTLY_SCAN_MIN_DURATION_MS` (creados en M01).
- `src/mailquery/search.py`: `run_search` (línea 559; los bloques `--count`, `scan_warnings`, `_standard_payload` y `_cut_payload` se localizan por nombre dentro de la función), `_grouped_search` (línea 2173; `_standard_payload`/`_cut_payload` por nombre), `_scan_dict` (línea 3225).
- `src/mailquery/config.py`: validación estricta de tablas desconocidas (`_unknown_top_level` en la línea 368, invocado en la 347; `[search]` con claves desconocidas rechazado en la 523, solo lectura para verificar `[search.hints]` ⇒ `E_CONFIG_INVALID`).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03:** Mantener `src/mailquery/search.py` en ≤ 3.392 líneas totales (crecimiento ≤ 0), delegando el ensamblaje en `assemble_search_warnings()` de `src/mailquery/warnings.py`.
- **D-04:** Escribir `UT-SR-30` en el archivo nuevo `tests/test_warnings_search.py` para no hacer crecer `tests/test_search.py`.
- **D-06:** Colocar `W_COSTLY_SCAN` después de `scope_warnings` y `W_RESULTS_TRUNCATED`, y antes de cualquier warning de cuerpo o contenido (`scan_warnings`, `body_warnings`, `row_warnings`, `group_warnings`).

## Fases

**Tabla: Fases de M03**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Integrar `assemble_search_warnings()` en `run_search()` (plano y `--count`) y `_grouped_search()` respetando orden de warnings y tope de líneas de `search.py` | ✅ |
| 2 | Implementar `UT-SR-30.01`…`UT-SR-30.10` en `tests/test_warnings_search.py` y ejecutar caso por caso | ✅ |
| 3 | Correr suite completa, medir cobertura de `search.py`/`warnings.py`, redactar evidencia y propuestas | ✅ |

## Pruebas

- Nuevo grupo **`UT-SR-30`** en `tests/test_warnings_search.py` (siguiente ID libre de `UT-SR`, tras `UT-SR-29` en `docs/tests/search.md`):
  - `UT-SR-30.01`: `search --text` plano con `messages_read == 150` (y `duration_ms < 3000`) emite `W_COSTLY_SCAN` exacto; con `149` y `< 3000` ms no lo emite.
  - `UT-SR-30.02`: `search --text` plano con `duration_ms >= 3000` (simulando `time.perf_counter`, con `messages_read < 150`) emite `W_COSTLY_SCAN` con `<seconds>` redondeado a 1 decimal; con `2999` ms no lo emite.
  - `UT-SR-30.03`: `search --text --group-by from` y `search --text --count` emiten `W_COSTLY_SCAN` cuando se supera cualquiera de los dos umbrales.
  - `UT-SR-30.04`: orden de warnings en `search --text`: `scope_warnings` → `W_RESULTS_TRUNCATED` → `W_COSTLY_SCAN` → warnings de cuerpo/contenido (incluido con `--fields snippet` y con `--max-bytes`).
  - `UT-SR-30.05`: negativo `scan.mode == "metadata"` (sin `--text`) con `duration_ms >= 3000` ⇒ nunca emite `W_COSTLY_SCAN`.
  - `UT-SR-30.06`: negativos en `new`, `show`, `attachment`, `mailboxes` y `doctor` ⇒ nunca emiten `W_COSTLY_SCAN`.
  - `UT-SR-30.07`: paridad en el doble de Outlook (Windows) con `search --text` superando umbral.
  - `UT-SR-30.08`: paridad con un plugin falso en `search --text` superando umbral.
  - `UT-SR-30.09`: dos invocaciones consecutivas de `search --text` por encima del umbral emiten `W_COSTLY_SCAN` en ambas y no crean ni modifican `state.json` ni archivos de historial en `~/.mailquery/`.
  - `UT-SR-30.10`: añadir `[search.hints]` en `config.toml` falla con `E_CONFIG_INVALID` (exit 2).
- Comando del grupo: `python -B -m unittest discover -s tests -t . -k ut_sr_30`

## Documentación

Ninguna (cubierta en M04).

## Actualizaciones de la especificación

Proponer en `work/M03-proposals.md`:

- Filas de `docs/tests/search.md` (o nota sobre partición al superar 300 líneas según `TEST-CATALOG.md`) para `UT-SR-30`.
- Actualización de `docs/tests/acceptance-matrix.md` para `AC-140` y `AC-141`.
- Estado de filas RC-01, RC-02, RC-05, RC-06, RC-07, RC-08 en la parte de `W_COSTLY_SCAN`.

## Puertas

- Grupo solo: `python -B -m unittest discover -s tests -t . -k ut_sr_30` (exit 0).
- Regresión en búsqueda y grupos: `python -B -m unittest tests.test_search tests.test_group_count` (exit 0).
- Suite completa en log (según `RULES.md`): cero fallos nuevos respecto a la línea base.
- Cobertura en `src/mailquery/search.py,src/mailquery/warnings.py` ≥ 85 %.
- `git diff --check feature/warnings-costly-scan-grouping-batch-1...HEAD` sin salida y `src/mailquery/search.py` ≤ 3.392 líneas totales.

## Evidencia

Los puntos de la sección "Evidencia" de `RULES.md`, más: conteo exacto de líneas (incluyendo líneas en blanco) de `src/mailquery/search.py` antes y después.

## Definición de Hecho

- `W_COSTLY_SCAN` emitido en `search` plano, `--group-by` y `--count` bajo los umbrales y posición de RF-99, sin crecer `search.py` (≤ 3.392 líneas).
- `UT-SR-30.01`…`UT-SR-30.10` en verde y suite completa sin regresiones.
- Evidencia en `evidence/M03.md` y propuestas en `work/M03-proposals.md` commiteadas.

## Registro de progreso

**Tabla: Registro de progreso de M03**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-03 | 1 | `assemble_search_warnings` conectado en plano, `--group-by`, `--count` y `--max-bytes`; `search.py` 3392 → 3391 líneas. |
| 2026-12-03 | 2 | `UT-SR-30.01`…`.10` en `tests/test_warnings_search.py`; grupo de 10 tests en verde. |
| 2026-12-03 | 3 | Suite 2136 tests con los 16 fallos conocidos de `test_smoke.py`; cobertura 94.3 % de `search.py` y 100 % de `warnings.py`. |
