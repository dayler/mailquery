# Registro de ejecución — cuerpo-sin-citas

Se rellena al cerrar cada milestone y cada lote, y en cada relanzamiento.

**Tabla: Registro de ejecución**

| Fecha | Milestone o lote | Estado anterior → nuevo | Resultado de la suite | Evidencia | HITL / notas |
|---|---|---|---|---|---|
| 2026-11-29 | Infraestructura de la ejecución (desviación) | — | — | — | El sandbox deniega escribir fuera del repositorio salvo `/tmp`: logs en `/tmp/mailquery-logs/cuerpo-sin-citas/M<NN>/`, worktrees en `/tmp/mailquery-wt/cuerpo-sin-citas-m<NN>`, intérprete `/Users/dayler/dev/github/mailquery/.venv/bin/python`. Cada worktree crea `.vscode/diff/vulsCount.txt` con `0/0` antes del primer commit (lo lee el `pre-commit` de la herramienta de commits en `pwd`; `.vscode/` está ignorado). Sin subagentes: el orquestador implementa los seis milestones. |
| 2026-11-29 | Fase 0 | 🔴 → 🟡 | `develop` `c96132a`: 1849 tests, `OK (skipped=8)` | — | D-01 resuelta (`show-varios-uid` `conciliado`); IDs reasignados `OL-40` → OL-41 y `UT-SR-19` → UT-SR-20; briefs recolocados por encabezado. |
| 2026-11-28 | Validación del plan (`/mplan --check`) | sin validar → listo | — | 3 revisiones independientes (1 inicial + 2 revalidaciones, límite 3) | Ronda 1: 4 bloqueantes + 3 no bloqueantes corregidos; Ronda 2: 3 bloqueantes + 2 no bloqueantes corregidos; Ronda 3: 0 bloqueantes, 3 no bloqueantes (V-01 corregido, V-02/V-03 cubiertos por fase 0 y D-01) |
| 2026-11-29 | Aprobación del plan (`/mplan --approve`) | sin aprobar → aprobado | — | — | Aprobado por Ariel Salazar Hinojosa. Fase 0 sigue 🔴 por la dependencia `show-varios-uid` (`D-01`). |
| 2026-11-29 | M01 | ⚪ → 🟢 | 1859 tests, `OK (skipped=9)`; 1849 de línea base + 10 nuevos | `work/M01-evidencia.md` | Fixtures `tests/fixtures/quotes/` (42), grupos `UT-CNT-10` y `UT-CNT-11`; integrado en `feature/cuerpo-sin-citas-lote-1` con `--no-ff` (`e9af477`). |
| 2026-11-29 | M02 | ⚪ → 🟢 | 1866 tests, `OK (skipped=9)` | `work/M02-evidencia.md` | `strip_quoted_text`, `truncate_body` y `make_snippet` seguro; integrado con `--no-ff`. |
| 2026-11-29 | M03 | ⚪ → 🟢 | 1872 tests, `OK (skipped=9)` | `work/M03-evidencia.md` | `quote_segments` y `reply_evidence` en `BodyRow`, Apple Mail y Outlook; `OL-41` (el `OL-40` del brief estaba tomado); integrado con `--no-ff`. |
| 2026-11-29 | M04 | ⚪ → 🟢 | 1886 tests con los 3 fallos de documentación que admite D-08 | `work/M04-evidencia.md` | `--keep-quoted`, `quoted_chars`, `body.quoted_chars` y truncado seguro; 8 goldens con una línea nueva; integrado con `--no-ff`. |
| 2026-11-29 | M05 | ⚪ → 🟢 | 1891 tests con los 3 fallos de documentación de D-08 | `work/M05-evidencia.md` | `UT-MCP-16` y `UT-MD-11`; `mcp_server.py` no necesitó cambios; integrado con `--no-ff`. |
| 2026-11-29 | M06 | ⚪ → 🟢 | 1889 tests `OK` (rama de M06 sin M05) | `work/M06-evidencia.md` | README, skill, INTERFACES, recetas y threat model; `DOC-22`; cierra la deuda de D-08. |
| 2026-11-29 | Lote 1 (M01–M03) | ⚪ → 🟢 | 1872 tests, `OK (skipped=9)` | — | Integrado en `feature/cuerpo-sin-citas` con `--no-ff` (`1b6203c`); PR #24 abierto contra `develop`. |
| 2026-11-29 | Lote 2 (M04–M06) | ⚪ → 🟢 | 1894 tests, `OK (skipped=9)` | `/tmp/mailquery-logs/cuerpo-sin-citas/M06/batch2-suite.log` | Integrado con `--no-ff`; pendiente la corrida de CI en el PR. |
| 2026-11-29 | CI del PR #24 | — | matriz completa verde | https://github.com/dayler/mailquery/actions/runs/46264706113 y …/runs/46267059084 | Dos corridas: una al cerrar el lote 1 (7m37s) y otra al cerrar el lote 2; 15 jobs cada una, todos en verde. |
| 2026-11-29 | Ramas de milestone y de lote | — | matriz verde | Corrida del último push del PR #24 | Los siete worktrees de la ejecución se eliminan (`/tmp/mailquery-wt/cuerpo-sin-citas-*`); las ramas de milestone y de lote se conservan porque el PR queda abierto (`--merge off`). |
| 2026-11-29 | Fase 3 (conciliación) | 🟡 → 🟢 | 1894 tests, `OK (skipped=9)`; `doc_14` y `doc_15` verdes | `/tmp/mailquery-logs/cuerpo-sin-citas/F3/` | Intercambio de IDs (D-12): la unidad toma RF-91 y AC-93…AC-105; PRD a la versión 2.13 con su fila en `HISTORIAL.md`; 40 filas `RC` y 9 ítems `CL` conciliados; búsqueda de textos obsoletos de `CL-06` sin resultados; SMOKE no ejecutadas (no hay cliente real en este entorno, D-09). |
