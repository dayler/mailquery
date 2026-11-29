# Registro de ejecución — remitente-exchange

Se rellena al cerrar cada milestone y cada lote, y en cada relanzamiento.

**Tabla: Registro de ejecución**

| Fecha | Milestone o lote | Estado anterior → nuevo | Resultado de la suite | Evidencia | HITL / notas |
|---|---|---|---|---|---|
| 2026-11-29 | Desviación de entorno | — | — | — | Rutas de trabajo del plan sustituidas: logs en `/tmp/mailquery-logs/remitente-exchange/M<NN>/` y worktrees en `/tmp/mailquery-wt/remitente-exchange-m<NN>` (el sandbox deniega `../mailquery-logs` y `../mailquery-wt`); intérprete absoluto `/Users/dayler/dev/github/mailquery/.venv/bin/python`; cada worktree crea `.vscode/diff/vulsCount.txt` con `0/0` antes de su primer commit porque el hook `pre-commit` lo lee relativo a `pwd` |
| 2026-11-28 | Validación del plan | sin validar → listo | — | 2 revisiones independientes (1ª: 2 bloqueantes, 2 no bloqueantes; revalidación 1/2: 0 bloqueantes, 3 no bloqueantes, todos corregidos) | Sin preguntas pendientes |
| 2026-11-29 | Aprobación del plan | sin aprobar → aprobado | — | Ariel Salazar Hinojosa | Aprobado para implementación |
| 2026-11-29 | M01 — Lista blanca COM y doble de Outlook | 🟡 → 🟢 | 1751 tests, `OK (skipped=8)` en `365c038`; 0 fallos nuevos | `evidence/M01.md` | Sin HITL; `OL-01.01`, `OL-01.04` y `OL-01.05` verdes; integrado en el lote con `--no-ff` (`983a8a9`) |
| 2026-11-29 | M02 — Resolución de identidad Exchange en el driver | 🟡 → 🟢 | 1757 tests, `OK (skipped=8)` en `f6d6794`; 0 fallos nuevos | `evidence/M02.md` | Sin HITL; `OL-16.03` a `OL-16.09` verdes; integrado con `--no-ff` (`8b61bfd`) |
| 2026-11-29 | M03 — Comandos CLI, gate de solo lectura y regresión | 🟡 → 🟢 | 1760 tests, `OK (skipped=8)` en `a97facb`; 0 fallos nuevos | `evidence/M03.md` | Sin HITL; `OL-16.10`, `OL-16.11` y `OL-30` verdes; integrado con `--no-ff` (`4024ff8`) |
| 2026-11-29 | Lote 1 (M01, M02, M03) | 🟡 → 🟢 | suite local del lote: 1760 tests, `OK (skipped=8)` en `a97facb`; integración `--no-ff` en `4f169f9` | `evidence/M01.md` a `evidence/M03.md` | Sin HITL; CI del PR pendiente |
| 2026-11-29 | SMOKE con Outlook real | no ejecutado | — | — | Se saltan: la máquina es macOS y no hay Outlook clásico ni COM; los grupos `SMOKE` de Outlook del catálogo solo corren en Windows con Outlook. El plan no añade casos `SMOKE` nuevos. |
| 2026-11-29 | Lote 1 — matriz del PR | 🟡 → 🟢 | 15 de 15 jobs verdes en la corrida https://github.com/dayler/mailquery/actions/runs/46246492358 (12 de suite y 3 de instaladores) | — | PR abierto: https://github.com/dayler/mailquery/pull/22 |
| 2026-11-29 | Lote 1 — matriz del PR tras el commit de conciliación | 🟢 → 🟢 | 15 de 15 jobs verdes en la corrida https://github.com/dayler/mailquery/actions/runs/46247750151, que valida el árbol de `bd9b664` | — | El commit de conciliación se rehízo con `--amend` y `--force-with-lease` para dejar en él la fila de la corrida anterior (`1dcc587` → `bd9b664`); la corrida citada es la que valida el árbol final y es la tercera del presupuesto |
| 2026-11-29 | Fase 3 — Conciliación | 🟡 → 🟢 | 1760 tests, `OK (skipped=8)`; `doc_14` y `doc_15` verdes | PRD versión 2.11 | Unidad `conciliado (2026-11-29)`; SMOKE de Outlook saltados por no haber Outlook en macOS |
| 2026-11-29 | Deuda de SMOKE en Windows | — | — | — | Pendiente antes de cerrar la unidad en Windows: ejecutar un `SMOKE` en un host Windows con Outlook clásico que llame a `NameSpace.CompareEntryIDs` (riesgo aceptado R-05 de `DECISIONES.md`; pregunta I-09 de la revisión). En macOS no se puede: no hay Outlook ni COM |
| 2026-11-29 | Revisión independiente (ronda 1) | 🟢 → 🟢 | 1761 tests, `OK (skipped=8)`; los 8 saltos son los de la línea base (`UT-INS-01.01` a `.03`, `InstallPs1Test` ×2, `OL-05.02`, `SMOKE-ATT-OL`, `SMOKE-MCP.05`) | `docs/plan/remitente-exchange/evidence/M02.md`, `M03.md` | 0 bloqueantes, 8 no bloqueantes y 1 pregunta: I-01 a I-08 corregidos (saltos, corrida de CI, fila suelta, D-06, `OL-16.12`, `OL-16.06`, títulos de tabla, ramas y worktree); I-09 resuelta por el lead como riesgo aceptado R-05 |
