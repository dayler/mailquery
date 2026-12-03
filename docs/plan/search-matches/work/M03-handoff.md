# Handoff M03 — Verificación del parámetro `matches` en el servidor MCP

## Hecho

- `tests/test_mcp_matches.py` nuevo (286 líneas, 6 métodos, `UT-MCP-22.01`–`.05`)
  en verde, incluida la verificación de que `mcp_server.tool_definitions` y
  `build_argv` derivan `matches` del `search_parser` sin tocar `src/`.
- Gates ejecutados: `tests.test_mcp_matches` (6, OK), `tests.test_mcp_server`
  (98, OK), suite completa `Ran 2092`, `OK (skipped=9)`, exit 0, y cobertura de
  `src/mailquery/mcp_server.py` 93.8 % (≥ 85 %).
- Evidencia en `docs/plan/search-matches/evidence/M03.md`; propuestas en
  `docs/plan/search-matches/work/M03-proposals.md`; brief con placeholders de
  lanzamiento, luces de fase y registro de progreso actualizados.

## Pendiente

- Nada de implementación: no hubo discrepancia real en `mcp_server.py`. Queda
  solo aplicar las propuestas de documentos compartidos en la integración.

## Próximo comando

```sh
python3 scripts/run-test.py one tests.test_mcp_matches
```

## Fallos abiertos

Ninguno.
