# Bitácora de ejecución — plugins-agnosticos-y-telemetria

Se completa al cerrar cada milestone y cada lote, y en cada relanzamiento.

**Tabla: Bitácora de ejecución**

| Fecha | Milestone o lote | Estado anterior → nuevo | Resultado de suite | Evidencia | HITL / notas |
|---|---|---|---|---|---|
| 2026-12-28 | Validación del plan (`--check`) | no validado → `blocked` | Línea base `3b5b5f2`: `Ran 2333 tests, OK (skipped=9)` | 3 revisiones (1 inicial + 2 revalidaciones, límite alcanzado) | Quedan 3 bloqueantes (V-01, V-02, V-03) y 3 no bloqueantes (V-04, V-05, V-06). Ejecutar `/mplan --check` para corregirlos y revalidar. |
| 2026-12-28 | Re-validación del plan (`--check`) | `blocked` → `blocked` | Línea base `3b5b5f2`: `Ran 2333 tests, OK (skipped=9)` | 3 revisiones (1 inicial + 2 revalidaciones, límite alcanzado) | 100 % de ACs cubiertos; cero contradicciones de contrato o gates. Solo quedan 2 bloqueantes de dimensionamiento (V-01: partir M15 en oleada 10; V-02: sacar `test_cli`/`test_logging`/`test_state` de M13 a oleada 10) y 3 no bloqueantes (V-03, V-04, V-05). |
| 2026-12-28 | Validación final del plan (`--check`) | `blocked` → `ready` | Línea base `3b5b5f2`: `Ran 2333 tests, OK (skipped=9)` | 1 revisión (1 inicial + 0 revalidaciones) | Oleada 10 dividida en 7 slices paralelos (`M14a`, `M14b`, `M15a`–`M15e`) y `M13` acotado; 100 % de ACs cubiertos; 0 bloqueantes, 0 preguntas; 2 no bloqueantes (`V-01` en `M01`/`M14a`, `V-02` en `M02`) corregidos. Plan listo para `/mplan --approve`. |
| 2026-12-28 | Aprobación del plan (`--approve`) | no aprobado → aprobado | no corrida (solo aprobación) | — | Aprobado por Ariel Dayler Salazar Hinojosa mediante `/mplan --approve`; veredicto `ready` y 0 preguntas sin resolver. Sin cambios de código, ramas ni commits. |
| 2026-12-28 | Cierre del lote 1 (BATCH-1 CLOSE: M01–M04) | lote 1 abierto → lote 1 cerrado (puerta GREEN) | 6 grupos B1 de `tests.one`: `Ran 178 tests`, `OK (skipped=4)`, exit 0; cobertura combinada `TOTAL 98.0%` (ningún módulo <85%; menor `errors.py` 88.0%); `verify-milestone.py --base ea957b9`: `status: PASS`, `functional_status: PASS`, `clean: True`, 20 archivos Python, 16 commits, 35 archivos, +6263/−1468 | `evidencia/M01.md`–`evidencia/M04.md`; `work/M01-proposals.md`–`work/M04-proposals.md`; `work/M04-handoff.md` | Merges `--no-ff` limpios: M01→`167be65`, M02→`e532511`, M03→`5c3617c`, M04→`0f46df2`; punta del lote `0f46df2a55938bf8140892a3aba064861f8bd902`, base `ea957b9`. Relanzamientos: 0 en los 4. Sin suite completa (D-05; reservada a M16/M18). Desviaciones aceptadas: D-07, D-08, D-09. |

## Detalle del cierre del lote 1 (BATCH-1 CLOSE)

### Merges y puertas por milestone

**Tabla: Merges y puertas de M01–M04 en el lote 1**

