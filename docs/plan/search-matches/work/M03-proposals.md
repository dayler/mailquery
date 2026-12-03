# Propuestas M03 — Cambios en documentos compartidos

El subagente no escribe documentos compartidos: estas son las propuestas para
que el orquestador las aplique en la integración del lote.

## 1. `docs/tests/mcp-server.md` — quitar la marca `[pendiente]`

En la tabla de `UT-MCP-22` (líneas ~295–307), quitar el prefijo `[pendiente] `
de la columna «Verifica» en **las 5 filas** (`.01`–`.05`). Las filas ya están
registradas con archivo `tests/test_mcp_matches.py`, que ahora existe y pasa
(6 métodos de test para los 5 casos). No se propone cambiar textos, tipos
(P/B/N) ni requisitos.

## 2. `docs/tests/TEST-CATALOG.md` — añadir el archivo nuevo

En la fila del grupo `UT-MCP` (o junto a `tests/test_mcp_server.py` si el
catálogo agrupa por archivo), añadir `tests/test_mcp_matches.py` con la
descripción: «parámetro `matches` del servidor MCP: esquema derivado de la CLI,
traducción a argv y `tools/call` con `matches[]`/`E_USAGE`». Mantener el orden
alfabético/natural de la tabla.

## 3. `docs/tests/acceptance-matrix.md` — `AC-139`

Añadir `tests/test_mcp_matches.py` como evidencia de `AC-139` (la parte MCP:
`tools/list`, `tools/call` y equivalencia con la CLI), junto a la evidencia ya
propuesta por M02 para la parte de CLI (`UT-SR-28.04`–`.06`, `UT-SR-29.06`,
`.07`).

| AC | Tests que añade M03 |
|---|---|
| AC-139 | `UT-MCP-22.01`–`UT-MCP-22.05` |

## 4. `docs/plan/search-matches/TRACEABILITY.md` — M03

Añadir la fila de M03 con: AC-139 (parte MCP), tests `UT-MCP-22.01`–`.05`
en `tests/test_mcp_matches.py`, evidencia
`docs/plan/search-matches/evidence/M03.md`, y la decisión aplicada D-04 (sin
decisiones nuevas).

## 5. `docs/plan/search-matches/LOG.md` — entrada de ejecución

Añadir la entrada de M03: commit base `a8addfb`, rama
`feature/search-matches-m03`, suite `Ran 2092`, `OK (skipped=9)`, exit 0
(cobertura `Ran 2092`, `OK (skipped=8)`, 93.8 % en `mcp_server.py`), un solo
lanzamiento (sin relanzamientos), sin fallos abiertos y sin cambios en `src/`.

## 6. `docs/plan/search-matches/MASTER-PLAN.md` — luz de M03

Marcar M03 como completado (fases 1 y 2 en verde, evidencia y propuestas
comprometidas en `feature/search-matches-m03`), con `UT-MCP-22` en verde.

## 7. `docs/plan/search-matches/DECISIONS.md`

Nada que aplicar: no hay decisiones nuevas. D-04 se cumplió (tests nuevos en
`tests/test_mcp_matches.py`, sin tocar `tests/test_mcp_server.py`).

## 8. `docs/changes/search-matches.md`

Nada que aplicar en M03: la parte MCP de AC-139 queda cubierta; la transición de
`SPEC` a `implementado` la ejecuta el orquestador en el cierre.

## 9. Brief M03

Actualizado por el subagente en su propio archivo (commit base, línea base,
luces de fase y registro de progreso). Propuesta: al integrar, archivar el
brief con la evidencia como en M01/M02.
