# Registro de ejecución — search-max-age

Se rellena al cerrar cada milestone y cada lote, y en cada relanzamiento.

**Tabla: Registro de ejecución**

| Fecha | Milestone o lote | Estado anterior → nuevo | Resultado de la suite | Evidencia | HITL / notas |
|---|---|---|---|---|---|
| 2026-12-01 | Plan creado | — → ⚪ (Fase 0 🔴) | Baseline pendiente de registro al cerrar Fase 0 | — | Plan inicial escrito sobre `c1aeb78`; `docs/changes/search-max-age.md` pendiente de commit en `develop` (D-01). |
| 2026-12-01 | Revisión 1 (`--check`) | Fase 0 🔴 → ⚪ | — | — | `docs/changes/search-max-age.md` commiteada en `1651653` (D-01 cerrada); corregidos `V-01`…`V-08` (3 bloqueantes, 5 no bloqueantes). Pendiente revalidación. |
| 2026-12-01 | Revalidación 1 (`--check`) | — | — | — | Corregidos 2 bloqueantes (`tests/test_config.py` líneas 1407/1550 en M01 y `.venv/bin/python` en `RULES.md`/briefs) y 3 no bloqueantes. |
| 2026-12-01 | Revalidación 2 (`--check`) | Fase 0 ⚪ → 🔴 | — | — | Veredicto `bloqueado`: límite de 2 revalidaciones alcanzado con 1 bloqueante abierto (`V-01`: `DOC-25.01`/`DOC-25.02` en `tests/test_integration.py`) y 3 no bloqueantes (`V-02`…`V-04`). |
| 2026-12-01 | Revisión post-HITL (`--check`) | Fase 0 🔴 → ⚪ | — | — | Aplicada decisión HITL (`V-01`: `M03` en Ola 3 ∥ `M04`, `DOC-25.01`/`DOC-25.02` en `M02`) y `V-02`…`V-04`. Revisión independiente: 0 bloqueantes, 2 no bloqueantes corregidos. Veredicto: **`listo`**. |
| 2026-12-01 | Aprobación (`--approve`) | — | — | — | Aprobado por Ariel Dayler Salazar Hinojosa el 2026-12-01. Listo para `--implement`. |
| 2026-12-01 | Fase 0 (preparación) | — → 🟢 | Baseline en `develop` (`e8734c8`): **1990 tests, OK (skipped=8), exit 0** | — | Ramas `feature/search-max-age` y `feature/search-max-age-batch-1` creadas desde `develop` (`e8734c8`); sonda de infraestructura de subagentes OK (token `MAILQUERY-PROBE-OK-2026`); definiciones `[pendiente]` añadidas en `docs/tests/` (`UT-CFG-08`, `UT-CLI-22`, `UT-SR-24`, `DOC-26`, `UT-MCP-20` y filas `AC-123…AC-128`). |
| 2026-12-01 | M01 cerrado | ⚪ → 🟢 | **1995 tests, OK (skipped=8), exit 0** (verificación del orquestador sobre `0b483b5`); cobertura `config.py` 97.5 % ≥ 85 % | `evidence/M01.md` | Telemetría OK (53 llamadas, pico 95k); gates: grupo `ut_cfg_08` verde, `git diff --check` limpio, diff en alcance; integrado `--no-ff` en `feature/search-max-age-batch-1`; `RC-12` → `implementado (configuración)` y `UT-CFG-08` sin marca `[pendiente]` en `docs/tests/`; pendiente `docs/INTERFACES.md` (tipo `SearchConfig` ampliado, fuera de alcances; anotado en `DECISIONS.md`). |