| Milestone | Merge en batch-1 | Puerta de tests | Cobertura | Relanzamientos | Telemetría (llamadas / pico) |
|---|---|---|---|---|---|
| M01 | `167be65` | 53 tests OK, árbol limpio | 95.5% | 0 | 54 / 223k (ALERT por pico) |
| M02 | `e532511` | 24 tests OK (`test_plugins_v1.py`), árbol limpio | TOTAL 96.2% | 0 | 72 / 227k (ALERT por pico) |
| M03 | `5c3617c` | 43 tests OK (`test_state_v3.py`), árbol limpio | 100% | 0 | 55 / 232k (ALERT por pico) |
| M04 | `0f46df2` | 58 tests OK (skipped=4; `test_registry_dynamic.py` 50 + `test_cli_style.py` 8), árbol limpio | 100% (`registry`/`paths`/`cli_style`) | 0 | 71 / 281k (ALERT por pico) |

### Puerta de cierre del lote 1 — GREEN

- **Tests:** `tests.one` de los 6 grupos del lote 1 → exit 0, `Ran 178 tests`, `OK (skipped=4)`.
- **Cobertura combinada:** `TOTAL 98.0%`; ningún módulo por debajo de 85%; el menor es `errors.py` con 88.0%.
- **verify-milestone:** `--base ea957b9` → `status: PASS`, `functional_status: PASS`, `clean: True`; 20 archivos Python, 16 commits, 35 archivos, +6263/−1468; sin violaciones de ámbito, límites, longitud de línea ni anidamiento.
- **Sanidad de imports:** OK (14 módulos; el shim de `backends` no arrastra `config`).
- **Ámbito acumulado:** IN-SCOPE (0 rutas fuera de ámbito).
- **Skips:** los 4 omitidos son los `InitAndInstallViewTests` de `tests/test_cli_style.py`, auto-omitidos por el guard de importación (regresión de `config.py` aceptada bajo R-01/D-05; se reanudan en M09).
- **Suite completa:** no ejecutada (D-05; reservada a M16/M18).
- **Evidencia:** `evidencia/M01.md`, `evidencia/M02.md`, `evidencia/M03.md`, `evidencia/M04.md`; propuestas en `work/M01-proposals.md`–`work/M04-proposals.md`.

### Telemetría

- Límites: `calls > 100` / `peak > 150000`.
- Implementadores: M01 54 llamadas / 223k de pico; M02 72 / 227k; M03 55 / 232k; M04 71 / 281k. Todas las llamadas < 100, pero todos los picos > 150k ⇒ ALERT.
- Causa sistémica (inyección automática de `AGENTS.md` en subagentes del worktree más lecturas acumuladas de especificación y código), no trabajo descontrolado; puertas en verde y sin trabajo restante que dividir ⇒ aceptado y registrado. El pico sube de M01 a M04; el orquestador refuerza la guía de presupuesto de contexto en los briefs posteriores.
- `test-runner-b1`: 10 llamadas / 35k de pico ⇒ ok.

### Desviaciones aceptadas

- **D-07:** alias `RESERVED_DRIVER_NAMES` fuera de `__all__` en `plugins/api.py`; retirada en M09/M13/M15.
- **D-08:** `tests/test_cli_style.py` +5 líneas (121 → 126) por guard de importación y `@unittest.skipIf` de los 4 `InitAndInstallViewTests`; se reanuda en M09.
- **D-09:** `DriverMetadata.capabilities.execution` solo aparece si el plugin lo declara; el runtime aplica `worker_thread` por defecto.

### Documentos compartidos

- Catálogos y matriz sincronizados en el cierre del lote: altas de `UT-OUT-07`, `UT-ERR-05`, `UT-PL-07`, `UT-PL-08`, `UT-UID-04` y `UT-ST-09`; retiradas de `UT-ST-06` y `UT-BE-01`; ajustes de `UT-OUT-05`, `UT-PL-01/02/03`, `UT-UID-01/02`, `UT-ST-01/02/04/07` y filas de AC-01/02/05/06/179/181/182/185/186/187/188/189.
- Las notas de avance parcial de RC en `docs/changes/arquitectura-plugins-agnostica.md` no se aplicaron: la UC sigue en estado `aprobado` y `docs/changes/PROTOCOLO.md` no admite notas de progreso dentro de la unidad (el avance de RC se registra en `TRAZABILIDAD.md` y esta bitácora).
