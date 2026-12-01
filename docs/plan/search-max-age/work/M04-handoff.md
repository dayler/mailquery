# Entrega — M04

**Estado propuesto:** listo para verificación del orquestador.

**Hecho:**
- `_tool_definition()` añade a `required` del `inputSchema` toda opción del subparser con `action.required == True` (D-05, sin lógica por nombre).
- `build_argv()` valida cada parámetro de `required` distinto de `uid` y lanza `E_USAGE` ("the <name> parameter is required") antes de cualquier proceso hijo.
- Grupo nuevo `UT-MCP-20.01–.04` (AC-127) en `tests/test_mcp_server.py`; todas las llamadas existentes a la herramienta `search` sin `since` actualizadas; llamada MCP de `tests/test_smoke.py` (SMOKE-MCP.04) con `since`.
- Gates: grupo `ut_mcp_20` OK (4/4); suite completa `Ran 2008 tests, OK (skipped=9), exit 0` (los 3 transitorios 09_02/13_01/13_02 en verde); cobertura `mcp_server.py` 93.8 % líneas / 89.9 % ramas; `git diff --check` limpio.
- Commiteados en `feature/search-max-age-m04`: código+tests (`cee257c`) y documentos de plan (este commit).

**Pendiente (orquestador):** aplicar `work/M04-proposals.md` — RC-04 → `implementado` en `docs/changes/search-max-age.md`; quitar `[pendiente]` a UT-MCP-20.01–.04 en `docs/tests/mcp-server.md`; AC-127 en la matriz sin cambios; estado AC-127 en `TRACEABILITY.md` → 🟢; cerrar M04 en `LOG.md`/MASTER-PLAN.

**Siguiente comando de verificación:**
```bash
PYTHON="$(git rev-parse --git-common-dir)/../.venv/bin/python"
"$PYTHON" -B -m unittest discover -s tests -t . -v -k ut_mcp_20
git diff --check feature/search-max-age-batch-1...HEAD
git diff --stat feature/search-max-age-batch-1...HEAD
```

**Fallos abiertos:** ninguno (skips de ventana temporal de smoke: 9, igual que el baseline, no son fallos).