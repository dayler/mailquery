# M01 — Preparación de los tests de `show`

- **Unidad:** `docs/changes/show-varios-uid.md` (contribuye: refactor previo, sin cambio de comportamiento).
- **Oleada / lote:** 1 / 1. **Rama del lote:** `feature/show-varios-uid-lote-1`. **Rama del milestone:** `feature/show-varios-uid-m01`, creada desde el tip de la rama del lote.
- **Commit base:** `88dd601`. **Línea base de la suite:** 1750 tests, `OK (skipped=8)` en `develop` `b92e4a0`.
- **Directorio de logs:** `/tmp/mailquery-logs/show-varios-uid/M01/` (desviación de entorno de `REGLAS.md`).
- **Depende de:** nada. **Lo usan:** M02, M03 y M04.
- **ACs:** ninguno; prepara los tests que cambian con AC-85…AC-89.

## Objetivo

Que los milestones siguientes cambien la forma de la salida de `show` y su fila por defecto tocando un solo ayudante, y no unas 160 lecturas repartidas en 16 archivos. La suite da exactamente el mismo resultado antes y después.

## Alcance

- Crear `tests/show_helpers.py` con tres funciones documentadas:
  - `shown_messages(payload)`: la lista de mensajes de una salida de `show` de `cli.main` o de una llamada MCP ya decodificada (`payload["messages"]` si existe; si no, `[payload["message"]]`).
  - `shown_message(payload)`: el único mensaje de esa lista (falla la aserción si no hay exactamente uno).
  - `run_show_message(result)`: el mensaje del resultado de una llamada directa a `search.run_show` (hoy, `result["message"]`).
- Sustituir por esas funciones cada lectura del mensaje de una salida de `show` (`payload["message"]`, `result["message"]`, `.get("message")`) en los archivos del alcance de escritura. No se tocan las lecturas del objeto de error (`["error"]["message"]`).
- Donde un test ejecuta `show` (CLI, MCP o `run_show`) sin `--fields` y lee o compara un campo que no es de la fila mínima (`uid`, `subject`, `from`, `date_received`, `body_text`, `body_truncated`, `attachments`), o compara el mensaje entero, pasarle `--fields all` (`fields=("all",)`; en MCP, `"fields": ["all"]`). Con el código actual la salida es la misma.
- No se toca un test cuyo objeto es la salida por defecto de `show`; se anotan en la evidencia para M03. Como mínimo: UT-FLD-04 (parte "sin `--fields`"), UT-FLD-07, UT-CW-06.01, UT-SNI-01.01 y los goldens de `show` de TC-01 y TC-02 (`assert_golden`).

## Fuera de alcance

- Cualquier cambio de `src/`: los hacen M02 a M06.
- Textos de warnings (M02), fila mínima y `W_BODY_TRUNCATED` (M03), forma `messages[]` y varios uids (M04).
- Goldens: no cambian.

## Alcance de escritura

`tests/show_helpers.py` (nuevo); en `tests/`: `test_backends.py`, `test_body_sources.py`, `test_cli.py`, `test_content_wiring.py`, `test_fields.py`, `test_integration.py`, `test_logging.py`, `test_mailboxes.py`, `test_mcp_server.py`, `test_multidriver.py`, `test_outlook.py`, `test_plugins.py`, `test_readonly.py`, `test_remote_attachments.py`, `test_search.py`, `test_show_native_id.py`, `test_smoke.py`, `test_uid.py`; este archivo, `docs/plan/show-varios-uid/work/M01-handoff.md`, `docs/plan/show-varios-uid/work/M01-propuestas.md`, `docs/plan/show-varios-uid/work/M01-evidencia.md`.

## Especificación

Rangos de `docs/changes/show-varios-uid.md` en el commit `f10218a` (encabezado y líneas):

- "Salida de `show`": 92-105.
- "Fila mínima de `show`": 107-112.

## Puntos de entrada en el código

Commit `f10218a`; si la línea se movió, búscala por el nombre:

- Lecturas del mensaje: búsqueda de `\["message"\]` y `get\("message"` en `tests/test_*.py`, descartando `["error"]["message"]`.
- Ayudantes que ya envuelven `show`: los métodos `show` de `tests/test_search.py` (1400 y 1890), `show` en `tests/test_integration.py` (1401) y en `tests/test_outlook.py` (2604), `_ShowCase` en `tests/test_show_native_id.py` (93).
- Campos de `show` y su orden: `SHOW_FIELDS` en `src/mailquery/search.py` (94).

## Refactorizaciones previas

Este milestone es una: solo tests, sin cambio de comportamiento. Ningún test cambia de ID, de nombre ni de número.

## Decisiones aplicables

- **D-16.** M01 crea `tests/show_helpers.py` con dos lectores y los usa en todos los tests: `shown_messages`/`shown_message`, para la salida de `show` de la CLI o de una llamada MCP, con la forma actual (`message`) o con la nueva (`messages[]`); y `run_show_message`, para el resultado de una llamada directa a `search.run_show`. M04 deja el primero solo con la forma nueva y adapta el segundo a lo que devuelva `run_show`.
- **D-19.** Cada test existente cuyo esperado cambia se actualiza en el milestone que cambia ese comportamiento.

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | `tests/show_helpers.py` y sus usos en `test_search.py`, `test_fields.py`, `test_cli.py` | 🟢 |
| 2 | Usos en `test_outlook.py` | 🟢 |
| 3 | Usos en el resto de archivos del alcance | 🟢 |
| 4 | `--fields all` donde el test no trata de la fila por defecto | 🟢 |
| 5 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

No hay grupos nuevos. La suite completa debe dar el mismo número de tests, fallos y saltos que la línea base. `tests/show_helpers.py` no es un módulo de tests (`discover` solo recoge `test*.py`).

## Documentación

Ninguna.

## Actualizaciones de la unidad

Ninguna fila de conciliación cambia. Propón al orquestador la lista de tests cuyo objeto es la salida por defecto de `show`, para comprobar que están marcados `[por actualizar]` en `docs/tests/`.

## Gates

Los de `REGLAS.md`: suite completa (mismos totales que la línea base), `-k ut_sr`, `-k ut_fld`, `-k test_ol_`, `-k test_tc_`, `-k ut_sni`, `-k ut_md`, `git diff --check`. Búsqueda final: ninguna lectura `["message"]` de una salida de `show` fuera de `tests/show_helpers.py`.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: el número de lecturas sustituidas por archivo, los tests a los que se añadió `--fields all` y la lista de tests dejados para M03.

## Definition of Done

- La suite completa da los mismos totales que la línea base.
- Ninguna lectura del mensaje de una salida de `show` queda fuera de `tests/show_helpers.py`.
- `git diff --stat` solo muestra archivos del alcance de escritura y ninguno de `src/` ni de `tests/fixtures/`.
- Fases en 🟢; `work/M01-propuestas.md` y `work/M01-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M01**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1-3 | `tests/show_helpers.py` creado; 204 lecturas de la salida de `show` sustituidas en 16 archivos; ningún `["message"]` fuera del ayudante. |
| 2026-11-29 | 4 | `--fields all` en 13 tests que leen campos fuera de la fila mínima; 8 tests de la fila por defecto dejados para M03. |
| 2026-11-29 | 5 | Suite completa 1750 tests `OK (skipped=8)`; seis gates de grupo verdes; evidencia y propuestas confirmadas. |
