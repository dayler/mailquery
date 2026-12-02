# Propuestas de M02 (documentos compartidos)

El orquestador aplica estas propuestas; este milestone no edita documentos
compartidos.

**Tabla: Propuestas de M02**

| Documento | Cambio propuesto |
|---|---|
| `docs/changes/search-text-any.md` | Avanzar las filas `RC-01`, `RC-05`, `RC-06` y `RC-09`, y la parte de `AC-133` que cubre `RC-08`: la opción `--text-any` existe solo en `search` (`E_USAGE` en los otros subcomandos), el servidor MCP expone `text_any` solo en `search` y la ayuda de `search` y `SERVER_INSTRUCTIONS` incluyen la guía anti-inflado. La documentación de consumidores (`README*`, `skills/`) es de M03. |
| `docs/tests/mcp-server.md` | Añadir la entrada del grupo `UT-MCP-21` (5 casos en `tests/test_mcp_text_any.py`). |
| `docs/tests/TEST-CATALOG.md` | Actualizar la fila `UT-MCP` para incluir `tests/test_mcp_text_any.py` y el grupo `UT-MCP-21`. |
| `docs/tests/acceptance-matrix.md` | Añadir la fila de `AC-133` con su cobertura `UT-MCP-21.01`…`UT-MCP-21.05`. |

## Detalle de cobertura propuesto

**Tabla: Cobertura UT-MCP-21 por AC**

| AC | Casos |
|---|---|
| AC-133 | UT-MCP-21.01, UT-MCP-21.02, UT-MCP-21.03, UT-MCP-21.04, UT-MCP-21.05 |

Nota: la parte documental de `AC-133` (`README.md`, `README.es.md`,
`skills/mailquery/SKILL.md`) queda cubierta por M03 (`DOC-27`); M02 cubre la CLI,
el esquema y las llamadas MCP y la ayuda `search --help`.
