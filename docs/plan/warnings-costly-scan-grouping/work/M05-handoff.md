# Handoff M05 — Partes A y B completadas

## Hecho

- `tests/test_warnings_integration.py` (764 líneas, ≤ 1.050) con `UT-OUT-06.01`…`.10` y `UT-MCP-23.01`…`.02`.
- `-k ut_out_06` → `Ran 10 tests`, `OK`, `exit=0`.
- `-k ut_mcp_23` → `Ran 2 tests`, `OK`, `exit=0`.
- `__version__` incrementado a `"3.0.0a6"` en `src/mailquery/__init__.py`.
- Puertas: `tests.test_packaging` (`Ran 36`, `OK (skipped=1)`), `tests.test_readonly` (`Ran 6`, `OK`), suite completa (`Ran 2148`, `FAILED (failures=14, errors=2, skipped=11)`, los 16 en `test_smoke`), cobertura de los módulos ejercitados 94,4 %.
- Evidencia en `evidence/M05.md`; propuestas en `work/M05-proposals.md`.
- Commits de la Parte B: tests, incremento de versión y esta documentación de plan.

## Pendiente para el orquestador

1. Aplicar las propuestas de `work/M05-proposals.md` (`docs/tests/log-output.md`, `docs/tests/mcp-server.md`, `docs/tests/acceptance-matrix.md`) y pasar `RC-01`…`RC-08` a `implementado` al conciliar.
2. Revisar la divergencia de rama: `feature/warnings-costly-scan-grouping-m05` parte de `09a428d`, mientras `feature/warnings-costly-scan-grouping-batch-2` ya contiene M04 en su tip. La puerta `...batch-2...HEAD` (tres puntos) está limpia.

## Fallos conocidos de la línea base

Suite completa en `09a428d`: `Ran 2136 tests`, `FAILED (failures=14, errors=2, skipped=10)`; los 16 fallos/errores están en `tests/test_smoke.py` (macOS sin Full Disk Access), 0 fuera de ese módulo. En la Parte B: `Ran 2148 tests` (12 nuevas) con los mismos 14+2 fallos y `skipped=11` (condiciones del store real del host).