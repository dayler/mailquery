# Evidencia scribe-b2 — doc-sync del cierre del lote 2

- **Rol:** scribe serializado del orquestador (solo documentos compartidos).
- **Fecha:** 2026-12-28.
- **Worktree:** `/Users/dayler/dev/github/mailquery/.worktrees/batch-2`.
- **Rama:** `feature/plugins-agnosticos-y-telemetria-batch-2`; base del lote `b3f9ee9`; punta previa `0b20431`.
- **Alcance:** solo `docs/plan/plugins-agnosticos-y-telemetria/{MASTER-PLAN,TRAZABILIDAD,BITACORA,DECISIONES}.md`, `docs/tests/{TEST-CATALOG,state-backends,plugins,acceptance-matrix}.md` y este `work/scribe-b2-close.md`. Sin cambios en `src/`, `scripts/`, `tests/`, `docs/changes/`, `docs/prd/`, briefs ni evidencias M0X.
- **Suites:** no ejecutadas (scribe no corre suites).
- **Cobertura:** no ejecutada.

## Archivos modificados

**Tabla: Documentos compartidos sincronizados**

| Archivo | Cambio |
|---|---|
| `docs/plan/plugins-agnosticos-y-telemetria/MASTER-PLAN.md` | M05, M06, M07 y M08: `⚪` → `✅`. |
| `docs/plan/plugins-agnosticos-y-telemetria/TRAZABILIDAD.md` | AC-180: `⚪` → `🟡 parcial (M05, M06, M07, M08)`, tests `UT-STO-02`, `UT-EML-01`, `UT-ACC-01`, `UT-PL-09` y `UT-PL-10` añadidos, conservados `UT-BE-06`, `PKG-01` y `UT-PL-08`, y nota de entry points en M09 y cierre en M15a/M16. AC-186: parcial (M01, M02, M05, M06, M08), milestones M05/M06/M08 y tests `UT-STO-02.03–.04` y `UT-STO-02.08`. AC-187: parcial (M01, M02, M05, M06, M07, M08); nombres bare `test_apple_mail_plugin`/`test_outlook_plugin` sustituidos por `UT-PL-09`/`UT-PL-10`, más `UT-EML-01`/`UT-ACC-01`. Nota de pie con el cierre del lote 2. AC-179 y AC-181 sin cambios (M05–M08 no aportan tests nuevos de esos AC). |
| `docs/plan/plugins-agnosticos-y-telemetria/DECISIONES.md` | Nueva sección `## Desviaciones aceptadas en el lote 2` con D-10 literal tras D-09 y antes de `## Riesgos`; D-01…D-09 intactas. |
| `docs/plan/plugins-agnosticos-y-telemetria/BITACORA.md` | Fila de cierre del lote 2 tras la fila del lote 1 y sección `## Detalle del cierre del lote 2 (BATCH-2 CLOSE)` con Merges y puertas, Puerta de cierre GREEN, Telemetría, Desviaciones aceptadas y Documentos compartidos. |
| `docs/tests/TEST-CATALOG.md` | `[pendiente]` retirado de la fila `UT-PL`; descripción de `UT-STO` ajustada; nuevas familias `UT-EML` (`tests/test_emlx.py`) y `UT-ACC` (`tests/test_accounts.py`). |
| `docs/tests/state-backends.md` | Altas `UT-STO-02` (.01–.08), `UT-EML-01` (.01–.14) y `UT-ACC-01` (.01–.02), cubiertos y sin `[pendiente]`, con RF/AC y sin milestones; tablas con `**Tabla: …**`. |
| `docs/tests/plugins.md` | `[pendiente]` retirado de `UT-PL-09` (.01–.05) y `UT-PL-10` (.01–.07); `UT-PL-11` sigue siendo el siguiente ID libre. |
| `docs/tests/acceptance-matrix.md` | AC-186: parcial con `UT-STO-02.03–.04`, `UT-STO-02.08` y nota `completa con UT-CLI-28 y test_mcp_server`. AC-187: parcial con `UT-EML-01`, `UT-ACC-01`, `UT-PL-09`, `UT-PL-10`; nota `completa con UT-MD-15`; sin milestones. AC-180 no tiene fila en la matriz y no se creó. |
| `docs/plan/plugins-agnosticos-y-telemetria/work/scribe-b2-close.md` | Esta evidencia. |

