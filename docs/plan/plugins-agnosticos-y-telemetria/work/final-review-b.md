# Revisión final Pass B — protocolo + visión holística del plan

**Veredicto:** APPROVE (sin bloqueantes). Ambas UCs en `implementado` correcto y completo; suite/cov/packaging verdes.

## Checks críticos

- **(1) Unidades `implementado`.** UC1: 38/38 RC `implementado`, 12/12 consumidores `actualizado`, D-16 `accepts_uuid_prefix` en Desviaciones aprobadas. UC2: 11/11 RC `implementado`, consumidores `sin cambio` (README/SKILL/config.example, AC-192), Desviaciones: Ninguna. Checklist CL-* en `pendiente` = correcto (puerta de `conciliado`, no de `implementado`).
- **(2) Consumidores coherentes.** SKILL×2 idénticos; config.example×2 idénticos; README.md/README.es.md paridad (39/39 headings, términos clave iguales); CERO `[runtime.telemetry]` en SKILL/config.example/READMEs.
- **(3) Catálogos.** acceptance-matrix AC-191..196 con UT-LOG-07.50/.54, UT-CFG-13.01–.06, UT-BE-06.05–.06; UT-CFG-13/UT-LOG-07/UT-BE-06 presentes en catálogos; shim retirado en `src` (backends/{base,registry}.py, sin ExcludedStoreError/RESERVED_DRIVER_NAMES); TRAZABILIDAD AC-179..196 cerrados; DECISIONES D-01..D-16 formalizadas.
- **(5) Aislamiento del plan.** Nada fuera de `docs/plan/` cita el plan; sin IDs de milestone en `src/`; BITACORA solo tabla con título.

## Textos obsoletos residuales (barrido reconcile-uc1)

**Confirmados (inventario previo):**

- `cursor` singular en salida `new` (debe ser `cursors`): README.md:995 · README.es.md:1014 · docs/INTERFACES.md:2485 · docs/recipes/01-new-mail-digest.md:81,114,257.
- `source.emlx_path` (debe ser `source.location`): docs/INTERFACES.md:2501 · docs/tests/content-wiring.md:12 (UT-CW-01.04).
- `E_OUTLOOK_NOT_RUNNING` (debe ser `E_CLIENT_NOT_RUNNING`): docs/tests/outlook-runtime.md:29 (OL-02.05) · docs/tests/smoke.md:89 (SMOKE-MCP.05).

**ADICIONALES — no en el inventario previo; el barrido debe ampliarse:**

- `docs/INTERFACES.md` conserva ~23 referencias obsoletas a la arquitectura antigua:
  - Cabecera L4 "PRD v2.22" (obsoleto; base 2.24).
  - "driver nativo" L612, 647, 1363, 1460, 1463, 1567, 1597, 1640, 1642, 1800, 1802, 2044, 2628.
  - "backends internos"/"backend interno" L1259, 1368, 1584, 1586, 1782.
  - Migración `schema 1/2` L1032, 1261–1262, 1275, 1794–1795, 2397–2398 (el código solo acepta `schema: 3`).
  - `event=start … backend=<driver nativo>` L1717–1719 (el código registra solo `command`+`drivers`).
  - `cli.main(argv, backend=…)` L100 · `accounts_db=None, backend=None` L1631 · `backend.parse_native_id` L1642.
- `docs/tests/plugins.md`: shim retirado aún descrito — L169 (UT-PL-07.01) "RESERVED_DRIVER_NAMES queda fuera de `__all__`" (debe ser "retirado"); L170 (UT-PL-07.02) "con `ExcludedStoreError` … operativos" (`ExcludedStoreError` retirado).

## Riesgo para reconcile-uc1

CL-06 busca frases exactas ("driver nativo del SO", "migración `schema 1 → 2`"); las variantes desnudas ("driver nativo", "`schema: 1/2`", "`backend=<driver nativo>`") y los dos textos de `plugins.md` pueden quedar sin barrer. Ampliar el inventario del barrido con las ubicaciones exactas listadas arriba.

**Nota:** los 2 known-failures `test_doc_15_08/15_10` (test_changes_structure) son preexistentes y enrutados a reconcile-uc1; no son nuevos ni enmascarados.
