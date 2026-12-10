# Relevo M09

- **Hecho:** `mcp_server.py` oculta `raw_cursor`, amplía `SERVER_INSTRUCTIONS` e inyecta `--max-bytes` en `search`/`new`/`show`; `tests/test_mcp_max_bytes.py` creado; `runner.calls` ajustados; `one`, `suite`, `cov` y `verify-milestone.py` ejecutados.
- **Pendiente:** nada de implementación; falta que el orquestador aplique `work/M09-proposals.md` y cierre el milestone.
- **Siguiente comando:** `git log --oneline 8c4599f..HEAD` (dos commits: `b6cc17a`, `414d12a`).
- **Fallos abiertos:** los 16 casos conocidos de `tests/test_smoke.py` por `E_PERMISSION` del entorno; ningún fallo nuevo.
- **Desviación conocida:** `UT-MCP-27.06` con `config.toml` ausente responde sin `E_CONFIG_INVALID`; solo el valor inválido lo produce.
