# Cierre scribe-b5 — sync de documentos compartidos del lote 5

- **Rol:** scribe-b5 (solo documentos compartidos; sin `src/`, `tests/`, `scripts/`, `docs/changes/*`).
- **Worktree / rama:** `/Users/dayler/dev/github/mailquery/.worktrees/batch-5` · `feature/plugins-agnosticos-y-telemetria-batch-5`.
- **Base:** `aedfe62` (brief + addendum); delta: gate runner-b5 PASS (suite 2613 con solo los 2 known-failures preexistentes `test_doc_15_08`/`test_doc_15_10` → reconcile-uc1, 11 host skips, cov 93.1 %, packaging 38/38 sin skip) y M17/M18 mergeados (done=23/23).

## Aplicado

- **Catálogos `docs/tests/`:**
  - Alta `UT-CFG-13` (`cli-config.md`, 6 casos .01–.06).
  - Alta `UT-LOG-07` (`log-output.md`, unitarios .01–.44 y e2e .50–.54).
  - Extensión `UT-BE-06.05/.06` (`state-backends.md`, frontera perezosa de telemetría y versión/límites).
  - `acceptance-matrix.md`: filas AC-191…AC-196.
  - `TEST-CATALOG.md`: `tests/test_telemetry.py` añadido a las filas `UT-CFG` y `UT-LOG`.
- **`TRAZABILIDAD.md`:** AC-191…AC-196 en ✅ (M17, M18) con tests reales (`UT-CFG-13.01–.06`, `UT-LOG-07.*`, `UT-BE-06.05–.06`) y pie con cierre del lote 5.
- **Luces de fases ✅:** `M17-telemetry-config-core.md` (fases 1–3 y fila de progreso), `MASTER-PLAN.md` (fase 1 Implementación). M18 ya estaba ✅; las luces de milestones no se tocan (orquestador).
- **`BITACORA.md`:** regenerada solo tabla con `plan-log.py render` (64 filas, sin narrativa).
- **Documentos consumidores:** `docs/INTERFACES.md` y `docs/security/threat-model.md` ya actualizados por M18; no faltaba nada. `SKILL.md`, `config.example.toml` y READMEs sin tocar (AC-192).

## Pendiente / notas

- `docs/changes/*` no tocado: el estado `implementado` de UC 2 y las tablas RC-01…RC-11 (M18) / RC-01, RC-04…RC-07 (M17) los registra el orquestador.
- Known-failures `test_doc_15_08`/`test_doc_15_10` (UC 1 en `implementado` con RC/docs `pendiente`) los resuelve reconcile-uc1.
- Suites/cobertura: no ejecutadas por el scribe (no es su rol).
