# Evidencia — Cierre del lote 1 (search-matches)

**Tabla: Gates de cierre del lote 1**

| Gate | Comando / log | Resultado |
|---|---|---|
| Suite completa | `scripts/run-test.py suite` → `/tmp/mailquery-plan-logs/search-matches/batch1-suite.log` | `Ran 2096 tests`, `OK (skipped=8)`, exit 0 |
| Cobertura módulos tocados | `scripts/run-test.py cov` → `/tmp/mailquery-plan-logs/search-matches/batch1-cov.log` (stdout en `batch1-cov-stdout.log`) | TOTAL 94,3 %; cada módulo ≥ 85 % |
| Legados sin crecimiento | `wc -l` | `output.py` 1931→1915, `cli.py` 3378→3328, `search.py` 3393→3392, `search_filters.py` 163→139 |
| Integración | `git merge --no-ff` | batch-1 → `feature/search-matches` (`9791d2d`) |
| PR único | `gh pr create` | [#32](https://github.com/dayler/mailquery/pull/32) → `develop` |
| Matriz CI | run 47011158191 | `success`, 15/15 jobs (12 `test-suite` + 3 `install-scripts`) |

Nota: `watch-ci.py --sha 9791d2d` devolvió exit 2 / `error` / 0 jobs (falso negativo); el estado real se confirmó verde con `gh run view 47011158191` (conclusion `success`, todos los jobs `success`).

**Tabla: Cobertura de módulos tocados (batch 1)**

| Módulo | Stmts | Miss | Branch | BrPart | Cover |
|---|---|---|---|---|---|
| `src/mailquery/cli.py` | 1336 | 90 | 438 | 30 | 92.7% |
| `src/mailquery/matches.py` | 171 | 7 | 72 | 10 | 93.0% |
| `src/mailquery/mcp_server.py` | 353 | 15 | 178 | 18 | 93.8% |
| `src/mailquery/output.py` | 1103 | 35 | 574 | 25 | 96.1% |
| `src/mailquery/search.py` | 1310 | 60 | 462 | 23 | 94.3% |
| `src/mailquery/search_filters.py` | 55 | 2 | 26 | 1 | 96.3% |
| `src/mailquery/cli_validation.py` | — | — | — | — | 100% |
| `src/mailquery/cli_help.py` | — | — | — | — | 100% |
| **TOTAL** | 4364 | 209 | 1770 | 107 | **94.3%** |

## Revisión independiente de implementación

Revisor fresco (`deepseek-account/deepseek-flash`), brief `impl-reviewer-brief.md`, diff `develop...9791d2d`. Veredicto: implementación completa y consistente con RF-98 / AC-134–139. **0 bloqueantes, 5 no bloqueantes, 1 pregunta.** AC-134…AC-139 `verified`.

**Tabla: Hallazgos y resolución**

| ID | Severidad | Resolución |
|---|---|---|
| I-01 | no bloqueante | Tabla de cobertura guardada en esta evidencia y en `batch1-cov-stdout.log`. |
| I-02 | no bloqueante | `cli._execute` lee `args.include_matches` (valor validado) en lugar del flag crudo; `tests.test_cli`+`test_group_count` 267 OK, `test_search_matches`+`test_mcp_matches` 27 OK. |
| I-03 | no bloqueante | Fase 1 🟢; fila de cierre de lote en `LOG.md`. |
| I-04 | no bloqueante | Propiedad M02 sincronizada con D-08/D-09 (`search_filters.py`, `cli_help.py`, `matches.py`); eliminada entrada `work/M02-handoff.md` inexistente. |
| I-05 | no bloqueante | `UT-SR-27.05` reetiquetado AC-134 en docstring, `acceptance-matrix.md`, `TRACEABILITY.md` y `evidence/M02.md`. |
| I-06 | pregunta | Resuelta en D-10: archivos ordenados por el dueño se conservan en el PR. |

Veredicto de la implementación: **verified** (2026-12-03, revisiones 1/2).