## Altas, desmarques y retiradas

**Tabla: IDs de prueba dados de alta**

| ID | Casos | Archivo | Requisitos | Estado |
|---|---|---|---|---|
| UT-STO-02 | .01–.08 | `tests/test_store.py` | RF-113, RNF-23, AC-180, AC-186 | Cubierto (test existe y pasa; sin `[pendiente]`) |
| UT-EML-01 | .01–.14 | `tests/test_emlx.py` | RF-113, RF-118, RNF-23, AC-180, AC-187 | Cubierto (sin `[pendiente]`) |
| UT-ACC-01 | .01–.02 | `tests/test_accounts.py` | RF-113, RF-116, AC-180, AC-187 | Cubierto (sin `[pendiente]`) |

- **`[pendiente]` retirados:** `UT-PL-09.01–.05` y `UT-PL-10.01–.07` en `docs/tests/plugins.md`; marca de la fila `UT-PL` en `docs/tests/TEST-CATALOG.md`.
- **Verificación sin suites:** `tests/test_apple_mail_plugin.py` tiene 27 métodos (incluidos los `test_ut_pl_09_*` de .01–.05 y tests adicionales de frontera/backend); `tests/test_outlook_plugin.py` tiene 7 métodos (`test_ut_pl_10_01_*`…`test_ut_pl_10_07_*`). En `tests/test_store.py`, `tests/test_emlx.py` y `tests/test_accounts.py` los tests existen (clases `PluginImportBoundaryTests`, `StoreQueryTests`, `ParseEmlxTests`, `AttachmentParsingTests`, `UnavailableLabelsTests`, etc.); M06 registró 148/148 OK y el cierre 155/155 OK.
- **IDs libres:** `UT-PL-11` sigue siendo el siguiente libre de `UT-PL`; `UT-STO-02`, `UT-EML-01` y `UT-ACC-01` no aparecen en `docs/tests/retired.md` ni estaban activos antes. No se retiró ningún ID.
- **Nota sobre tipos en el catálogo:** `work/M05-proposals.md` §1 no traía columna Tipo; se asignó P/N según la convención del catálogo (P para verificaciones positivas, N para errores, ausencias o rechazos; no se usó B).

## Diferidos y fuera de alcance

- No se tocan `docs/changes/` ni `docs/prd/`: RC-11, RC-12, RC-25 y RC-30 quedan para la reconciliación del lote 5.
- Diferidos registrados para hitos consumidores: M09 (`coverage.source` += `src/mailquery_plugins`, sumidero `emit_warning`, doble `W_STORE_EXCLUDED`, `E_ACCOUNT_LABELS_UNAVAILABLE`, reanudar D-08), M10 (`config_cli`/`init_wizard`), M11 (cursores, `W_PLUGIN_UNAVAILABLE`, HTML→texto, corte de citas), M13/M15 (migraciones CLI y `test_outlook.py`), M16 (AST definitivo `UT-BE-06`, docs y cierre de ACs).
- No se modifican briefs ni evidencias M0X.
- **Archivo no trackeado ajeno:** `docs/plan/plugins-agnosticos-y-telemetria/work/scribe-b2-brief.md` estaba sin trackear al inicio y se dejó intacto (fuera de mi write scope); no se incluyó en los commits.

## Puerta y verificación

- **Suites:** no ejecutadas (no aplica a scribe; sin `run-test.py`, sin suite completa).
- **Cobertura:** no ejecutada.
- **Comprobaciones efectuadas:** `git diff --check` exit 0; `git diff --stat` de los 8 documentos compartidos antes de esta evidencia: 8 files changed, 122 insertions(+), 24 deletions(-).
- **Git:** se compromete en 2 commits docs-only en la rama `feature/plugins-agnosticos-y-telemetria-batch-2` sobre `0b20431` (sin merge ni push). El commit no incluye `work/scribe-b2-brief.md`.

## Telemetría

- `python3 .agents/skills/mplan/scripts/session-telemetry.py --harness auto --recent 10 --call-limit 100 --context-limit 150000` al cierre de la edición: 16 llamadas / 134k de pico ⇒ ok (límites: calls ≤ 100, peak ≤ 150000). El orquestador reverifica la cifra final con el mismo script.
