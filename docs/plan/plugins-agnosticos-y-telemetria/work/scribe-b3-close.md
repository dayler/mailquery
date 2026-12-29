# Evidencia scribe-b3 — doc-sync del cierre del lote 3

- **Rol:** scribe serializado del orquestador (solo documentos compartidos).
- **Fecha:** 2026-12-28.
- **Workdir:** `/Users/dayler/dev/github/mailquery` (checkout principal, sin worktree).
- **Rama:** `feature/plugins-agnosticos-y-telemetria`; base de trabajo `f9a6b3a` (punta previa, con brief `scribe-b3-brief.md`); merge de batch-3 en la rama de unidad `452ea87`; base del lote `dc962dc`.
- **Alcance:** solo `docs/plan/plugins-agnosticos-y-telemetria/{MASTER-PLAN,TRAZABILIDAD,BITACORA,DECISIONES}.md`, `docs/tests/{TEST-CATALOG,packaging,plugins,cli-config,plugin-runtime,attachments-command,acceptance-matrix}.md` y este `work/scribe-b3-close.md`. Sin cambios en `src/`, `scripts/`, `tests/`, `docs/changes/`, `docs/prd/`, `retired.md`, briefs ni evidencias M0X.
- **Suites:** no ejecutadas (not run; scribe no corre suites).
- **Cobertura:** no ejecutada (not run).

## Archivos modificados

**Tabla: Documentos compartidos sincronizados**

| Archivo | Cambio |
|---|---|
| `docs/plan/plugins-agnosticos-y-telemetria/MASTER-PLAN.md` | M09, M10, M11 y M12: `⚪` → `✅` (filas L37–40); sin otros cambios. |
| `docs/plan/plugins-agnosticos-y-telemetria/TRAZABILIDAD.md` | Solo columna Estado y pie: AC-180 `+= M09`; AC-181 `+= M11, M12`; AC-182 `+= M11`; AC-183 `⚪` → `🟡 parcial (M11, M12)`; AC-185 `+= M09, M10, M11`; AC-187 `+= M11`; AC-188 `+= M10, M11, M12`. AC-179/184/186/189/190 sin cambio. Pie con el cierre del lote 3 (M09–M12 integrados con merge `452ea87`; ningún AC se cierra). |
| `docs/plan/plugins-agnosticos-y-telemetria/DECISIONES.md` | Nueva sección `## Desviaciones aceptadas en el lote 3` con D-11 literal tras D-10 y antes de `## Riesgos`; D-01…D-10 intactas. |
| `docs/plan/plugins-agnosticos-y-telemetria/BITACORA.md` | Sección final `## Detalle del cierre del lote 3 (BATCH-3 CLOSE)` con Merges y puertas (tabla M09–M12), Puerta de cierre GREEN, Telemetría, Desviaciones aceptadas (D-11), Documentos compartidos (Aplicado ahora / Diferido) e Integración del lote 3; no se duplicaron las entradas por-milestone L105–156. |
| `docs/tests/TEST-CATALOG.md` | UT-CFG `+= tests/test_config_cli_unit.py, tests/test_config_writer.py`; UT-PL `+= tests/test_config_reorg.py`; UT-MD `+= tests/test_multidriver_degradation.py`; UT-RMT `+= tests/test_attachment_plugins.py`. PKG y UT-DRV sin cambio. |
| `docs/tests/packaging.md` | PKG-01.02 reescrita (entry points de `pyproject.toml`, `BackendRegistry(entry_points=…)` inyectado, comparación con `importlib.metadata.entry_points(group=…)` omitida con `skipTest`, sin fallback estático); PKG-03.03 añade `[tool.coverage.run].source == ["src/mailquery", "src/mailquery_plugins"]`. Sin PKG-01.03 ni PKG-03.04. |
| `docs/tests/plugins.md` | Alta `UT-PL-11` (.01–.04) al final: prefijo obligatorio y `AccountRow.excluded_reason`; `Requisitos: RF-115, RF-118, AC-185, AC-187 · Archivo: tests/test_config_reorg.py`; cubierto, sin `[pendiente]`. UT-DRV sin tocar. |
| `docs/tests/cli-config.md` | Fila `UT-CFG-09.15` insertada en UT-CFG-09; alta `UT-CFG-12` (.01–.15) tras UT-CFG-11 y antes de `UT-CLI-24`, con `Requisitos: RF-105, RF-106, RF-112, RF-115, RF-117; AC-185, AC-187, AC-188 · Archivo: tests/test_config_cli_unit.py`; cubierto. Sin `UT-CLI-28`. |
| `docs/tests/plugin-runtime.md` | Altas `UT-MD-14` (.01–.06) y `UT-MD-15` (.01–.04) al final, con `Requisitos`/Archivo `tests/test_multidriver_degradation.py`; cubiertas. |
| `docs/tests/attachments-command.md` | Alta `UT-RMT-06` (.01–.06) al final, `Requisitos: AC-181, AC-183, AC-185 (parcial) · Archivo: tests/test_attachment_plugins.py`; cubierto. |
| `docs/tests/acceptance-matrix.md` | Altas AC-180 (tras AC-179) y AC-183 (tras AC-182); avances en AC-181, AC-182, AC-185, AC-187 y AC-188; AC-179/186/189 sin cambio; no se añaden AC-184/190; sin milestones. |
| `docs/plan/plugins-agnosticos-y-telemetria/work/scribe-b3-close.md` | Esta evidencia. |

## Altas, actualizaciones y retiradas

**Tabla: IDs y filas dados de alta o actualizados**

