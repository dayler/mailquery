# Cierre scribe-b4 — sync de documentos compartidos del lote 4

- **Rol:** scribe-b4 (solo documentos compartidos; sin `src/`, `tests/`, `scripts/`, `docs/changes/*`).
- **Worktree / rama:** `/Users/dayler/dev/github/mailquery/.worktrees/batch-4` · `feature/plugins-agnosticos-y-telemetria-batch-4`.
- **Base:** `2c4bb6d` (brief + addendum); delta: gate runner-b4 PASS (2569 OK, 11 host skips + 3 condicionales de packaging, cov 92.9 %) y M16 mergeado (`919ec70`).

## Aplicado

- **Catálogos `docs/tests/`:**
  - Altas: `UT-ERR-06` (`plugin-runtime.md`), `UT-PL-12` (`plugins.md`), `UT-UID-05` (`state-backends.md`), `UT-BE-06` (`state-backends.md`).
  - Retiros a `retired.md`: `UT-PL-08.17` (shim `mailquery.backends`, 2 subcasos + doble obsoleto) y `UT-DRV-05.01/.03/.04/.06/.07/.08`.
  - Reconciliaciones: `plugin-runtime.md` (UT-ERR-01.03, UT-ERR-05.05/.06, UT-MD-01.02, UT-MD-03.01/.02, UT-MD-04.01–.04, UT-MD-05.02, UT-MD-06.01/.03); `plugins.md` (UT-DRV-01.02, UT-DRV-02.01/.04, UT-DRV-05.02); `state-backends.md` (UT-UID-02.05); `outlook-runtime.md` (OL-03.04, OL-04.03/.04, OL-29.01/.04, OL-31.05, OL-32.01–.06, OL-35.04/.11/.13, OL-36.02, OL-40.05); `outlook-data.md` (OL-23.01); `outlook-attachments.md` (UT-OL-ATT-03.03); `doctor.md` (UT-DR-10.01/.02); `output-shape.md` (UT-FLD-01.02, UT-MBX-01.01, UT-MBX-04.06, UT-MBX-06.02/.04/.05); `cli-config.md` (UT-CLI-09.01, UT-CLI-10.01–.05, UT-CLI-11.02, UT-CLI-12.01/.02, UT-CLI-16.02/.05/.08/.10/.16–.18, UT-INS-01.02); `log-output.md` (UT-LOG-03.02, UT-OUT-06.02/.05); `attachments-command.md` (UT-ATC-02.08); `search.md` (UT-SR-06.01/.02, UT-SR-07.06/.08, UT-SR-08.01, UT-SR-13.02/.03, UT-SR-20.02); `packaging.md` (PKG-02.02); `docs-packaging.md` (DOC-17.02, DOC-32.06); `end-to-end.md` (TC-09.03/.04).
  - `acceptance-matrix.md`: AC-179…AC-190 cerrados con `UT-BE-06`, `UT-PL-12`, `UT-ERR-06`, `UT-UID-05`, y alta de la fila AC-190.
- **`docs/INTERFACES.md`:** barrido de prosa legacy indicada por M16-2/review (paquete `backends` sin `__init__`/`get_backend`/`backend_class`, secciones de plugins `apple_mail`/`outlook`, sin `native_driver`/`platform_native_driver`, `versions()` sin `platform=None`, sin fallback estático, `ExcludedStoreError` retirado) y tabla de `Capabilities` con `accepts_uuid_prefix`.
- **`DECISIONES.md`:** D-15 formal con las cuatro decisiones de contrato (D-A F-04, D-B F-10, D-C F-07, D-D F-06) y cierre de known-failures D-12/D-13; D-12/D-13/D-14/D-16 no duplicadas.
- **`TRAZABILIDAD.md`:** AC-179…AC-190 en ✅ (lote 4), tests nuevos, pie con cierre de lote 4.
- **Luces de fases ✅:** `M15a` (2–3), `M15c` (1–3), `M15d` (1–3), `M16` (1–4) con una fila de progreso; `M14b`/`M15b`/`M15e` ya estaban ✅. `MASTER-PLAN.md` sin cambio: su tabla de fases sigue en 🟡/⚪ (M17–M18 y cierre pendientes) y las luces de milestones no se tocan.
- **`BITACORA.md`:** regenerada solo tabla con `plan-log.py render` (54 filas, sin narrativa).

## Pendiente / notas

- `UT-PL-13` (D-16) no se da de alta en el catálogo: no hay test dedicado en la rama y no figura en las altas del addendum; D-16 queda documentada en `INTERFACES.md`/`DECISIONES.md`.
- `docs/changes/*` no tocado (UC 1 → `implementado` lo hace el orquestador).
- Suites/cobertura: no ejecutadas por el scribe (no es su rol).
