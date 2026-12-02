# Propuestas de M01 (documentos compartidos)

El orquestador aplica estas propuestas; este milestone no edita documentos
compartidos.

**Tabla: Propuestas de M01**

| Documento | Cambio propuesto |
|---|---|
| `docs/changes/search-text-any.md` | Avanzar filas `RC-02`, `RC-03`, `RC-04`, `RC-07`, `RC-08` (parte de AC-129..AC-132 cubierta por el núcleo `search`; `--text-any` en CLI/MCP y documentación quedan para M02/M03). |
| `docs/tests/search.md` | Añadir la entrada del grupo `UT-SR-25` (13 casos en `tests/test_search_text_any.py`). |
| `docs/tests/TEST-CATALOG.md` | Actualizar la fila `UT-SR` con `tests/test_search_text_any.py` y el grupo `UT-SR-25`. |
| `docs/tests/acceptance-matrix.md` | Añadir filas de `AC-129`…`AC-132` con su cobertura `UT-SR-25.xx`. |

## Detalle de cobertura propuesto

**Tabla: Cobertura UT-SR-25 por AC**

| AC | Casos |
|---|---|
| AC-129 | UT-SR-25.01, UT-SR-25.02, UT-SR-25.03, UT-SR-25.04 |
| AC-130 | UT-SR-25.05, UT-SR-25.06, UT-SR-25.07 |
| AC-131 | UT-SR-25.08, UT-SR-25.09, UT-SR-25.10 |
| AC-132 | UT-SR-25.11, UT-SR-25.12, UT-SR-25.13 |

Nota: `AC-133` (CLI/MCP/ayuda) no se cubre en M01; queda para M02 (CLI/MCP) y
M03 (documentación), como la especificación indica.
