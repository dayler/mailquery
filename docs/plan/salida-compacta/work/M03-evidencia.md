# Evidencia cruda — M03 (salida compacta en el servidor MCP)

- **Commit base:** `c40aef4` (lote 1 con M01 y M02). **Rama:** `feature/salida-compacta-m03`.
- **Suite completa:** `Ran 1871 tests in 162.740s` / `OK (skipped=9)` (línea base 1849 / `OK (skipped=8)`; el salto adicional es un SMOKE que depende del cliente real, en uso por otra sesión). Log: `/tmp/mailquery-logs/salida-compacta/M03/suite.log`.
- **Grupos solos:** `-k ut_mcp_16 -k ut_mcp` → `Ran 83 tests`, `OK`; módulo `tests.test_mcp_server` → 83 tests, `OK`.
- **`git diff --check`:** limpio. **Alcance:** `src/mailquery/mcp_server.py` y `tests/test_mcp_server.py`.
- **Cambios:** `compact` en `_SKIPPED_ACTIONS`; `--compact` antes del comando en el argv del hijo (`[intérprete, -P, -m, mailquery, --compact, …]`) y contabilizado en `_check_argv_length`; `_error_result` serializa con `dumps_json(..., compact=True)`; `content[0].text` sigue siendo el `stdout` del hijo sin el `\n` final.
- **Tests nuevos:** `UT-MCP-17.01`–`.04` (AC-109, AC-71, AC-72, AC-73).
- **Tests existentes cambiados:** `UT-MCP-04.01`, `.02`, `.07`, `UT-MCP-05.06`, `UT-MCP-06.08` y `UT-MCP-13.01` (argv con `--compact` y comparaciones de error en una línea); import de `dumps_json` retirado al quedar sin uso.
- **Ejecutor real:** las seis herramientas devuelven una sola línea idéntica a `mailquery --compact <cmd>` sin el `\n` final; `search` con `since: bogus` da `E_BAD_TIME` con `isError: true`.
- **Prueba de los SMOKE:** `-k test_smoke` bajo carga concurrente falla en `SMOKE-NEW.07`/`.10` por la `~/.mailquery` real compartida, no por el cambio.
