# Trazabilidad — salida-compacta

**Tabla: AC → milestone → tests → estado**

| AC | Parte | Milestone | Tests | Estado |
|---|---|---|---|---|
| AC-106 | `mailbox` como `"<etiqueta>/<path>"` en `search`, `new`, `show` (Apple Mail, Outlook, plugin), respaldo UUID, casos borde, sin `--compact-mailbox` | M01 | UT-FLD-11, OL-42, UT-MD-12 | 🟢 |
| AC-107 | `--group-by mailbox` como cadena, orden ascendente en empates, omisión de `mailbox` en filas de grupo, `mailboxes` sin cambios, sin A2/A4 | M01 | UT-GRP-12, OL-42, UT-MD-12 | 🟢 |
| AC-108 | `--compact` global en CLI, orden con `--log-level`, todas las salidas JSON y errores previos, sin efecto en no-JSON/`mcp serve`, errores con `--compact` mal colocado en JSON indentado, por defecto indentado | M02 | UT-OUT-04, UT-CLI-19 | 🟢 |
| AC-109 | MCP: `compact` oculto en `tools/list` y `E_USAGE` compacto si se pasa; `--compact` al hijo; `content[0].text` literal sin `\n`; errores propios del servidor en JSON compacto | M03 | UT-MCP-17 | 🟢 |
| AC-71 | `tools/list` excluye `compact` junto a `json` y `show_native_id` | M03 | UT-MCP-17 (y actualización de UT-MCP-04/05/06) | 🟢 |
| AC-72 | Argv del hijo incluye `--compact` antes del comando; ejecutor sustituido literal; ejecutor real coincide con `mailquery --compact search --since=bogus` | M03 | UT-MCP-17 (y actualización de UT-MCP-04/05) | 🟢 |
| AC-73 | Errores `E_USAGE` del servidor MCP en JSON compacto en una sola línea | M03 | UT-MCP-17 (y actualización de UT-MCP-06) | 🟢 |
| AC-75 | Ayuda raíz (`usage:` y `Global options:`), `mcp --help`, `mcp serve --help`, READMEs, skill y `docs/INTERFACES.md` | M02, M04 | UT-CLI-19, DOC-23 | 🟢 |