| ID o fila | Casos / cambio | Archivo | Requisitos | Estado |
|---|---|---|---|---|
| UT-PL-11 | .01–.04 | `tests/test_config_reorg.py` | RF-115, RF-118, AC-185, AC-187 | Alta cubierta (sin `[pendiente]`) |
| UT-CFG-09.15 | Fila nueva en UT-CFG-09 | `tests/test_config_writer.py` | AC-185 (línea Requisitos de UT-CFG-09 sin cambio) | Alta cubierta |
| UT-CFG-12 | .01–.15 | `tests/test_config_cli_unit.py` | RF-105, RF-106, RF-112, RF-115, RF-117; AC-185, AC-187, AC-188 | Alta cubierta (sin `[pendiente]`) |
| UT-MD-14 | .01–.06 | `tests/test_multidriver_degradation.py` | RF-118, AC-181, AC-187, AC-188 | Alta cubierta |
| UT-MD-15 | .01–.04 | `tests/test_multidriver_degradation.py` | RF-114, RF-115, RF-116, AC-182, AC-183, AC-185, AC-187, AC-188 | Alta cubierta |
| UT-RMT-06 | .01–.06 | `tests/test_attachment_plugins.py` | AC-181, AC-183, AC-185 (parcial) | Alta cubierta |
| PKG-01.02 | Reescrita | `tests/test_packaging.py` | AC-01 | Actualizada |
| PKG-03.03 | Añade `coverage.source` | `tests/test_packaging.py` | AC-36 | Actualizada |
| AC-180 / AC-183 | Filas nuevas en la matriz | — | — | Parciales: `completa con UT-BE-06` / `completa con UT-CLI-28` |
| AC-181, AC-182, AC-185, AC-187, AC-188 | Covered ampliado | — | — | Parciales |

- **Verificación sin suites:** los métodos existen en los archivos citados (`tests/test_config_reorg.py`, `tests/test_config_cli_unit.py`, `tests/test_multidriver_degradation.py`, `tests/test_attachment_plugins.py`) y las gate/evidencias M09–M12 y el cierre runner-b3 los registran en verde. No se re-ejecutó nada.
- **Notas de redacción:** se escaparon los `|` internos de celdas (`\|`) en `plugin-runtime.md` y `attachments-command.md`; todos los parciales de la matriz se anotan con IDs de test, sin milestones. En AC-187 se sustituyó «completa con UT-MD-15» (ya cubierto por `UT-MD-15.01–.03`) por «completa con UT-CLI-28 y los tests legados de warnings». Los títulos de grupo nuevos son `UT-PL-11 — Prefijo obligatorio y AccountRow.excluded_reason`, `UT-CFG-12 — Superficies unitarias de config, init y mailboxes`, `UT-MD-14 — Paridad de un plugin externo`, `UT-MD-15 — Degradación parcial, fallo total y cursors por driver` y `UT-RMT-06 — Recuperación de adjuntos desde un plugin externo`.
- **No retirado:** ningún ID; `retired.md` sin cambio.

## Diferidos

- `UT-DRV-01.02`/`.03` y `UT-DRV-02.04` (conducta legada `declared_drivers(config, native=…)`): reescritura en M15a/M15b; el lote 3 no tocó `tests/test_config.py` y `docs/tests/plugins.md`/`retired.md`/`TEST-CATALOG` (fila UT-DRV) quedan como estaban. La propuesta M09 L25/L26 describe el estado final tras M15a/b.
- `docs/changes/` y `docs/prd/`: RC-04/06/07/14/15/16/17/19/22/26/29/32 → reconciliación del lote 5 (no tocados).
- `docs/config.example.toml` y ejemplos del PRD → M16.
- Cobertura global y suite completa → M16/M18.
- Retiro del guard D-11 y de los shims D-06 → M13.
- Detalle en `work/M09-proposals.md`–`work/M12-proposals.md`.

## Observaciones para el orquestador (sin escritura fuera de scope)

- **Posible colisión de ID `UT-CFG-12` con M17:** `docs/plan/plugins-agnosticos-y-telemetria/TRAZABILIDAD.md` (AC-192, columna Tests) y `docs/plan/plugins-agnosticos-y-telemetria/M17-telemetry-config-core.md` (L75, L79 y L89) pre-registran `UT-CFG-12` para `tests/test_telemetry.py`; tras este cierre `UT-CFG-12` queda activo en `tests/test_config_cli_unit.py`. Al lanzar M17 habrá que asignar el siguiente ID libre (`UT-CFG-13`, a confirmar con `docs/tests/retired.md`) y actualizar esas líneas; no se tocaron por estar fuera del brief/alcance.
- **Tope de líneas de `docs/tests/cli-config.md`:** pasa de 464 a 489 líneas; ya superaba el tope de 300 líneas del formato de área antes de este cierre. El brief ordenó insertar `UT-CFG-12` antes de `UT-CLI-24`; el orquestador decide si parte el área en un cierre posterior.

## Puerta y verificación

- **Comprobaciones:** `git diff --check` exit 0; `git status --short` limpio tras los commits; 12 archivos tocados (11 documentos compartidos + esta evidencia). Sin `run-test.py`, sin suite, sin cobertura, sin merge, sin push.
- **Commits:** 2 commits docs-only en `feature/plugins-agnosticos-y-telemetria`, rango `f9a6b3a..HEAD`: `447dece docs(plan): sync shared documents for batch-3 close` y el commit de esta evidencia `docs(tests): register multidriver, config and attachment plugin test groups`.
- **Telemetría:** `session-telemetry.py --harness auto --recent 10 --call-limit 100 --context-limit 150000` al cierre de la edición (sesión `c4870609-943`, «Scribe doc-sync cierre lo…»): 31 llamadas / 178k de pico ⇒ ALERT solo por pico; llamadas < 100, puerta de documentos en verde. El orquestador reverifica la cifra final con el mismo script.
