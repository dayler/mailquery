# Registro de ejecución — search-matches

Se completa al cerrar cada milestone, cada lote y en cada relanzamiento.

**Tabla: Registro de ejecución**

| Fecha | Milestone o lote | Estado anterior → nuevo | Resultado de la suite | Evidencia | HITL / notas |
|---|---|---|---|---|---|
| 2026-12-02 | Plan inicial | — → ⚪ (Fase 0 🔴) | — | — | Plan redactado contra `docs/changes/search-matches.md` (commit `4dcb1a4`). Fase 0 bloqueada por `D-01` (`SPEC` en `borrador`). |
| 2026-12-02 | Validación (`--check`) | no validado → bloqueado | — | — | 2 revisiones independientes (1 inicial + 1 revalidación, tope 2). Corregidos todos los hallazgos internos del plan (topes de líneas totales, `test-retries`, mensaje `UT-GRP-05.04`, importación circular `output`/`matches`, consistencia de `[pendiente]`/`TEST-CATALOG.md`/`RC-01…RC-09` y caso mixto de `--text`). Queda 1 bloqueante externo: `D-01` (`SPEC` en `borrador` sin aprobación ni IDs definitivos). |
| 2026-12-02 | Aprobación de unidad y plan | bloqueado (Fase 0 🔴) → listo y aprobado (Fase 0 ⚪) | — | — | `docs/changes/search-matches.md` aprobada por Ariel Salazar Hinojosa con IDs definitivos (`RF-98`, `AC-134…AC-139`), resolviendo `D-01`; plan aprobado por orden del dueño sin corrida adicional de `--check`. |
| 2026-12-02 | Fase 0 | ⚪ → 🟢 | 2050 tests, OK (skipped=8), exit 0 (`baseline-suite.log`) | — | Sonda `MPLAN-PROBE-OK` con `deepseek-account/deepseek-flash`. Ramas `feature/search-matches` y `feature/search-matches-batch-1` creadas desde `develop` (`527b0e1`). `D-07`: grupos renumerados a `UT-SR-26…29`, `UT-MCP-22`, `DOC-28` y topes legados rebasados al tip (`search.py` 3.393, `cli.py` 3.378, `test_packaging.py` 738); `D-06` resuelto (filas en los archivos existentes). Definiciones `[pendiente]` registradas en `docs/tests/search.md`, `mcp-server.md` y `docs-packaging.md`. |
| 2026-12-02 | Reinicio por orden del dueño | Fase 0 🟢 se conserva; milestones ⚪ | línea base reutilizada (solo cambios de docs/reglas desde `527b0e1`) | — | El dueño modificó mínimamente el plan: worktrees en `.worktrees/m<NN>` ignorados por `.gitignore`, borrado inmediato tras el merge (`RULES.md`, skill `mplan`, `.gitignore`; commit `7a7a282`, incluidos los ajustes del plan `warnings-costly-scan-grouping` ya presentes en el árbol). Rama residual `feature/search-matches-m01` eliminada y batch-1 sincronizado. Se relanza la ejecución desde cero con `deepseek-account/deepseek-flash`. |
