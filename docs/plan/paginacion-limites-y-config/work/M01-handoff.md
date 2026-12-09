# Relevo M01 — Núcleo de configuración en 3 raíces y `McpConfig`

- **Estado:** implementación, pruebas y compuertas completas; `verify-milestone.py` PASS con árbol limpio.
- **Hecho:**
  - `src/mailquery/config_schema.py` (763 líneas) con constantes, dataclasses, `McpConfig`, parseo estricto de `[scope]`/`[commands]`/`[runtime]` y adaptador temporal de las seis secciones heredadas.
  - `src/mailquery/config.py` reducido de 1238 a 706 líneas; conserva carga estricta/tolerante y resolución de scope, y reexporta la API pública.
  - `tests/test_config_reorg.py` con `UT-CFG-11.01`–`.08` (8 tests, en verde).
  - Evidencia en `docs/plan/paginacion-limites-y-config/evidence/M01.md`; propuestas en `work/M01-proposals.md`.
- **Pendiente:**
  - Aplicar las propuestas de `docs/tests/cli-config.md`, `TEST-CATALOG.md` y `acceptance-matrix.md` (solo orquestador).
- **Siguiente comando:**
  - Ninguno del milestone; el orquestador aplica las propuestas y cierra.
- **Fallos abiertos:** solo los 16 fallos conocidos de `tests/test_smoke.py` por falta de Full Disk Access en macOS; la suite no muestra regresiones.
