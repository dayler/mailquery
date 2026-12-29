# Cierre scribe-b5 — sync de documentos compartidos del lote 5

- **Rol:** scribe-b5 (solo documentos compartidos; sin `src/`, `tests/`, `scripts/`, `docs/changes/*`).
- **Worktree / rama:** `/Users/dayler/dev/github/mailquery/.worktrees/batch-5` · `feature/plugins-agnosticos-y-telemetria-batch-5`.
- **Base:** `aedfe62` (brief + addendum); delta: gate runner-b5 PASS (suite 2613 con solo los 2 known-failures preexistentes `test_doc_15_08`/`test_doc_15_10` → reconcile-uc1, 11 host skips, cov 93.1 %, packaging 38/38 sin skip) y M17/M18 mergeados (done=23/23).

## Aplicado

- **Catálogos `docs/tests/`:**
  - Alta `UT-CFG-13` (`cli-config.md`, 6 casos .01–.06).
  - Alta `UT-LOG-07` (`log-output.md`, unitarios .01–.44 y e2e .50–.54).
  - Extensión `UT-BE-06.05/.06` (`state-backends.md`, frontera perezosa de telemetría y versión/límites).
  - `acceptance-matrix.md`: filas AC-191…AC-196.
  - `TEST-CATALOG.md`: `tests/test_telemetry.py` añadido a las filas `UT-CFG` y `UT-LOG`.
- **`TRAZABILIDAD.md`:** AC-191…AC-196 en ✅ (M17, M18) con tests reales (`UT-CFG-13.01–.06`, `UT-LOG-07.*`, `UT-BE-06.05–.06`) y pie con cierre del lote 5.
- **Luces de fases ✅:** `M17-telemetry-config-core.md` (fases 1–3 y fila de progreso), `MASTER-PLAN.md` (fase 1 Implementación). M18 ya estaba ✅; las luces de milestones no se tocan (orquestador).
- **`BITACORA.md`:** regenerada solo tabla con `plan-log.py render` (64 filas, sin narrativa).
- **Documentos consumidores:** `docs/INTERFACES.md` y `docs/security/threat-model.md` ya actualizados por M18; no faltaba nada. `SKILL.md`, `config.example.toml` y READMEs sin tocar (AC-192).

## Tarea extendida — transiciones `implementado` (autorizada por el orquestador, 2026-12-29)

- **Alcance:** solo `docs/changes/*` y esta nota; sin `docs/prd/*`, sin `src/`, `tests/` ni `scripts/`. No es conciliación PRD.
- **UC 1 `arquitectura-plugins-agnostica.md`** (estado ya `implementado`): RC-01…RC-38 `pendiente`→`implementado` (38 filas, verificadas contra M16-2/evidencia, catálogos y sync scribe-b4); 12 documentos consumidores `pendiente`→`actualizado`; `Capabilities.accepts_uuid_prefix` añadido a "Qué cambia" de RC-06 y anotado en "Desviaciones aprobadas" (aprobado por el dueño 2026-12-29).
- **UC 2 `telemetria-desarrollo.md`** (de `aprobado` a `implementado`): RC-01…RC-11 `pendiente`→`implementado` (11 filas, cotejadas con proposals M17/M18; no faltaba ninguna fila ni había contradicción); `docs/INTERFACES.md`, `docs/security/threat-model.md` y `docs/tests/` `pendiente`→`actualizado`; `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `docs/config.example.toml` se mantienen `sin cambio` (AC-192). Checklist sin tocar (sigue pendiente para la conciliación PRD).
- **Verificación:** `PYTHONPATH=src python3 -B -m unittest discover -s tests -t . -k doc_15` → `Ran 13 tests`, `OK` (exit 0); log `/tmp/mplan-plugins-agnosticos-y-telemetria/scribe-uc-doc15.log`. Los 2 known-failures (`test_doc_15_08`/`test_doc_15_10`) quedan resueltos.
- **Observaciones residuales (no bloquean doc_15; deuda documental previa detectada al verificar consumidores):** README.md/README.es.md, `docs/recipes/01-new-mail-digest.md` y `docs/INTERFACES.md` aún muestran un ejemplo de `new` con `"cursor"` singular; `docs/INTERFACES.md` muestra `source.emlx_path` y `docs/tests/content-wiring.md` (UT-CW-01.04) cita `source.emlx_path`; `docs/tests/outlook-runtime.md` (OL-02.05) y `docs/tests/smoke.md` (SMOKE-MCP.05) citan `E_OUTLOOK_NOT_RUNNING`. El código y los tests usan `cursors` por driver, `source.location` y `E_CLIENT_NOT_RUNNING`.

## Pendiente / notas

- Las transiciones `implementado` de ambas UCs quedan registradas; la conciliación PRD (`conciliado`) y los checks manuales los ejecuta el orquestador (no se tocó `docs/prd/*`).
- Suites/cobertura: no ejecutadas por el scribe (no es su rol).
