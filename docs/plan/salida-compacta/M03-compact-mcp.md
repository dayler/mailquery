# M03 — Salida compacta automática en el servidor MCP

- **Unidad:** `docs/changes/salida-compacta.md` (contribuye).
- **Oleada / lote:** 2 / 1. **Rama del lote:** `feature/salida-compacta-lote-1`. **Rama del milestone:** `feature/salida-compacta-m03`, creada desde el tip de la rama del lote.
- **Commit base:** el tip de `feature/salida-compacta-lote-1` al lanzar (incluye M01 y M02). **Línea base de la suite:** 1849 tests, `OK (skipped=8)`, más los casos nuevos de M01 y M02. **Directorio de logs:** `/tmp/mailquery-logs/salida-compacta/M03/`. **Worktree:** `/tmp/mailquery-wt/salida-compacta-m03` (crear `.vscode/diff/vulsCount.txt` con `0/0` antes del primer commit).
- **Depende de:** M02 (`--compact` en `cli.py` y `dumps_json(..., compact=True)` en `output.py`), integrado en el lote 1. **Lo usan:** nadie.
- **ACs:** AC-109, AC-71, AC-72, AC-73.

## Objetivo

Hacer que `mailquery mcp serve` oculte `compact` en `tools/list`, pase `--compact` a cada proceso hijo antes del comando, entregue `stdout` del hijo sin re-serializar (sin `\n` final) y serialice sus propios errores (`E_USAGE`, `E_INTERNAL`) en JSON compacto de una sola línea.

## Alcance

- `src/mailquery/mcp_server.py`:
  - Añadir `"compact"` a `_SKIPPED_ACTIONS` (para que no salga en `tools/list` y pasar `compact` en `tools/call` devuelva `E_USAGE` sin proceso hijo).
  - En `_tools_call`: construir `argv = [sys.executable, "-P", "-m", "mailquery", "--compact", *cli_arguments]` (y asegurar que `_check_argv_length` contabiliza `--compact` si aplica).
  - En `_error_result`: serializar con `dumps_json(error.to_payload(tool), compact=True)`.
  - Mantener la entrega directa de `outcome.stdout` sin el `\n` final en `content[0].text` sin re-serializarlo.
- Actualizar los tests existentes de `tests/test_mcp_server.py` que comprobaban el argv sin `--compact` o errores MCP indentados (`UT-MCP-03`, `UT-MCP-04`, `UT-MCP-05`, `UT-MCP-06`), y añadir el grupo `UT-MCP-17`.

## Fuera de alcance

- `cli.py` y `output.py` (M02).
- Documentación de usuario (M04).

## Alcance de escritura

`src/mailquery/mcp_server.py`, `tests/test_mcp_server.py`; este archivo, `docs/plan/salida-compacta/work/M03-handoff.md`, `docs/plan/salida-compacta/work/M03-propuestas.md`, `docs/plan/salida-compacta/work/M03-evidencia.md`.

## Especificación

Rangos de `docs/changes/salida-compacta.md` en el commit `cff21c8`:

- RF-93 (condiciones de MCP): 99-102.
- "Elementos del PRD que cambian" (RF-85, RF-86): 199-200.
- Criterios: AC-109 (229), AC-71 (231), AC-72 (232), AC-73 (233).

## Puntos de entrada en el código

Commit `c96132a` (recolocados en la fase 0; `mcp_server.py` mide 577 líneas):

- `src/mailquery/mcp_server.py`: `_SKIPPED_ACTIONS` (41), `build_argv` (126-330), `_check_argv_length` (334-350), `_tools_call` (441-500), `_internal_result` (503-507), `_error_result` (509-514).
- `tests/test_mcp_server.py`: tests de `tools/list`, `build_argv`, `tools/call`, validación y ejecutor real.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-05.** La deuda de README/skill queda para M04.

## Fases

**Tabla: Fases de M03**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Tests `UT-MCP-17` en rojo | 🟢 |
| 2 | Cambios en `src/mailquery/mcp_server.py` | 🟢 |
| 3 | Actualización de tests existentes en `tests/test_mcp_server.py` | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `UT-MCP-17 — Salida JSON compacta en el servidor MCP` en `tests/test_mcp_server.py` (Requisitos: RF-85, RF-86, RF-93, AC-109, AC-71, AC-72, AC-73); definición en `docs/tests/mcp-server.md`:

- **.01 P.** `tools/list` no incluye `compact` en ninguna de las 6 herramientas; `tools/call` con `{"compact": true}` devuelve `E_USAGE` en JSON compacto de una línea con `isError: true` sin lanzar proceso hijo.
- **.02 P.** Cada `tools/call` pasa `--compact` al proceso hijo antes del comando (y antes de `--log-level` si lo hay) y entrega en `content[0].text` la salida del ejecutor sustituido sin `\n` final, sin re-serializarla.
- **.03 P.** Con el ejecutor real, las 6 herramientas devuelven `content[0].text` en JSON compacto de una sola línea, idéntico literalmente a `mailquery --compact <cmd> …` sin `\n` final (incluido `search` con `{"since": "bogus"}` con `isError: true`).
- **.04 P.** Errores propios del servidor (`E_USAGE` de validación previa y `E_INTERNAL` cuando el hijo no emite un objeto JSON) salen en JSON compacto de una sola línea con `isError: true`.

Comando: `-k ut_mcp_17`.

## Documentación

Ninguna (M04).

## Actualizaciones de la unidad

Propón al orquestador quitar `[pendiente]` de `UT-MCP-17` y `[por actualizar]` de `UT-MCP-04`, `UT-MCP-05.03`/`.04`/`.06` y `UT-MCP-06.01`–`.06`/`.08`, y pasar a `implementado` RC-11 y RC-12.

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_mcp_17`, `-k ut_mcp`, cobertura de `src/mailquery/mcp_server.py`, `git diff --check`.

## Datos crudos de evidencia

Los de `REGLAS.md`, más ejemplo de `content[0].text` compacto en éxito y error.

## Definition of Done

- Los cuatro casos de `UT-MCP-17` y toda la suite MCP pasan solos y en la suite completa.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M03-propuestas.md` y `work/M03-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M03**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1–4 | `compact` oculto, `--compact` al hijo y errores propios compactos; suite `1871`/`OK (skipped=9)`. |
