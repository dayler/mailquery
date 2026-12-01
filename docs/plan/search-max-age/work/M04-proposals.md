# Propuestas de M04 sobre documentos compartidos

Milestone **M04** (rama `feature/search-max-age-m04`, base `eb00f3b`): `since` obligatorio en el servidor MCP. Documentos compartidos: solo los escribe el orquestador; estas propuestas las aplica él en la integración.

## 1. Documento de cambio — `docs/changes/search-max-age.md`

**Tabla: Propuesta para la fila RC-04 del documento de cambio**

| Fila | Cambio propuesto | Estado actual | Estado propuesto |
|---|---|---|---|
| RC-04 (línea 140) | `Parámetro since obligatorio en MCP` / `RF-85` | `pendiente` | `implementado` |

M04 deja en la rama: `since` en `required` de la herramienta `search` derivado del parser (sin lógica por nombre, D-05), llamadas sin `since` rechazadas con `E_USAGE` sin proceso hijo, y propagación de `E_TIME_OUT_OF_RANGE` cuando `since` excede `[search].max_age`, con el grupo `UT-MCP-20.01–.04` (AC-127) en verde y la suite completa sin fallos. La fila queda lista para conciliar el punto de `RF-85` en `docs/prd/06-requisitos-funcionales.md` ("`since` de la herramienta MCP `search` es obligatorio al derivarse del parser de la CLI (RF-96)").

## 2. Catálogo — `docs/tests/mcp-server.md`

**Tabla: Propuesta para UT-MCP-20 en `docs/tests/mcp-server.md`**

| Caso | Estado actual | Cambio propuesto |
|---|---|---|
| UT-MCP-20.01 (línea 276) | `[pendiente]` | Quitar la marca `[pendiente]` (test existe y pasa) |
| UT-MCP-20.02 (línea 277) | `[pendiente]` | Quitar la marca `[pendiente]` (test existe y pasa) |
| UT-MCP-20.03 (línea 278) | `[pendiente]` | Quitar la marca `[pendiente]` (test existe y pasa) |
| UT-MCP-20.04 (línea 279) | `[pendiente]` | Quitar la marca `[pendiente]` (test existe y pasa) |

La cabecera del grupo (`Requisitos: RF-85, RF-96, AC-127 · Archivo: tests/test_mcp_server.py`) no cambia.

## 3. Matriz de aceptación — `docs/tests/acceptance-matrix.md`

La fila de AC-127 (línea 137) ya lista `UT-MCP-20.01–.04` y no tiene goldens ni marca `[pendiente]`: **no requiere cambios**. Verificado que los 4 casos existen y pasan (evidencia en `evidence/M04.md`).

## 4. Trazabilidad del plan — `docs/plan/search-max-age/TRACEABILITY.md`

**Tabla: Propuesta de estado para AC-127 en TRACEABILITY.md**

| ID | Estado actual | Estado propuesto |
|---|---|---|
| AC-127 (línea 11) | ⚪ | 🟢 |

M04 cumple AC-127 con `UT-MCP-20.01–.04` en verde.

## 5. Nota para el orquestador

- La suite del lote pasa tras M04: 2008 tests, `OK (skipped=9)`, exit 0; los tres fallos transitorios de MCP del baseline quedan cerrados.
- La parte de documentación de usuario (README, `config.example.toml`, SKILL.md, INTERFACES.md) sigue siendo de M03; las filas RC-01, RC-02, RC-06, RC-07, RC-08 y RC-14 del documento de cambio siguen `pendiente` hasta que se reconcilien los puntos de M03 y del resto de M02/M04 no tocados por este milestone.