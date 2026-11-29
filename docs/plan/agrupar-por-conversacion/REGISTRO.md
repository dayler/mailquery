# Registro de ejecución — agrupar-por-conversacion

Se rellena al cerrar cada milestone y cada lote, y en cada relanzamiento.

**Tabla: Registro de ejecución**

| Fecha | Milestone o lote | Estado anterior → nuevo | Resultado de la suite | Evidencia | HITL / notas |
|---|---|---|---|---|---|
| 2026-11-29 | Desviación de entorno (sandbox de escritura) | — | — | — | El sandbox deniega escribir fuera del repositorio salvo `/tmp`: los logs van a `/tmp/mailquery-logs/agrupar-por-conversacion/M<NN>/`, los worktrees a `/tmp/mailquery-wt/agrupar-por-conversacion-m<NN>` y el intérprete es la ruta absoluta `/Users/dayler/dev/github/mailquery/.venv/bin/python`. Sin cambios en IDs, gates, alcances ni rangos de línea. |
| 2026-11-28 | Validación del plan | sin validar → listo | — | 3 revisiones independientes (1 inicial + 2 revalidaciones); 0 bloqueantes pendientes | 13 hallazgos corregidos (5 bloqueantes y 8 no bloqueantes) |
| 2026-11-29 | Aprobación del plan | sin aprobar → aprobado | — | — | Aprobado por Ariel Salazar Hinojosa |
| 2026-11-29 | Fase 0 | ⚪ → 🟢 | línea base de `develop` en `e549de4`: 1717 tests, OK (skipped=8) | `docs/tests/` con UT-BE-05, OL-37, UT-FLD-08, UT-GRP-11, UT-MD-08, OL-38, UT-CW-14, UT-MCP-14 y DOC-20 `[pendiente]`, filas de AC-82 a AC-84 y casos afectados `[por actualizar]`; `feature/agrupar-por-conversacion-lote-1` creada | IDs libres comprobados; ningún `docs/tests/` pasa de 300 líneas |
| 2026-11-29 | Lanzamiento de M01 | ⚪ → 🟡 | — | — | base `7270890`; worktree `/tmp/mailquery-wt/agrupar-por-conversacion-m01` |
| 2026-11-29 | Lanzamiento de M02 | ⚪ → 🟡 | — | — | base `7270890`; worktree `/tmp/mailquery-wt/agrupar-por-conversacion-m02` |
| 2026-11-29 | M01 cerrado (gate local) | 🟡 → 🟢 | 1720 tests, OK (skipped=8) en 174 s, contra la línea base de 1717 | `evidence/M01.md`; commit `ac5711b` | `UT-BE-05` 3/3; `-k test_backends` 39 OK; `-k test_tc_03` 2 OK; cobertura `apple_mail.py` 88.7 % y `base.py` 98.5 % |
| 2026-11-29 | M02 cerrado (gate local) | 🟡 → 🟢 | 1721 tests, OK (skipped=8) en 203 s, contra la línea base de 1717 | `evidence/M02.md`; commit `da63396` | `OL-37` 4/4; `-k test_outlook` 278 OK (1 salto conocido); `-k test_tc_03` 2 OK; cobertura `outlook.py` 90.1 % |
| 2026-11-29 | M03 cerrado (gate local) | 🟡 → 🟢 | 1736 tests, OK (skipped=8) en 201 s, contra la línea base de 1717 | `evidence/M03.md`; commit `855fd7e` | `UT-FLD-08` 5/5 y `UT-GRP-11` 7/7; `DOC-10`, `DOC-11`, `TC-01` a `TC-03` verdes; 8 goldens de `show` solo añaden `"conversation_id": null`; cobertura `search.py` 94.4 % y `cli.py` 92.7 % |
| 2026-11-29 | Lote 1 integrado (M01, M02, M03) | 🟡 → 🟢 | matriz del PR verde: 15/15 jobs (12 de suite y 3 de instaladores) | PR #21; corrida https://github.com/dayler/mailquery/actions/runs/46232087791 | integración `--no-ff` de `feature/agrupar-por-conversacion-lote-1` en la rama de la unidad; diff acumulado dentro de los alcances de escritura |
| 2026-11-29 | Lote 2 abierto | ⚪ → 🟡 | — | rama `feature/agrupar-por-conversacion-lote-2` desde el tip de la unidad (`71cff07`) | matriz del PR del lote 1 verde antes de abrirlo |
| 2026-11-29 | Lanzamiento de M04 | ⚪ → 🟡 | — | — | base `71cff07`; worktree `/tmp/mailquery-wt/agrupar-por-conversacion-m04` |
| 2026-11-29 | Lanzamiento de M05 | ⚪ → 🟡 | — | — | base `71cff07`; worktree `/tmp/mailquery-wt/agrupar-por-conversacion-m05` |
| 2026-11-29 | M04 cerrado (gate local) | 🟡 → 🟢 | 1746 tests, OK (skipped=8) en 159 s | `evidence/M04.md`; commit `2e843cc` | `UT-MD-08` 4/4, `OL-38` 4/4, `UT-CW-14` 2/2; `src/` sin cambios |
| 2026-11-29 | M05 cerrado (gate local) | 🟡 → 🟢 | 1740 tests, OK (skipped=8) en 165 s | `evidence/M05.md`; commit `6cebb92` | `UT-MCP-14` 2/2, `DOC-20` 2/2; `doc_14`, `doc_15` y `test_tc_03` verdes; `src/` sin cambios |
| 2026-11-29 | Lote 2 integrado (M04, M05) | 🟡 → 🟢 | matriz del PR verde: 15/15 jobs | corrida https://github.com/dayler/mailquery/actions/runs/46234568664 | integración `--no-ff` de `feature/agrupar-por-conversacion-lote-2` en la rama de la unidad |
| 2026-11-29 | Fase 3: `Envelope Index` real (D-08) | — | — | `evidence/FASE3.md` | 66.756 mensajes, columna presente, 1.634 hilos y 107 conversaciones compartidas entre INBOX y enviados; sin desviación |
| 2026-11-29 | Fase 3: SMOKE (D-09) | — | SMOKE de Apple Mail y MCP verdes en esta máquina; SMOKE de Outlook real saltadas | — | sin Outlook clásico en macOS |
| 2026-11-29 | Fase 3: conciliación | implementado → conciliado | 1750 tests, OK (skipped=8) en 163 s | commit `7f61828`; `evidence/FASE3.md` | PRD 2.10; 21 filas en `conciliado`; `doc_14` y `doc_15` verdes |
| 2026-11-29 | Conciliación verificada en CI | — | matriz del PR verde: 15/15 jobs | corrida https://github.com/dayler/mailquery/actions/runs/46235138753 | PRD 2.10 con la unidad `conciliado`; `doc_14` y `doc_15` en la matriz |
| 2026-11-29 | Veredicto de la implementación | — | 1750 tests, OK (skipped=8) en la rama | revisión independiente no ejecutada | **bloqueado**: la sesión no puede lanzar subagentes y la revisión con `assets/impl-reviewer-brief.md` no se hizo; la verificación interna del orquestador no encontró bloqueantes |
| 2026-11-29 | Lote 2: tercera corrida de la matriz (margen) | — | matriz verde: 15/15 jobs | corrida https://github.com/dayler/mailquery/actions/runs/46235905055 sobre `668b154` | cierra la corrida de margen del presupuesto del lote 2 |
| 2026-11-29 | Correcciones del bucle de tests | — | — | — | 1 a 2 intentos por test: `UT-FLD-08.02` (orden de campos con `--fields`), `UT-MD-08.01` (espía del cuerpo mal acotado), `UT-MD-08.02` (el grupo `null` incluye el almacén Apple Mail), `UT-MD-08.03` (escritura sobre un store ya abierto), `OL-38.01` (campos no entregados), `OL-38.04` (campo ausente en la fila por defecto) y `UT-CW-14.01` (URL sembrada en el cuerpo). La ronda de revisión cerró los huecos de cobertura de **I-02** (`UT-MD-08.02` no comprobaba la parte de AC-82) y **I-03** (`OL-38.02` no distinguía leer la tabla de no leerla) |
| 2026-11-29 | Deuda conocida: colisión de IDs con `filtros-de-exclusion` | — | — | — | ese plan (ola 4) asigna `OL-37.01`–`.03` y `UT-MD-08.01`–`.02` a su AC-117; esta unidad concilia primero, así que `filtros-de-exclusion` renumera en su fase 0. No se tocan los archivos de ese plan |
