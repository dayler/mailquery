# Relevo M01 — Núcleo de configuración en 3 raíces y `McpConfig`

- **Estado:** implementación y pruebas completas; pendiente solo confirmar `verify-milestone.py` sobre el commit final y actualizar su resultado en la evidencia.
- **Hecho:**
  - `src/mailquery/config_schema.py` (763 líneas) con constantes, dataclasses, `McpConfig`, parseo estricto de `[scope]`/`[commands]`/`[runtime]` y adaptador temporal de las seis secciones heredadas.
  - `src/mailquery/config.py` reducido de 1238 a 706 líneas; conserva carga estricta/tolerante y resolución de scope, y reexporta la API pública.
  - `tests/test_config_reorg.py` con `UT-CFG-11.01`–`.08` (8 tests, en verde).
  - Evidencia en `docs/plan/paginacion-limites-y-config/evidence/M01.md`; propuestas en `work/M01-proposals.md`.
- **Pendiente:**
  - Confirmar el resultado de `verify-milestone.py` tras el commit de los documentos y anotarlo en la evidencia si difiere de PASS.
  - Aplicar las propuestas de `docs/tests/cli-config.md`, `TEST-CATALOG.md` y `acceptance-matrix.md` (solo orquestador).
- **Siguiente comando:**
  - `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 --worktree . --base 8b1d8ff897da25254a9fb237231e927ae3f80976`
- **Fallos abiertos:** solo los 16 fallos conocidos de `tests/test_smoke.py` por falta de Full Disk Access en macOS; la suite no muestra regresiones.
