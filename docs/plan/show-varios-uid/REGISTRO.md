# Registro de ejecución — show-varios-uid

Se completa al cerrar cada milestone y cada lote, y con cada relanzamiento.

**Tabla: Registro de ejecución**

| Fecha | Milestone o lote | Estado anterior → nuevo | Resultado de la suite | Evidencia | HITL / notas |
|---|---|---|---|---|---|
| 2026-11-29 | Fase 3 | 🟡 → 🟢 | 1843 tests, `OK (skipped=10)` | — | Matriz completa verde en el PR #23 (15 jobs) en la corrida https://github.com/dayler/mailquery/actions/runs/46254743311; worktree retirado y ramas fusionadas borradas |
| 2026-11-29 | Lote 2 | 🟡 → 🟢 | 1832 tests, `OK (skipped=10)` | `evidence/M04.md` a `evidence/M07.md` | M04 a M07 integrados con `--no-ff` en `feature/show-varios-uid-lote-2` y el lote en `feature/show-varios-uid`; PR #23 actualizado |
| 2026-11-29 | `develop` | — | 1843 tests, `OK (skipped=10)` | — | `develop` (`0c9ab0a`, con `remitente-exchange`) integrado en la rama de la unidad; un conflicto semántico en `tests/test_outlook.py` (una lectura de `message` en OL-16.10) resuelto a favor de `messages[]` |
| 2026-11-29 | Fase 3 | 🟡 | 1843 tests, `OK (skipped=10)` | — | Conciliación aplicada: 39 filas de la tabla a `conciliado`, unidad `conciliado (2026-11-29)`, checklist `cumplido`, PRD al día y próximos IDs libres a RF-91 y AC-93; D-22 no aplica porque `agrupar-por-conversacion` concilió antes. SMOKE de macOS ejecutadas con el cliente real; los de Outlook se saltan por plataforma (D-15) |
| 2026-11-29 | M07 | 🟡 → 🟢 | 1832 tests, `OK (skipped=10)` | `evidence/M07.md` | READMEs, skill, `docs/INTERFACES.md` y recetas al día; DOC-21 con 4 casos; integrado en el lote 2 con `--no-ff` |
| 2026-11-29 | M07 | 🔴 → 🟡 | no ejecutada | — | Lanzado sobre `63c5974` (tip del lote 2) |
| 2026-11-29 | M06 | 🟡 → 🟢 | 1828 tests, `OK (skipped=10)` | `evidence/M06.md` | `uid` de `show` como `array` de strings en el esquema y en el argv; 7 casos nuevos; integrado en el lote 2 con `--no-ff` |
| 2026-11-29 | M06 | 🔴 → 🟡 | no ejecutada | — | Lanzado sobre `f2ba2df` (tip del lote 2) |
| 2026-11-29 | M05 | 🟡 → 🟢 | 1821 tests, `OK (skipped=10)` | `evidence/M05.md` | OL-40 y UT-MD-10 verdes sin tocar `src/`; integrado en el lote 2 con `--no-ff` |
| 2026-11-29 | M05 | 🔴 → 🟡 | no ejecutada | — | Lanzado sobre `d220c8b` (tip del lote 2) |
| 2026-11-29 | Lote 2 | ⚪ → 🟡 | no ejecutada | — | Abierto desde el tip de `feature/show-varios-uid` para M04 a M07 |
| 2026-11-29 | M04 | 🟡 → 🟢 | 1805 tests, `OK (skipped=10)` | `evidence/M04.md` | Varios uids en `show`; 22 casos de UT-CLI-16, 8 goldens y los tests existentes a la forma nueva; integrado en `feature/show-varios-uid-lote-2` con `--no-ff` |
| 2026-11-29 | M04 | 🔴 → 🟡 | no ejecutada | — | Retomado desde `work/M04-handoff.md` sobre `df3207b`, en `/tmp/mailquery-wt/show-varios-uid-m04` |
| 2026-11-29 | Lote 1 | ⚪ → 🟢 | 1787 tests, `OK (skipped=9)` | `evidence/M01.md` a `evidence/M03.md` | M01, M02 y M03 integrados con `--no-ff` en `feature/show-varios-uid-lote-1` y el lote en `feature/show-varios-uid`; PR https://github.com/dayler/mailquery/pull/23 abierto contra `develop`, sin fusionar; matriz completa verde en la corrida https://github.com/dayler/mailquery/actions/runs/46248312348 (15 jobs: 12 de suite y 3 de instaladores) |
| 2026-11-29 | M04 a M07 | ⚪ → 🔴 | no ejecutada | `work/M04-handoff.md` | La sesión de implementación termina al cerrar el lote 1; M04 no se inicia y M05, M06 y M07 quedan bloqueados por depender de él. El PR queda abierto y verde para el relevo |
| 2026-11-29 | M03 | ⚪ → 🟡 | no ejecutada | — | Lanzado sobre `052804c` |
| 2026-11-29 | M03 | 🟡 → 🟢 | 1787 tests, `OK (skipped=9)` | `evidence/M03.md` | Fila mínima y fin de `W_BODY_TRUNCATED`; 9 casos nuevos, 22 tests y 8 goldens actualizados; integrado en el lote 1 con `--no-ff` |
| 2026-11-29 | M02 | ⚪ → 🟡 | no ejecutada | — | Lanzado sobre `2a21e4d` |
| 2026-11-29 | M02 | 🟡 → 🟢 | 1778 tests, `OK (skipped=8)` | `evidence/M02.md` | Regla del uid en los warnings en `search`, `new` y `show`; 22 casos nuevos, 9 tests y 5 goldens actualizados; integrado en el lote 1 con `--no-ff` (`80bd853`) |
| 2026-11-29 | M01 | ⚪ → 🟡 | no ejecutada | — | Lanzado sobre `88dd601`; worktree `/tmp/mailquery-wt/show-varios-uid` |
| 2026-11-29 | M01 | 🟡 → 🟢 | 1750 tests, `OK (skipped=8)` | `evidence/M01.md` | Ayudante `tests/show_helpers.py` y 204 lecturas sustituidas; integrado en `feature/show-varios-uid-lote-1` con `--no-ff` (`2a21e4d`) |
| 2026-11-29 | Entorno | — → 🟡 | no ejecutada | — | Desviación de rutas: el sandbox deniega escribir fuera del repositorio salvo `/tmp`, así que los logs van a `/tmp/mailquery-logs/show-varios-uid/M<NN>/` y los worktrees a `/tmp/mailquery-wt/show-varios-uid-m<NN>`; cada worktree crea `.vscode/diff/vulsCount.txt` con `0/0` antes de su primer commit (el hook `pre-commit` lo lee y `.vscode/` está ignorado). Otra sesión implementa `remitente-exchange` en el checkout principal, así que todo el trabajo de esta unidad vive en `/tmp/mailquery-wt/show-varios-uid` sobre `feature/show-varios-uid` |
| 2026-11-29 | Fase 0 | ⚪ → 🟢 | no ejecutada | — | Unidad `aprobado` sin cambios desde `6273c1a`; `campos-documentados` `conciliado`. IDs reasignados (D-23) y catálogos partidos (D-24). Definiciones `[pendiente]` de UT-SR-18, OL-39, OL-40, UT-MD-09, UT-MD-10, UT-SNI-02, UT-FLD-09, UT-CLI-16, UT-MCP-15 y DOC-21; filas AC-85 a AC-92 en `acceptance-matrix.md` y AC-35, AC-48, AC-68, AC-72 y AC-73 actualizadas; 18 casos existentes marcados `[por actualizar]`; documentos consumidores al día en la unidad. Línea base en `develop` `b92e4a0`: 1750 tests, `OK (skipped=8)` |
| 2026-11-28 | Plan | — → ⚪ | no ejecutada | — | Plan escrito sobre `f10218a`; sin validar ni aprobar |
| 2026-11-28 | Validación del plan | sin validar → listo | no aplica | — | 1 revisión independiente: 0 bloqueantes; 9 no bloqueantes y 4 preguntas, todas aceptadas y corregidas: SMOKE-MCP.02 en M06; lectores separados para `run_show` (D-16); uids tras el tope a `not_delivered` (D-14, UT-CLI-16.22); warnings del escaneo de `--text` (D-04, UT-SR-18.10); intercambio de IDs con `agrupar-por-conversacion` (D-22, fase 3); deuda de documentación de M07 (D-21); comandos en UT-SR-18 y OL-37; `content_notice` y lock en OL-38.01; duplicados por texto (D-13); posicional sin comillas invertidas (D-20); `cli-config.md` como documento consumidor (fase 0); epílogo a 80 columnas; `event=error` sin mensajes entregados (D-08); plan sin aprobar |
| 2026-11-28 | Aprobación del plan | sin aprobar → aprobado | no aplica | — | Aprobado por Ariel Salazar Hinojosa |
