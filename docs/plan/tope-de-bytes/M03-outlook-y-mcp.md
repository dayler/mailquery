# M03 — Paridad en Outlook y servidor MCP

- **Unidad:** `docs/changes/tope-de-bytes.md` (contribuye sin completarla sola).
- **Oleada / lote:** 2 / 1. **Rama del lote:** `feature/tope-de-bytes-lote-1`. **Rama del milestone:** `feature/tope-de-bytes-m03`, creada desde el tip del lote.
- **Directorio de logs:** `../mailquery-logs/tope-de-bytes/M03/`.
- **Commit base:** `8ecc68b` (tip de `feature/tope-de-bytes-lote-1` al lanzar). **Línea base de la suite:** 1943 tests, `OK (skipped=8)`, sin fallos ni saltos nuevos, medida en el tip del lote tras M01; 1922 tests en `develop` `e2b87e5`.
- **Depende de:** M01 (opciones `--max-bytes` en `search`, `new` y `show`, medición UTF-8 exacta y corte en `search`). **Lo usan:** —.
- **ACs:** AC-110 (Windows y `mcp serve`), AC-116 (MCP).

## Objetivo

Verificar la paridad de `search --max-bytes` en Windows sobre el doble de Outlook y verificar la exposición de `max_bytes`, la validación previa sin proceso hijo y el tamaño exacto en `content[0].text` en el servidor MCP.

## Alcance

- **Outlook (`tests/test_outlook.py`):** implementar `OL-43` sobre `tests/fakes/outlook.py` comprobando `search --max-bytes N` con contenido UTF-8 multibyte (acentos y emojis), con y sin `--compact`, tamaño exacto en bytes UTF-8 escritos en `stdout` con LF `≤ N`, `W_RESULTS_TRUNCATED`, `hint` con `--until` y continuación de la página siguiente sin duplicados ni omisiones.
- **Servidor MCP (`tests/test_mcp_server.py`, y `src/mailquery/mcp_server.py` solo si el generador necesitara ajuste):**
  - Verificar que `tool_definitions` genera `max_bytes` con `"type": "integer"` y el texto literal de "Ayuda" en `search`, `new` y `show`, y que `mailboxes`, `attachment` y `doctor` no lo exponen.
  - Verificar que `_validate_parameter` rechaza `max_bytes` no entero (`"4096"`, `true`, `4096.5`) con `E_USAGE` sin lanzar proceso hijo.
  - Implementar `UT-MCP-18` en `tests/test_mcp_server.py`, incluyendo una llamada real `tools/call` a `search` con `max_bytes` comprobando que `content[0].text` (sin LF final) ocupa `≤ N − 1` bytes UTF-8 y entrega al menos tantas filas como la CLI indentada con el mismo `N`.

## Fuera de alcance

- Cambios en `src/mailquery/search.py`, `src/mailquery/cli.py` o `src/mailquery/output.py` (M01 y M02).
- `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y tests `DOC-20` (M04).
- Edición de `docs/tests/`, `docs/changes/` y `docs/prd/` (orquestador; proponer cambios en `work/M03-propuestas.md`).

## Alcance de escritura

- `tests/test_outlook.py`
- `tests/test_mcp_server.py`
- `src/mailquery/mcp_server.py` (solo si el generador de esquemas necesitara ajuste)
- `docs/plan/tope-de-bytes/M03-outlook-y-mcp.md`
- `docs/plan/tope-de-bytes/work/M03-evidencia.md`
- `docs/plan/tope-de-bytes/work/M03-propuestas.md`
- `docs/plan/tope-de-bytes/work/M03-handoff.md`

## Especificación

Rangos de `docs/changes/tope-de-bytes.md` en el commit `cff21c8`:

- `### Requerimientos` (RF-94: Opción, Rango y validación previa, Medición en bytes): líneas 76–85.
- `### Ejemplos` y `### Ayuda`: líneas 120–135.
- `## Criterios de aceptación` (AC-110, AC-116): líneas 165, 177.

## Puntos de entrada en el código

En el commit `e2b87e5` (localizar por nombre si las líneas se movieron):

- `src/mailquery/mcp_server.py`: `tool_definitions` (L111), `build_argv` (L126), `_parameter_schema` (L273), `_validate_parameter` (L297).
- `tests/test_outlook.py`: helpers del doble de Outlook (ver grupos `OL-35`, `OL-36`).
- `tests/test_mcp_server.py`: tests de `tools/list`, validación previa y `tools/call` (ver grupos `UT-MCP-03`, `UT-MCP-06`, `UT-MCP-09`).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04.** En `mcp serve`, al omitirse el LF final en `content[0].text`, el tamaño en bytes UTF-8 de `content[0].text` es siempre 1 byte menor que la salida medida (`≤ N − 1`).

