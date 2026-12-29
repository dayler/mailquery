# Scribe-b5 addendum (completa work/scribe-b5-brief.md)

- **Catálogos `docs/tests/*` según proposals M17/M18:** altas `UT-CFG-13` (config telemetría, `cli-config.md`), `UT-LOG-07` unit + e2e `.50–.54` (`log-output.md`), extensión `UT-BE-06.05/.06` (frontera perezosa telemetry/telemetry_hooks + versión, catálogo de arquitectura donde viva UT-BE-06) y filas de `acceptance-matrix.md` que pidan las proposals (AC-191..196). Verifica antes de añadir: no duplicar entradas ya aplicadas.
- **RC-01..RC-11 (M18) y RC-01/04/05/06/07 (M17):** aplicar a los documentos consumidores que las proposals indiquen (p. ej. `docs/INTERFACES.md` solo lo que falte tras M18, threat-model ya actualizado por M18). No tocar SKILL.md/config.example.toml/READMEs para exponer `[runtime.telemetry]` (AC-192 lo prohíbe; hay test que lo comprueba).
- **TRAZABILIDAD.md:** AC-191..196 ✅ con M17/M18 y tests reales (UT-CFG-13, UT-LOG-07, UT-BE-06.05/.06); AC-192 ya referencia UT-CFG-13 (corregido en wave 12).
- **Known-failures abiertos:** `test_doc_15_08`/`test_doc_15_10` (test_changes_structure) por UC1 en `implementado` con RC/docs `pendiente`; los resuelve la conciliación PRD (reconcile-uc1), NO este scribe. No editar `docs/changes/*` para "arreglarlos".
- **Luces de fases ✅** en briefs M17/M18 y MASTER-PLAN (fases completadas); M17/M18 ya 🟢.
- **NO editar `docs/changes/*`:** el paso de UC2 a `implementado` lo hace el orquestador (edición puntual), no el scribe.
- **Render:** `plan-log.py render` → BITACORA.md solo tabla (ya en el brief).