# M16-2 — AST arquitectónico, 3.0.0a9, documentos consumidores UC1 y suite verde (parte final de M16)

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (**completa esta unidad**). **Oleada / lote:** 11 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m16` (compartida por 1a/1b/1c/2; NO merges).
- **Commit base:** punta actual de m16 tras 1c (`e61f5fb`). **Depende de:** M16-1a/1b/1c (F-01..F-09 cerrados). **Usado por:** M17 (inicio UC 2), runner-b4.
- **ACs:** AC-179/AC-180 (AST núcleo/frontera), AC-190 (`3.0.0a9`, límites, docs consumidores, suite completa verde + cov ≥85 %).
- **Brief original (leer entero, 112 l.):** `M16-ast-version-docs-uc1.md` — su alcance/ownership de docs y tests sigue vigente salvo lo que este brief amplía. **Spec de fixes:** `work/M16-core-fixes-spec.md` §3 (reconciliaciones), §7 (M16-2), §8 (D-B=A). Handoff: `work/M16-1c-handoff.md`.

## Objetivo

1. `tests/test_architecture.py` nuevo (`UT-BE-06`): AST (a) núcleo no importa `mailquery_plugins`; (b) plugins solo importan `mailquery.plugins`; (c) `sys.platform`/`platform.system` solo en `_platform.py`, `init_wizard.py` y lectura informativa de `--version`; (d) sin constantes de control por nombre de cliente en el núcleo.
2. `src/mailquery/__init__.py`: `__version__ = "3.0.0a9"` + docstring neutro agnóstico.
3. Documentos consumidores UC1 según brief original: `docs/INTERFACES.md`, `README.md`/`README.es.md` (idénticos), `skills/mailquery/SKILL.md` y `src/mailquery/data/SKILL.md` (idénticos), `docs/config.example.toml` y `src/mailquery/data/config.example.toml` (idénticos), recipes 01/02, `docs/security/threat-model.md`, `scripts/install.ps1` (chequeo `--version` sobre `drivers:`). Tests de docs/packaging/install/readonly/warnings/paginación del brief original.
4. Cerrar los 4 known restantes + residuales (spec §3/§7): **F-10/OL-32.06** (D-15/D-B=A): reconciliar el test y la expectativa a `E_CLIENT_BUSY`/`E_PERMISSION`/`E_PLUGIN_FAILED` según contrato UT-NID-04.01/UT-PL-05.06; NO tocar `native_ids.py`. **OL-35.13**: triage según spec (residual test_outlook). **Goldens G-01 TC-09.03/04**: recompurar `attachment_unavailable.json`/`attachment_blocked.json` al sobre plano `code`/`errors`/`hint` (localizar por grep). **G-02 PKG-02.03** y **G-03** ajustes mecánicos residuales de `test_outlook.py`.

## Ámbito de escritura

- El del brief original (docs consumidores, `scripts/install.ps1`, `src/mailquery/__init__.py`, `src/mailquery/data/*`, tests de docs/packaging/install/readonly/warnings/paginación, `tests/test_architecture.py` nuevo ≤1050).
- Ampliado: `tests/test_outlook.py` (≤7769 SIN crecer) para F-10/OL-35.13/G-03; fixtures de goldens TC-09.03/04 y PKG-02.03 (localizar por grep; otros módulos que los consuman solo si el golden lo exige, sin crecer).
- Brief propio, `evidencia/M16-2.md`, `work/M16-2-handoff.md`, `work/M16-2-proposals.md`.
- FUERA: `src/` salvo `__init__.py`/`data/` (fixes de núcleo ya cerrados en 1a/1b/1c); `native_ids.py`; catálogos compartidos `docs/tests/*` (reconciliación OL-32.06/outlook-runtime y altas nuevas → proposals para el scribe).

## Reglas y límites

- NO-ENMASCARAR: reconciliar F-10 es alineación al contrato aprobado (citar UT-NID-04.01/UT-PL-05.06 en proposals), NO debilitar aserciones ni skip. Si OL-35.13 u otro residual resulta bug real de src fuera de scope: known-failure con evidencia + propuesta, handoff; no fix fuera de scope.
- src ≤800, tests ≤1050 (NO-CRECEN: test_outlook ≤7769, test_cli ≤4536, test_search ≤3876, test_integration ≤2927, test_body_sources ≤1050 margen 3); ≤120 chars, nesting ≤4. Comentarios inglés sin citar planes/IDs (tests pueden citar IDs PRD/catálogo).
- IDs libres: UT-BE-06 (AST), UT-BE-07 si hace falta otro grupo; PKG-05/RF-113/AC-190 según preflight.

## Puertas

1. **Baseline al inicio:** `PYTHONPATH=src python3 scripts/run-test.py suite` con log completo (la salida de `one` trunca; usar `suite` para la lista completa de fallos). Esperado: solo los 4 known (OL-32.06, OL-35.13, TC-09.03/.04) + host skips. Registrar conteos en evidencia.
2. **Cierre:** `suite` completa **0 fallos** (solo host skips documentados) + `cov` global **≥85 %**. Si `test_packaging` compara contra metadatos del editable instalado (venv apunta al checkout principal), NO hackear: registrar el desfase; el orquestador refresca el editable tras el merge (protocolo M16).
3. `verify-milestone.py` según REGLAS.md (base batch-4, evidencia ≤35). Logs `/tmp/mplan-plugins-agnosticos-y-telemetria`, `UV_CACHE_DIR=/tmp/mplan-plugins-agnosticos-y-telemetria/uv-cache`.
- Lectura acotada: grep + rangos ≤200; NO leer test_outlook ni catálogos enteros. Budget ~100 calls; handoff limpio si se agota (suite+cov finales pueden exceder el budget si es lo único restante).

## Evidencia / Definición de Hecho

- `evidencia/M16-2.md` ≤35 (Git, ACs -> tests, baseline suite, suite final 0 fallos, cov ≥85 %, Goldens, Handoff, Riesgos). UT-BE-06 verde; `3.0.0a9`; docs consumidores sin textos obsoletos; 4 known cerrados; UC1 lista para `implementado`. Commits en rama m16. Final ≤60 líneas: estado, calls, commits, conteos suite/cov, paths.