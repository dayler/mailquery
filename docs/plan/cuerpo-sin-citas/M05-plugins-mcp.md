# M05 — Plugins (`plugin_api = 1`) y servidor MCP (`keep_quoted`)

- **Unidad:** `docs/changes/cuerpo-sin-citas.md` (contribuye).
- **Oleada / lote:** 4 / 2. **Rama del lote:** `feature/cuerpo-sin-citas-lote-2`. **Rama del milestone:** `feature/cuerpo-sin-citas-m05`, creada desde el tip de la rama del lote.
- **Commit base:** `4b5c9c1` (`feature/cuerpo-sin-citas-lote-2`). **Línea base de la suite:** 1849 tests, `OK (skipped=8)`.
- **Depende de:** M04 (`--keep-quoted` en parser y corte para plugins en `search.py`), integrado en el lote 2. **Lo usan:** nadie.
- **ACs:** AC-107 (parámetro `keep_quoted` en `tools/list`), AC-109 (plugin `plugin_api = 1`).

## Objetivo

Verificar y probar que el servidor MCP expone `keep_quoted` (`boolean`) en `search`, `new` y `show` y lo traduce a `--keep-quoted`, y que un driver de plugin con `plugin_api = 1` corta citas de texto plano usando solo el prefijo del asunto como prueba de respuesta.

## Alcance

- Comprobar que `src/mailquery/mcp_server.py` genera `keep_quoted` (`type: "boolean"`) desde el parser para `search`, `new` y `show` (y no en `attachment`, `mailboxes`, `doctor`) y pasa `--keep-quoted` cuando es `true`; ajustar solo si algún detalle del esquema o argv no lo cubre.
- Grupo nuevo `UT-MCP-16` en `tests/test_mcp_server.py`.
- Grupo nuevo `UT-MD-11` en `tests/test_multidriver.py` (usando `tests/fakes/plugin.py`, sin cambiar `plugin_api = 1`).

## Fuera de alcance

- Lógica de corte de `search.py` y `output.py` (M01–M04).
- Documentación (M06).

## Alcance de escritura

`src/mailquery/mcp_server.py` (solo si hace falta), `tests/test_mcp_server.py`, `tests/test_multidriver.py`, `tests/fakes/plugin.py`; este archivo, `docs/plan/cuerpo-sin-citas/work/M05-handoff.md`, `docs/plan/cuerpo-sin-citas/work/M05-propuestas.md`, `docs/plan/cuerpo-sin-citas/work/M05-evidencia.md`.

## Especificación

Rangos de `docs/changes/cuerpo-sin-citas.md` en el commit `cff21c8`:

- RF-93 (marcas en plugin, prueba en plugin, servidor MCP): 124-126.
- "Contrato del driver" (plugins): 219.
- Ejemplo MCP: 313-317.
- Criterios: AC-107 (383), AC-109 (387).

## Puntos de entrada en el código

Commit `cff21c8`:

- `src/mailquery/mcp_server.py`: `tool_definitions` (111), `build_argv` (126), `_tool_definition` (200), `_parameter_schema` (252).
- `tests/test_mcp_server.py`, `tests/test_multidriver.py`, `tests/fakes/plugin.py`.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-08.** En el gate de M05 se admiten como fallos temporales esperados `test_doc_10_06_skill_lists_the_fields_of_each_command` y `test_doc_10_08_readmes_list_the_show_fields_and_the_parameter_descriptions` (`tests/test_fields.py`), que pasan a verde al integrar M06 en el lote 2.

## Fases

**Tabla: Fases de M05**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Tests `UT-MCP-16` y `UT-MD-11` | 🟢 |
| 2 | Ajuste mínimo en `mcp_server.py` si algún caso falla | 🟢 |
| 3 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

- Grupo nuevo `UT-MCP-16 — Parámetro keep_quoted en el servidor MCP` en `tests/test_mcp_server.py` (Requisitos: RF-85, RF-93, AC-107); en `docs/tests/mcp-server.md`:
  - **.01 P.** `tools/list`: `search`, `new` y `show` incluyen `keep_quoted` de tipo `boolean` con la descripción de la ayuda de `--keep-quoted`; `attachment`, `mailboxes` y `doctor` no lo incluyen.
  - **.02 P.** `tools/call` con `"keep_quoted": true` pasa `--keep-quoted` al proceso hijo; con `false` u omitido, no lo pasa.
  - **.03 N.** `"keep_quoted": "yes"` devuelve `E_USAGE` sin proceso hijo.
- Grupo nuevo `UT-MD-11 — Corte de citas en un driver de plugin (plugin_api = 1)` en `tests/test_multidriver.py` (Requisitos: RF-53, RF-93, ADR-52, AC-109); en `docs/tests/plugins.md`:
  - **.01 P.** Mensaje de plugin con asunto `RE: Contrato` y `-----Original Message-----` en `body_text` devuelve el texto anterior y `[quoted text omitted: N chars]` con `quoted_chars: N`; con `--keep-quoted`, completo y `quoted_chars: 0`.
  - **.02 P.** El mismo mensaje con asunto `Contrato` (sin prefijo de respuesta) sale completo con `quoted_chars: 0`, aunque el plugin intentara incluir claves no reconocidas (`quote_segments` / `reply_evidence` ignoradas en plugins).

Comando: `-k ut_mcp_16 -k ut_md_11`.

## Documentación

Ninguna (M06).

## Actualizaciones de la unidad

Propón al orquestador quitar `[pendiente]` de `UT-MCP-16` y `UT-MD-11` en `docs/tests/` y actualizar las filas RC de plugin/MCP.

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_mcp_16 -k ut_md_11`, `-k ut_mcp`, `-k ut_md`, cobertura de `src/mailquery/mcp_server.py` (si se tocó), `git diff --check`.

## Datos crudos de evidencia

Los de `REGLAS.md`, más el fragmento del esquema `keep_quoted` de `tools/list`.

## Definition of Done

- Todos los casos de `UT-MCP-16` y `UT-MD-11` pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base (salvo `DOC-10.06` y `DOC-10.08` admitidos por D-08 hasta M06).
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M05-propuestas.md` y `work/M05-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M05**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1–3 | `UT-MCP-16` y `UT-MD-11` verdes; `mcp_server.py` no necesitó cambios; evidencia en `work/M05-evidencia.md`. |