## Fases

**Tabla: Fases de M03**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Escribir `OL-43` en `tests/test_outlook.py` | 🟢 |
| 2 | Verificar `mcp_server.py` y escribir `UT-MCP-18` en `tests/test_mcp_server.py` | 🟢 |
| 3 | Gates locales, cobertura (si se tocó `mcp_server.py`), `work/M03-evidencia.md` y `work/M03-propuestas.md` | 🟢 |

## Tests

IDs confirmados en la fase 0 (D-11): `OL-43` y `UT-MCP-18` siguen libres; sus definiciones `[pendiente]` están en `docs/tests/outlook-data.md` y `docs/tests/mcp-server.md`.

- **`OL-43` (`tests/test_outlook.py`, requisitos RF-94; comando `-k ol_43`):**
  - `.01` (P, AC-110): `search --max-bytes N` en Outlook (con contenido UTF-8 multibyte: acentos y emojis), sin `--compact` y con `--compact`: JSON válido, bytes UTF-8 en `stdout` con LF `≤ N`, `truncated: true`, `W_RESULTS_TRUNCATED`, `hint` con `--until`, y `--compact` entrega al menos tantas filas como indentado.
  - `.02` (P, AC-110): paginación en Outlook repitiendo `search` con el `--until` del `hint` entrega la página siguiente sin duplicados ni omisiones.
- **`UT-MCP-18` (`tests/test_mcp_server.py`, requisitos RF-94, RF-85, RF-86, RF-92; comando `-k ut_mcp_18`):**
  - `.01` (P, AC-116): `tools/list` expone `max_bytes` de tipo `integer` con la descripción literal de "Ayuda" en `search`, `new` y `show`, y no lo expone en `mailboxes`, `attachment` ni `doctor`.
  - `.02` (N, AC-116): `tools/call` con `max_bytes` no entero (`"4096"`, `true`, `4096.5`) devuelve `E_USAGE` en JSON compacto sin lanzar proceso hijo.
  - `.03` (P, AC-110): `tools/call` a `search` con `max_bytes: N` y contenido UTF-8 multibyte sobre el servidor real devuelve JSON compacto válido en `content[0].text` de tamaño `≤ N − 1` bytes UTF-8 y entrega al menos tantas filas como la CLI indentada con el mismo `N`.

## Documentación

Ninguna.

## Actualizaciones de la unidad

Proponer en `work/M03-propuestas.md`:

- Filas de conciliación a las que contribuye: RC-16 (AC-110 Windows y `mcp serve`, AC-116 MCP).
- Añadir `- docs/tests/outlook-data.md: actualizado` en "Documentos consumidores" de `docs/changes/tope-de-bytes.md`.
- Quitar `[pendiente]` de `OL-43` en `docs/tests/outlook-data.md` y de `UT-MCP-18` en `docs/tests/mcp-server.md`.

## Gates

Comandos de `REGLAS.md` para:

- `-k ol_43`, `-k ut_mcp_18`, `-k test_tc_03`.
- Suite completa (y cobertura sobre `src/mailquery/mcp_server.py` si se modificó).
- `git diff --check <base del lote>` y `git diff --stat <base del lote>`.

## Datos de evidencia cruda

Los de la sección "Evidencia cruda" de `REGLAS.md`.

## Definición de terminado

- Todas las fases de M03 en 🟢.
- `OL-43`, `UT-MCP-18` y `-k test_tc_03` verdes; suite completa sin fallos nuevos frente a la línea base.
- Sin comentarios con IDs ni citas a documentos en `src/`.
- `work/M03-evidencia.md` y `work/M03-propuestas.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M03**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 0 | Lanzamiento: base `8ecc68b` y línea base de 1943 tests `OK (skipped=8)` copiados al brief. |
| 2026-11-29 | 1 | `OL-43` escrito y verde (`-k ol_43`: 2 tests, `OK`). |
| 2026-11-29 | 2 | `mcp_server.py` verificado sin cambios de esquema; `UT-MCP-18` escrito y verde (`-k ut_mcp_18`: 3 tests, `OK`). |
| 2026-11-29 | 3 | Gates verdes: `-k ol_43` (2, OK), `-k ut_mcp_18` (3, OK), `-k test_tc_03` (2, OK) y suite completa `Ran 1948 tests` — `OK (skipped=8)`; `git diff --check 8ecc68b` limpio. Evidencia y propuestas confirmadas. |
