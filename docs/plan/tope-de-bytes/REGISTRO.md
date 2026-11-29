# Registro de ejecución — tope-de-bytes

Solo lo escribe el orquestador. Se actualiza al cerrar cada milestone y cada lote, y en cada relanzamiento.

**Tabla: Registro de ejecución**

| Fecha | Milestone o lote | Estado anterior → nuevo | Resultado de la suite | Evidencia | HITL / notas |
|---|---|---|---|---|---|
| 2026-11-28 | Validación del plan (`--check`) | sin validar → bloqueado | — | — | Revisión 1/3: V-02..V-05 corregidos; V-01 (bloqueante) abierto por dependencias `show-varios-uid` y `salida-compacta` sin conciliar en `develop` (D-01). |
| 2026-11-29 | Validación del plan (resolución HITL de V-01) | bloqueado → listo | — | — | Dueño rechaza V-01 como bloqueante del plan (criterio de `salida-compacta`); fase 0 permanece 🔴 hasta conciliar `show-varios-uid` y `salida-compacta` en `develop` (D-01). |
| 2026-11-29 | Aprobación del plan (`--approve`) | sin aprobar → aprobado | — | — | Aprobado por Ariel Salazar Hinojosa. Fase 0 permanece 🔴 por D-01 (`show-varios-uid` y `salida-compacta` sin conciliar en `develop`). |
| 2026-11-29 | Cambio pedido por el dueño (D-02) | aprobado → aprobado | — | — | Añadida como última tarea de fase 3 subir `__version__` en `src/mailquery/__init__.py` a `3.0.0a5` (regla de pre-release de `PROTOCOLO.md`). |
| 2026-11-29 | Fase 0 (preparación) | 🔴 → 🟢 | 1922 tests, `OK (skipped=8)`, 181,8 s (log `/tmp/mailquery-logs/tope-de-bytes/fase0/suite-baseline.log`) | — | D-01 resuelta: `show-varios-uid` y `salida-compacta` `conciliado` en `develop` `e2b87e5`. R-02 materializado: IDs de grupo reasignados (D-11) en briefs, `TRAZABILIDAD.md` y `docs/tests/`. Definiciones `[pendiente]` escritas y `UT-GRP-05.04` marcado `[por actualizar]` (D-12). Rangos de línea de los briefs recolocados sobre `e2b87e5`. Ramas `feature/tope-de-bytes` y `feature/tope-de-bytes-lote-1` creadas. |
| 2026-11-29 | M01 (implementación y cierre) | 🟡 → 🟢 | 1943 tests, `OK (skipped=8)`, sin fallos nuevos (línea base 1922 / `skipped=8`) | `evidence/M01.md` | Cerrado en el gate sobre la rama del lote; integrado con `--no-ff` (`52d06e4`). Sin relanzamientos. Deuda aceptada: avance parcial del cursor de `new` en primera corrida y corte de `--group-by` sin ahorro de lecturas. |
| 2026-11-29 | M02 (relanzamiento 1) | 🟡 → 🟡 | — | `work/M02-evidencia.md` | El corte de `show` vive en `cli.py::_show_call`, no en `run_show`; alcance ampliado a `src/mailquery/cli.py` (D-13) y brief revisado. Implementación en curso. |
| 2026-11-29 | M02 (cierre tras relanzamiento 1) | 🟡 → 🟢 | 1949 tests, `OK (skipped=8)`, sin fallos nuevos | `evidence/M02.md` | Integrado con `--no-ff` (`873e39c`). 1 relanzamiento: el corte vivía en `cli.py::_show_call` (D-13). Corregido `_SHOW_VALUE_OPTIONS`. |
| 2026-11-29 | M03 (implementación y cierre) | 🟡 → 🟢 | 1948 tests, `OK (skipped=8)`, sin fallos nuevos | `evidence/M03.md` | Integrado con `--no-ff` (`508f621`). Sin relanzamientos; `mcp_server.py` no necesitó cambios. Un intento de suite tuvo 2 fallos SMOKE por concurrencia con las suites de M02/M04; repetido en solitario y en la suite completa, `OK`. |
| 2026-11-29 | M04 (implementación y cierre) | 🟡 → 🟢 | 1946 tests, `OK (skipped=8)`, sin fallos nuevos | `evidence/M04.md` | Integrado con `--no-ff` (`ddcfab3`). Sin relanzamientos. |
