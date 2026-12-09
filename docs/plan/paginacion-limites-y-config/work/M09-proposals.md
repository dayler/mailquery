# Propuestas de M09 para documentos compartidos

## `docs/tests/mcp-server.md`

En `UT-MCP-27 — commands.mcp.max_bytes automático y cursor en MCP`:

- Quitar el marcador `[pendiente]` de las filas `.01`–`.09`.
- Sustituir la fila `.06` por:
  - `.06 | P | `mcp serve` arranca sin error cuando falta `config.toml` o tiene `commands.mcp.max_bytes = "bad"`; con el valor inválido la llamada al hijo reporta `E_CONFIG_INVALID` (sin `config.toml`, el hijo usa los valores por defecto y la búsqueda responde sin ese error).`
- El resto de filas quedan como están y coinciden con `tests/test_mcp_max_bytes.py`.

## `docs/tests/cli-config.md`

En `UT-CLI-27 — Sin tope automático de --max-bytes en la CLI directa`:

- Quitar el marcador `[pendiente]` de la fila `.01`.

## `docs/tests/TEST-CATALOG.md`

- Fila `UT-CLI`: quitar `(`[pendiente]`)` de `tests/test_mcp_max_bytes.py`.
- Fila `UT-MCP`: quitar `(`[pendiente]`)` de `tests/test_mcp_max_bytes.py`.

## `docs/tests/acceptance-matrix.md`

- `AC-172`: cambiar `UT-SR-32.13 (parcial; completa con UT-MCP-27.08 [pendiente])` por `UT-SR-32.13, UT-MCP-27.08`.
- `AC-175`: cambiar `UT-CFG-11.01–.04 (parcial; completa con UT-MCP-27.01–.07, UT-MCP-27.09 y UT-CLI-27.01 [pendiente])` por `UT-CFG-11.01–.04, UT-MCP-27.01–.07, UT-MCP-27.09, UT-CLI-27.01`.
