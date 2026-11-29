# Registro de ejecución — filtros-de-exclusion

Solo lo escribe el orquestador. Se actualiza al cerrar cada milestone y lote, y en cada relanzamiento.

**Tabla: Registro de ejecución**

| Fecha | Milestone o lote | Estado anterior → nuevo | Resultado de la suite | Evidencia | HITL / notas |
|---|---|---|---|---|---|
| 2026-11-28 | Validación del plan | sin validar → listo | no aplica | revisión independiente (1 ronda, límite 2) | 0 bloqueantes, 3 no bloqueantes corregidos (V-01, V-02, V-03), 0 preguntas; fase 0 sigue 🔴 por D-01 |
| 2026-11-29 | Aprobación del plan | sin aprobar → aprobado | no aplica | — | Aprobado por Ariel Salazar Hinojosa; fase 0 sigue 🔴 por D-01 |
| 2026-11-29 | Fase 0 (preparación) | 🔴 → 🟢 | 1960 tests, `OK (skipped=8)`, 0 fallos en `develop` (`2c68a4c`) | `work/` no aplica; D-12 | D-01 resuelta (5 dependencias `conciliado`); seis IDs de grupo reasignados (D-10); `[pendiente]` y matriz de AC-117…AC-122 escritos; `UT-ATC-09.04` marcado; `UT-MD-13` recolocado a `plugin-runtime.md` (D-11); ramas de unidad y lote creadas |
| 2026-11-29 | M01 (motor y CLI) | 🟡 → 🟢 | 1976 tests, `OK (skipped=8)`, 0 fallos | `evidence/M01.md` | Integrado en el lote 1 con `--no-ff` (`e5e4962`); +16 tests; `UT-SR-23` sobre el doble de plugin (D-13, D-14); sin relanzamientos |
| 2026-11-29 | M03 (MCP) | 🟡 → 🟢 | 1979 tests, `OK (skipped=8)`, 0 fallos | `evidence/M03.md` | Integrado en el lote 1 con `--no-ff` (`c65ff20`); +3 tests; `src/mailquery/mcp_server.py` sin cambios (el generador ya cumplía AC-122); orden del argv del parser (D-15); sin relanzamientos |
| 2026-11-29 | M02 (Outlook y plugins) | 🟡 → 🟢 | 1981 tests, `OK (skipped=8)`, 0 fallos | `evidence/M02.md` | Integrado en el lote 1 con `--no-ff`; +5 tests; `src/` sin cambios; `OL-44.03` fija que `--to` no abre excluidos (D-06); sin relanzamientos |
| 2026-11-29 | M04 (documentación) | 🟡 → 🟢 | 1979 tests, `OK (skipped=8)`, 0 fallos | `evidence/M04.md` | Integrado en el lote 1 con `--no-ff`; +3 tests; dos corridas previas con 2 fallos de `test_smoke` por concurrencia de suites sobre `~/.mailquery` (deuda de entorno, no de M04); sin relanzamientos |
| 2026-11-29 | Lote 1 y PR | 🟡 → 🟢 | 1987 tests, `OK (skipped=8)`, 0 fallos | `evidence/M01.md`–`M04.md` | Lote integrado en la unidad con `--no-ff` (`53d3f1b`); PR [#27](https://github.com/dayler/mailquery/pull/27) abierto contra `develop` con `--merge off`; CI run 1 [46300513711](https://github.com/dayler/mailquery/actions/runs/46300513711) con 15 jobs verdes |
| 2026-11-29 | Autoevaluación del orquestador (no independiente) | — | 1988 tests, `OK (skipped=8)`, 0 fallos | `evidence/M01.md`–`M04.md` | 0 bloqueantes y 9 no bloqueantes: I-01 conciliación (fase 3), I-02 vehículo de `UT-SR-23` (DV-01 + `UT-SR-23.15` sobre el fixture nativo), I-03 `INTERFACES`, I-04 trazabilidad de AC-118, I-05 registro y estadísticas, I-06 docstring, I-07 limpieza, I-08 e I-09 tests que no discriminaban. M01 reabierto y cerrado sin relanzamiento |
| 2026-11-29 | Revisión independiente del lead | — | 1988 tests, `OK (skipped=8)`, 0 fallos en local | — | 0 bloqueantes, 3 no bloqueantes y 1 decisión (H-01 ADR-53 en la unidad, H-02 requisitos del catálogo, H-03 rótulo de la autoevaluación y `UT-SR-23.15`, H-04 `OBS-05`); corregidos en la rama; el veredicto de implementación queda para el lead |
| 2026-11-29 | Conciliación de la unidad | implementado → conciliado | 1988 tests, `OK (skipped=8)`, 0 fallos; `-k doc_14` y `-k doc_15` verdes | `docs/prd/` (2.16) | RC-01…RC-13 conciliadas; CL-01…CL-09 cumplidos; DV-01 y DV-02 aprobadas por el lead; PRD 2.16 y próximos IDs RF-96 / ADR-54 / AC-123 |
| 2026-11-29 | CI final del PR | — | 1988 tests, `OK (skipped=8)`, 0 fallos en local | — | CI run 2 [46302510139](https://github.com/dayler/mailquery/actions/runs/46302510139) con 15 jobs verdes sobre `8111d63`; revisión del lead pendiente (`--merge off`) |
