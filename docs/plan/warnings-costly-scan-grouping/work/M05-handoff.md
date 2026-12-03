# Handoff M05 — Parte A completada

## Hecho

- Creado `tests/test_warnings_integration.py` (419 líneas, ≤ 1.050) con `UT-OUT-06.01`…`UT-OUT-06.05`.
- Grupo en verde: `python3 scripts/run-test.py one discover -s tests -t . -k ut_out_06` → `Ran 5 tests`, `OK`, `exit=0`.
- Copiado el contexto de lanzamiento (commit base `09a428d` y línea base de suite) en `M05-integration-and-mcp.md`.
- Evidencia en `evidence/M05.md`; propuestas en `work/M05-proposals.md`.
- Commit de la Parte A: `5a480ad` (más el commit de esta evidencia y del handoff).

## Pendiente (Parte B)

1. `UT-OUT-06.06`…`.10`: `--max-bytes` en `search` (plano y `--group-by`), `new` y `show`, y paridad `--compact`.
2. Paridad MCP con `mailquery mcp serve`. **Renombrar el grupo a `UT-MCP-23`**: `UT-MCP-21` ya está usado por `text_any` y `UT-MCP-22` por `matches` en `docs/tests/mcp-server.md`.
3. Incrementar `__version__` de `"3.0.0a5"` a `"3.0.0a6"` en `src/mailquery/__init__.py`.
4. Puertas finales: `tests.test_packaging`, `tests.test_readonly`, suite completa y cobertura de módulos tocados. Usar el venv compartido (`scripts/run-test.py` lo resuelve): el `python3` del host no tiene `coverage`.

## Siguiente comando

```
python3 scripts/run-test.py one discover -s tests -t . -k ut_out_06
```

## Fallos conocidos de la línea base

Suite completa en `09a428d`: `Ran 2136 tests`, `FAILED (failures=14, errors=2, skipped=10)`; los 16 fallos/errores están en `tests/test_smoke.py` (macOS sin Full Disk Access), 0 fuera de ese módulo. No se ejecutó la suite completa en la Parte A.