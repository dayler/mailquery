# M16 — Test AST arquitectónico, `3.0.0a9`, documentos consumidores y scripts (UC 1)

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (**completa esta unidad**).
- **Oleada / lote:** 11 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m16`, creada desde la punta de la rama de lote.
- **Commit base:** (entregado por el orquestador al lanzar). **Línea base de suite:** (entregada por el orquestador al lanzar).
- **Depende de:** M14a (`mcp_server.py` y `test_mcp_*`), M14b (tests de integración/contenido/harness/humo), M15a–M15e (los 26 tests CLI legados migrados en oleada 10). **Usado por:** M17 (inicio de UC 2).
- **ACs:** AC-179 (test AST núcleo agnóstico), AC-180 (test AST frontera de plugins), AC-190 (`__version__ = "3.0.0a9"`, límites `AGENTS.md`, documentos consumidores y suite completa en verde).

## Objetivo

Añadir el test AST arquitectónico (`tests/test_architecture.py`), subir `__version__` a `"3.0.0a9"` con docstring neutro y sincronizar todos los documentos consumidores y scripts de UC 1, dejando la suite completa y la cobertura global ≥ 85 % en verde al cierre del lote 4.

## Alcance

- `src/mailquery/__init__.py`: actualizar `__version__ = "3.0.0a9"` y reemplazar el docstring específico de Apple Mail por un docstring neutro agnóstico de clientes.
- Crear `tests/test_architecture.py` (grupo `UT-BE-06`, cubre AC-179 y AC-180):
  - (a) Ningún módulo bajo `src/mailquery/` importa `mailquery_plugins`.
  - (b) Ningún módulo bajo `src/mailquery_plugins/` importa de `mailquery` fuera de `mailquery.plugins`.
  - (c) Ningún módulo bajo `src/mailquery/` fuera de `_platform.py`, `init_wizard.py` y la lectura informativa de `--version` referencia `sys.platform` ni `platform.system`.
  - (d) Ningún módulo bajo `src/mailquery/` contiene constantes de control por nombre de cliente (`apple_mail`, `outlook`).
- Actualizar todos los documentos consumidores y scripts listados en `arquitectura-plugins-agnostica.md`:
  - `docs/INTERFACES.md`, `README.md` y `README.es.md` (contenido idéntico en ambos idiomas), `skills/mailquery/SKILL.md` y `src/mailquery/data/SKILL.md` (idénticos), `docs/config.example.toml` y `src/mailquery/data/config.example.toml` (idénticos), `docs/recipes/01-new-mail-digest.md`, `docs/recipes/02-search-invoices.md`, `docs/security/threat-model.md`, `scripts/install.ps1` (comprobación de `--version` en `drivers:` en lugar de `backend outlook`).
- Actualizar tests de documentación/empaquetado/solo-lectura: `tests/test_packaging.py` (incluidos `test_tc_06_02` y `test_pkg_02_01`: omitir la comprobación contra metadatos editables desactualizados de `.venv` cuando el test corre desde un worktree cuyo `__version__` difiere de `.venv`; el orquestador refresca `.venv` y reejecuta `test_packaging.py` en el checkout principal tras integrar M16), `tests/test_install_scripts.py`, `tests/test_harness_docs.py`, `tests/test_readonly.py`, `tests/test_warnings_docs.py`, `tests/test_docs_paginacion_config.py`.
- Verificar ausencia de todos los textos obsoletos listados en `CL-06` de `arquitectura-plugins-agnostica.md` fuera de `docs/prd/` (que se concilia en el lote 5).

## Fuera de alcance

- Conciliación de `docs/prd/*.md` (se ejecuta localmente en el lote 5 antes del PR final).
- Telemetría de desarrollo (M17–M18, UC 2).

## Ámbito de escritura

- `src/mailquery/__init__.py`
- `src/mailquery/data/SKILL.md`, `src/mailquery/data/config.example.toml`
- `docs/INTERFACES.md`, `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/config.example.toml`, `docs/recipes/01-new-mail-digest.md`, `docs/recipes/02-search-invoices.md`, `docs/security/threat-model.md`
- `scripts/install.ps1`
- `tests/test_architecture.py` (nuevo, ≤ 1.050 líneas)
- `tests/test_packaging.py`, `tests/test_install_scripts.py`, `tests/test_harness_docs.py`, `tests/test_readonly.py`, `tests/test_warnings_docs.py`, `tests/test_docs_paginacion_config.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M16-ast-version-docs-uc1.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M16.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M16-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M16-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RNF-23` (líneas 180–191), `AC-179`, `AC-180`, `AC-190` (líneas 332–355).
- `## Documentos consumidores` y `CL-06`, `CL-10`, `CL-11` (líneas 429–457).

## Puntos de entrada en código

En `3b5b5f2`:

- `src/mailquery/__init__.py` (L1–13).
- `scripts/install.ps1` (comprobación de `-v` / `--version`).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04, D-05:** M16 cierra UC 1 y ejecuta la suite completa + cobertura global ≥ 85 % antes del primer push al PR único.

## Fases

**Tabla: Fases de M16**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `src/mailquery/__init__.py` (`3.0.0a9`) y crear `tests/test_architecture.py` (`UT-BE-06`) | ✅ |
| 2 | Sincronizar todos los documentos consumidores y `scripts/install.ps1` | ✅ |
| 3 | Actualizar tests de docs/empaquetado/scripts y ejecutar suite completa + cobertura global ≥ 85 % | ✅ |
| 4 | Verificación de cierre, evidencia y propuestas de estado `implementado` para UC 1 | ✅ |

## Pruebas

- Nuevo grupo `UT-BE-06` en `tests/test_architecture.py` (AC-179, AC-180).
- Suite completa (`tests.suite`) y cobertura global (`tests.cov`) ≥ 85 %.

## Documentación

Todos los documentos consumidores de UC 1 listados en el ámbito de escritura.

## Actualizaciones de especificación

Proponer en `work/M16-proposals.md`: marcar `RC-01…RC-38` de `arquitectura-plugins-agnostica.md` como `implementado`, todos sus documentos consumidores (excepto `docs/tests/`, que actualiza el orquestador) como `actualizado`, estado de UC 1 → `implementado`, y alta de `UT-BE-06` en `docs/tests/state-backends.md` y `acceptance-matrix.md`.

## Puertas

- `python3 scripts/run-test.py one tests/test_architecture.py tests/test_packaging.py tests/test_install_scripts.py tests/test_harness_docs.py tests/test_readonly.py tests/test_warnings_docs.py tests/test_docs_paginacion_config.py`
- `python3 scripts/run-test.py suite /tmp/mplan-plugins-agnosticos-y-telemetria/m16-suite.log`
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m16-cov.log`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más resultado de `UT-BE-06`, verificación de cero textos obsoletos en documentos consumidores y cobertura combinada ≥ 85 %.

## Definición de Hecho

- `test_architecture.py` y la suite completa pasan con 0 fallos nuevos y cobertura ≥ 85 %.
- `__version__ == "3.0.0a9"` y todos los documentos consumidores de UC 1 están actualizados y sin textos obsoletos.
- UC 1 lista para pasar a `implementado` por el orquestador.

## Registro de progreso

**Tabla: Registro de progreso de M16**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-29 | 1–4 | Partes 1a/1b/1c/2: fixes de núcleo y plugins, AST `UT-BE-06`, `3.0.0a9`, docs consumidores; suite 2569 OK (11 skips de host + 3 condicionales de packaging), cov 92.9 %; review-a APPROVE; merge `919ec70`. |
