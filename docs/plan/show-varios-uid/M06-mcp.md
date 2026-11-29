# M06 — `uid` de `show` en el servidor MCP

- **Unidad:** `docs/changes/show-varios-uid.md` (contribuye).
- **Oleada / lote:** 5 / 2. **Rama del lote:** `feature/show-varios-uid-lote-2`. **Rama del milestone:** `feature/show-varios-uid-m06`, creada desde el tip de la rama del lote.
- **Commit base:** `f2ba2df`. **Línea base de la suite:** 1821 tests, `OK (skipped=10)`.
- **Directorio de logs:** `/tmp/mailquery-logs/show-varios-uid/M06/` (desviación de entorno de `REGLAS.md`).
- **Depende de:** M04 (posicional `uid` de varios valores y descripción de `show` en el parser), integrado en el lote 2. **Lo usan:** nadie.
- **ACs:** AC-90, AC-72 (uids detrás de `--` en el orden del array), AC-73 (`uid` ausente o `[]`).

## Objetivo

En el servidor MCP, el parámetro `uid` de `show` es un `array` de `string` obligatorio, generado del parser; cada uid llega al proceso hijo detrás de `--`; el de `attachment` sigue siendo un `string`.

## Alcance

- `_tool_definition`: el tipo de `uid` sale del `nargs` del posicional (D-09), sin casos especiales por herramienta y sin `minItems` ni `maxItems`.
- `build_argv`: un `uid` `array` da `--` y un argumento por elemento, en orden; un `string`, como hoy. Un `uid` ausente o `[]` en `show` da el `E_USAGE` de D-09 sin proceso hijo; la comprobación de longitud del argv cuenta todos los uids.
- Tests nuevos y existentes del servidor.

## Fuera de alcance

- La CLI (`cli.py`), que ya acepta varios uids (M04); la documentación (M07).
- En `tests/test_smoke.py`, todo lo que no sea una llamada MCP a `show`.

## Alcance de escritura

`src/mailquery/mcp_server.py`, `tests/test_mcp_server.py`, `tests/test_smoke.py` (solo las llamadas MCP a `show`); este archivo, `docs/plan/show-varios-uid/work/M06-handoff.md`, `docs/plan/show-varios-uid/work/M06-propuestas.md`, `docs/plan/show-varios-uid/work/M06-evidencia.md`.

## Especificación

Rangos de `docs/changes/show-varios-uid.md` en el commit `f10218a` (encabezado y líneas):

- RF-90, condición "Entrada": 77.
- "Alternativas descartadas", `minItems` y `maxItems`: 45.
- Ejemplo de la llamada MCP: 184-188.
- "Elementos del PRD que cambian", RF-85 y RF-86: 218-219.
- "Criterios de aceptación": AC-90 (250), AC-72 (259), AC-73 (260).

## Puntos de entrada en el código

Commit `f10218a`; si la línea se movió, búscala por el nombre:

- `src/mailquery/mcp_server.py`: `build_argv` (126-186), con el `uid` (174-182); `_tool_definition` (200-241), con el `uid` (215-231); `_parameter_schema` (252-273); `_validate_parameter` (276-310); `_check_argv_length` (313); `_usage` (347).
- `tests/test_mcp_server.py`: `RecordingRunner` (46); `ToolDefinitionTests` (286); `ArgumentTests` (400), con UT-MCP-04.03 (415); `ValidationTests` (540), con UT-MCP-06.03 (570).

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-09.** El tipo del parámetro `uid` sale del parser: un posicional con `nargs` de varios valores es `array` de `string`; uno simple, `string`. Un `uid` ausente o `[]` en `show` da el `E_USAGE` de hoy para el `uid` ausente (`the uid parameter is required`), sin proceso hijo. Un `uid` de tipo distinto al del esquema da el `E_USAGE` de tipo de hoy.

## Fases

**Tabla: Fases de M06**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Tests de UT-MCP-15, en rojo | 🟢 |
| 2 | Esquema y argv de `uid` | 🟢 |
| 3 | Tests existentes de `show` con `uid` `array` | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `UT-MCP-15 — uid de show como array` en `tests/test_mcp_server.py` (Requisitos: RF-85, RF-86, AC-90, AC-72, AC-73); definición en `docs/tests/mcp-server.md`, detrás de UT-MCP-13:

- **.01 P.** `tools/list`: el `uid` de `show` es `{"type": "array", "items": {"type": "string"}, …}` y está en `required`; el de `attachment` es `{"type": "string", …}` y está en `required`; la descripción de `show` es `Show one or more messages by uid.`; ninguno lleva `minItems` ni `maxItems`.
- **.02 P.** `show` con `{"uid": ["A", "B"], "fields": ["subject", "body_text"]}`: el argv termina en `show`, `--fields=subject`, `--fields=body_text`, `--`, `A`, `B`.
- **.03 N.** `show` sin `uid` y con `"uid": []`: `E_USAGE` con `command` `show`, un `hint` que nombra `uid` e `isError: true`, sin proceso hijo.
- **.04 N.** `show` con `"uid": "A"` y `attachment` con `"uid": ["A"]`: `E_USAGE` de tipo, sin proceso hijo.
- **.05 B.** Un elemento que empieza por `-` (`-x`) llega al hijo detrás de `--`, sin cambios.
- **.06 N.** Un elemento con NUL: `E_USAGE` sin proceso hijo.
- **.07 P.** Con el ejecutor real, `show` con 51 uids devuelve el JSON de error de la CLI (`show accepts at most 50 uids, got 51`) con `isError: true`.

Tests que cambian: los de UT-MCP-04 y UT-MCP-06 (y cualquier otro) que llaman a `show` con un `uid` `string`, y SMOKE-MCP.02 en `tests/test_smoke.py` (1174-1176), que pasa a `{"uid": [<uid>]}`; SMOKE-MCP no corre sin un cliente real, así que el cambio se comprueba por lectura y con `-k smoke_mcp` (saltado) sin errores de importación. Comando: `-k ut_mcp_14`.

## Documentación

Ninguna (la skill y los README son de M07).

## Actualizaciones de la unidad

Propón al orquestador:

- Quitar `[pendiente]` de UT-MCP-15 y `[por actualizar]` de los casos resueltos de UT-MCP-04 y UT-MCP-06, con sus IDs.
- RC-09 y RC-10 (parámetros y validación previa del servidor MCP): de `pendiente` a `implementado` cuando M07 haya cerrado.

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_mcp_14`, `-k ut_mcp`, cobertura de `src/mailquery/mcp_server.py`, `git diff --check`.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: el esquema de `show` y de `attachment` de `tools/list`.

## Definition of Done

- Los siete casos de UT-MCP-15 pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M06-propuestas.md` y `work/M06-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M06**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | Siete casos de UT-MCP-15. |
| 2026-11-29 | 2 | Tipo derivado del `nargs` y `build_argv` con `--` y un argumento por elemento. |
| 2026-11-29 | 3 | Llamadas MCP a `show` con `uid` de un elemento y SMOKE-MCP.02. |
| 2026-11-29 | 4 | Suite 1828 tests `OK (skipped=10)`. |
