# Registro de ejecución — salida-compacta

Se rellena al cerrar cada milestone y cada lote, y en cada relanzamiento.

**Tabla: Registro de ejecución**

| Fecha | Milestone o lote | Estado anterior → nuevo | Resultado de la suite | Evidencia | HITL / notas |
|---|---|---|---|---|---|
| 2026-11-29 | Desviación de entorno | — → aplicada | — | — | Logs en `/tmp/mailquery-logs/salida-compacta/M<NN>/`, worktrees en `/tmp/mailquery-wt/salida-compacta-m<NN>` e intérprete absoluto `/Users/dayler/dev/github/mailquery/.venv/bin/python`, porque el sandbox solo permite escribir fuera del repositorio en `/tmp`; cada worktree crea `.vscode/diff/vulsCount.txt` con `0/0` antes de su primer commit porque el gancho `pre-commit` lo lee relativo a `pwd`. |
| 2026-11-29 | Fase 3 (aviso) | ⚪ → ⚪ | — | — | `cuerpo-sin-citas` concilió y tomó los IDs bajos: al llegar el turno hay que renumerar `RF-91`/`RF-92` → `RF-92`/`RF-93` y `AC-93`…`AC-96` → `AC-106`…`AC-109` (D-11) y conciliar sobre el PRD 2.13. |
| 2026-11-29 | Fase 3 | ⚪ → ⚪ (en espera) | — | — | Conciliación del PRD aplazada por orden del lead: `cuerpo-sin-citas` concilia primero y las dos unidades tocan los mismos archivos del PRD. Al llegar el turno: reintegrar `develop`, reajustar anclas, escribir las filas RC, subir la versión del documento, añadir la fila de historial, quitar las marcas `pendiente`, buscar textos obsoletos y correr `doc_14`, `doc_15` y la suite completa. También quedan `SMOKE` (D-06) y el cierre de `BUG-04`/`OBS-02` (`CL-07`). |
| 2026-11-29 | Lote 1 | ⚪ → 🟢 | 1873 tests, `OK (skipped=8)` en `feature/salida-compacta` tras integrar el lote | `evidence/M01.md` a `evidence/M04.md` | Lote integrado con `--no-ff` en `feature/salida-compacta` (`44568c6`); PR único abierto contra `develop` (https://github.com/dayler/mailquery/pull/25). Matriz completa verde en la corrida https://github.com/dayler/mailquery/actions/runs/46266692205 (15/15 jobs). |
| 2026-11-29 | M04 | ⚪ → 🟢 | 1873 tests, `OK (skipped=9)` (sin fallos nuevos) | `evidence/M04.md` | Gate verde; integrado en el lote 1 con `--no-ff`. |
| 2026-11-29 | M03 | ⚪ → 🟢 | 1871 tests, `OK (skipped=9)` (sin fallos nuevos) | `evidence/M03.md` | Gate verde; integrado en el lote 1 con `--no-ff`. El salto adicional es un SMOKE que depende del cliente real. |
| 2026-11-29 | M02 | ⚪ → 🟢 | 1867 tests, `OK (skipped=8)` (sin fallos nuevos) | `evidence/M02.md` | Gate verde; integrado en el lote 1 con `--no-ff`. El primer intento falló en dos SMOKE por la `~/.mailquery` real compartida con otra sesión; solos pasan. |
| 2026-11-29 | M01 | ⚪ → 🟢 | 1858 tests, `OK (skipped=8)` (base 1849, sin fallos nuevos) | `evidence/M01.md` | Gate verde; cobertura de `search.py` 94.6 %; un golden actualizado; integrado en el lote 1 con `--no-ff` (`9c0448c`). |
| 2026-11-29 | Fase 0 | 🔴 → 🟢 | 1849 tests, `OK (skipped=8)` en `develop` `c96132a` | `work/M00-evidencia.md` | `D-01` resuelto: `show-varios-uid` está `conciliado` en `develop`; IDs de grupo recolocados a `UT-FLD-10`, `OL-41`, `UT-MD-11`, `UT-MCP-16` y `DOC-22` porque `show-varios-uid` tomó `UT-FLD-09`, `OL-39`, `UT-MD-10`, `UT-MCP-15` y `DOC-21`; catálogos partidos en `groups.md`, `outlook-attachments.md` y `docs-structure.md`; rangos de línea de los briefs recolocados a `c96132a`. |
| 2026-11-28 | Validación del plan | sin validar → listo | — (solo plan) | 2 revisiones independientes (ronda 1: 3 bloqueantes y 5 no bloqueantes corregidos; ronda 2: 0 bloqueantes, 3 no bloqueantes corregidos, 1 rechazado) | Sin preguntas abiertas; fase 0 sigue 🔴 por `D-01` (`show-varios-uid`) |
| 2026-11-29 | Aprobación del plan | sin aprobar → aprobado | — (solo plan) | — | Aprobado por Ariel Salazar Hinojosa; fase 0 sigue 🔴 por `D-01` (`show-varios-uid`) |
