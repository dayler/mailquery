# Decisiones, riesgos y respuestas del dueño — plugins-agnosticos-y-telemetria

## Decisiones abiertas

Ninguna. Todas las preguntas de diseño quedaron resueltas en ambas UCs aprobadas.

## Decisiones aplicadas en la planificación

- **D-01. Plan unificado para dos UCs dependientes.** `telemetria-desarrollo` depende directamente de `arquitectura-plugins-agnostica` y continúa su secuencia de IDs (`RF-119`, `AC-191`). Se planifican en una sola rama `feature/plugins-agnosticos-y-telemetria` con 5 lotes (lotes 1–4 para UC 1; lote 5 para UC 2) y dos commits de conciliación secuenciales al final del lote 5 (`docs(prd): reconcile arquitectura-plugins-agnostica` y después `docs(prd): reconcile telemetria-desarrollo`), conforme a `docs/changes/PROTOCOLO.md`.
- **D-02. Partición modular de los plugins extraídos (`M05`–`M08`) para cumplir ≤ 800 líneas.** Al trasladar `apple_mail.py` (1.026 líneas), `store.py` (855), `emlx.py` (958), `outlook.py` (2.408) y `outlook_com.py` (892) a paquetes nuevos bajo `src/mailquery_plugins/`, cada archivo nuevo debe cumplir ≤ 800 líneas, ≤ 120 caracteres y ≤ 4 niveles de anidamiento (`AGENTS.md`). Se dividen por responsabilidad en dos pasos por plugin: primero módulos base (`M05` para `apple_mail`, `M07` para `outlook`) y después clase `*Backend`, retirada de legados y tests (`M06`, `M08`).
- **D-03. Módulos de extracción compensatoria en archivos legados > 800 líneas y nuevos módulos de test para archivos > 1.050 líneas.** Para no hacer crecer archivos legados por encima de sus límites (`plugins/api.py` 876, `search.py` 3.365, `output.py` 1.915, `attachments/engine.py` 975, `cli.py` 3.269; y `test_plugins.py` 1.802, `test_state.py` 1.176, `test_outlook.py` 7.769, `test_multidriver.py` 1.596, `test_cli.py` 4.536), se crean módulos auxiliares acotados (`plugins/runtime.py`, `search_plugins.py`, `cli_doctor.py`) y módulos de test dedicados (`test_plugins_v1.py`, `test_state_v3.py`, `test_registry_dynamic.py`, `test_apple_mail_plugin.py`, `test_outlook_plugin.py`, `test_multidriver_degradation.py`, `test_attachment_plugins.py`, `test_cli_unified.py`), restringiendo los cambios en archivos de test legados a actualizar/retirar aserciones obsoletas sin crecer.
- **D-04. Justificación explícita de tamaño para milestones con ≥ 4 archivos en `src/` o ≥ 5 archivos de código/test.**
  - `M01` (3 `src/`, 2 `tests/` = 5): `_platform.py`, `errors.py` y `warnings.py` forman la base sin dependencias de todo el plan.
  - `M02` (4 `src/`, 2 `tests/` = 6): `backends/base.py` + `plugins/__init__.py` + división compensatoria `plugins/api.py` → `plugins/runtime.py` (D-03) + `test_plugins_v1.py` y `tests/fakes/*`.
  - `M04` (4 `src/`, 2 `tests/` = 6): `registry.py` + shim temporal en `backends/__init__.py` (D-06) + migración trivial de `sys.platform` en `paths.py`/`cli_style.py`.
  - `M05` (6 `src/` nuevos, 3 `tests/` = 9) y `M07` (6 `src/` nuevos): partición obligatoria ≤ 800 líneas de `store`/`emlx`/`accounts` (M05) y de los auxiliares COM/datos de `outlook` (M07) conforme a D-02.
  - `M06` (2 `src/` nuevos + 4 borrados, 2 `tests/`) y `M08` (2 `src/` nuevos + 2 borrados, 1 `tests/`): conmutación atómica del `*Backend` y eliminación de los archivos legados.
  - `M09` (3 `src/` + `pyproject.toml`, 5 `tests/` = 9): entry points en `pyproject.toml`, prefijo `<driver>:` en `config_schema.py`/`config.py`/`config_writer.py` y actualización de `fakes/*` + tests de config/empaquetado no-CLI.
  - `M10` (3 `src/`, 1 `tests/` = 4): `config_cli.py`, `init_wizard.py` y `mailboxes_text.py` con el módulo unitario no-CLI `tests/test_config_cli_unit.py`.
  - `M11` (3 `src/`, 2 `tests/` = 5): `search_plugins.py` (D-03) + `search.py` + `output.py` + `test_multidriver_degradation.py` y `test_output.py`.
  - `M13` (4 `src/` + 1 borrado, 4 `tests/` = 8): `cli_doctor.py` (D-03) + `cli.py` + `cli_help.py` + retirada de shims (`ExcludedStoreError` y `backends/__init__.py`, D-06) + `test_cli_unified.py`, `test_doctor.py`, `tests/mocks/__init__.py` y `tests/help_expectations.py`.
  - `M14a` (1 `src/`, 4 `tests/` = 5): `mcp_server.py` y sincronización de los 4 módulos `test_mcp_*.py`.
  - `M14b` (0 `src/`, 5 `tests/` + `fixtures/`): sincronización mecánica de integración, contenido, políticas de buzón, instalador de harness y tests de humo.
  - `M15a` (0 `src/`, 5 `tests/`), `M15b` (0 `src/`, 6 `tests/`), `M15c` (0 `src/`, 8 `tests/`), `M15d` (0 `src/`, 4 `tests/`) y `M15e` (0 `src/`, 3 `tests/`): migración exclusivamente mecánica (0 cambios en `src/`) de los 26 tests CLI legados tras el corte de `cli.py` en M13, particionados en 5 slices paralelos por área funcional en oleada 10 (junto con M14a y M14b) para mantener cada subagente holgadamente dentro de `tool-call-budget` (100) y `peak-context-tokens` (150.000).
  - `M16` (1 `src/` + 2 `data/` + docs/scripts, 7 `tests/`): cierre de UC 1 sin lógica de negocio (solo `__version__ = "3.0.0a9"`, `test_architecture.py` y sincronización de documentos consumidores).
  - `M17` (4 `src/`, 3 `tests/` = 7): `TelemetryConfig` en la tríada acoplada `config_schema.py`/`config.py`/`config_writer.py` + módulo autocontenido `telemetry.py`.
  - `M18` (4 `src/`, 4 `tests/` = 8): cableado mínimo perezoso en `output.py`, `mcp_server.py`, `cli.py` y `cli_doctor.py` + tests E2E/AST y 2 documentos de UC 2.
- **D-05. Transición de pruebas durante refactorización transversal.** Entre M01 y M12 los gates `tests.one` y `tests.cov -- <tests>` ejecutan únicamente los nuevos módulos unitarios y los tests no-CLI de cada milestone (limitando `--include` de `cov` a módulos nuevos o completamente cubiertos por esos tests para respetar `fail_under = 85` de `pyproject.toml`); los 26 tests CLI legados se migran en paralelo en M15a–M15e tras actualizar `cli.py` en M13. La suite completa + cobertura global ≥ 85 % se exigen en verde al cerrar M16 (primer push al PR, lote 4) y M18 (lote 5).
- **D-06. Shims temporales mínimos hasta M13.** Para evitar `ImportError` al importar `mailquery.cli` durante M02–M12, `backends/base.py` conserva un alias mínimo `ExcludedStoreError` y `backends/__init__.py` conserva un shim mínimo hasta que M13 actualiza `cli.py` y elimina ambos definitivamente (verificado además por el test AST `UT-BE-06` en M16).

## Desviaciones aceptadas en el lote 1

- **D-07. Alias de compatibilidad `RESERVED_DRIVER_NAMES` fuera de `__all__`.** En M02 se conserva `RESERVED_DRIVER_NAMES` en `mailquery.plugins.api` como alias fuera de `__all__` porque `backends/registry.py`, `cli.py` y `tests/test_remote_attachments.py` lo importan a nivel de módulo; el runtime solo lo usa como respaldo de ejecución para drivers legados sin `Capabilities.execution` declarado. El alias y el respaldo se retiran en M09/M13/M15.
- **D-08. Guard de importación y `@unittest.skipIf` en `tests/test_cli_style.py`.** M04 hizo crecer el archivo 5 líneas (121 → 126): un guard de importación y `@unittest.skipIf` para los 4 `InitAndInstallViewTests`, que importan `harness_install`/`init_view` y dependen transitoriamente de `config.py` (roto por M03). No es un archivo legado por encima del límite de 1.050 líneas y no añade lógica de test (los 50 tests nuevos están en `tests/test_registry_dynamic.py`, D-03); los 4 tests se omiten hasta M09 y se reanudan solos. Aceptado bajo R-01/D-05.
- **D-09. `DriverMetadata.capabilities.execution` solo cuando se declara.** M04 expone `execution` en `DriverMetadata.capabilities` únicamente si el plugin lo declara; cuando falta, el runtime aplica `worker_thread` por defecto. Se acepta tal cual, sin exponer siempre el modo efectivo.

## Desviaciones aceptadas en el lote 2

- **D-10. Test de frontera de imports más estricto que AC-180/RF-113 (corregido en M06).** El test AST `PluginImportBoundaryTests` de M05 (`tests/test_store.py`) prohibía toda raíz de import distinta de `mailquery_plugins`/`mailquery`, marcando los imports perezosos de pywin32 (`win32com`, `pythoncom`, `pywintypes`) de `src/mailquery_plugins/outlook/com_client.py`, que son dependencias opcionales legítimas de terceros. AC-180 y RF-113 solo prohíben imports de `mailquery` fuera de `mailquery.plugins`. M06 corrigió el test en `aec5de4` (ámbito ampliado solo a esa clase): conserva la frontera de `mailquery`, admite las raíces opcionales `win32com`/`pythoncom`/`pywintypes`, renombra el método a `test_plugin_modules_import_only_public_plugin_api` y corrige el docstring. `tests/test_store.py` 835 → 843 líneas (≤1.050), 52/52 OK; puerta M06 148/148 OK; `verify-milestone.py` PASS. Aceptado bajo R-01/D-05.

## Desviaciones aceptadas en el lote 3

- **D-11. Guard de importación de `cli` en `tests/test_packaging.py` (transitorio, reparación en M13).** M11 retiró de `search.py` los símbolos `_excluded_store_error`, `_config_for_driver`, `_resolved_scope` y `_store_excluded_warning`, que `cli.py` (L95–110) aún importa; hasta que M13 migre `cli.py` a `search_plugins.open_for_uids(..., command=...)`, `import mailquery.cli` lanza `ImportError`. Para no romper la puerta de packaging, `tests/test_packaging.py` añadió un guard `try/except ImportError` (L31–34) que deja `cli = None`, y `@unittest.skipIf(cli is None, ...)` (L393/L833) sobre DOC-17.03 (def L394) y DOC-28.01 (def L834). En el checkout principal la puerta de packaging da 38 OK, `skipped=2`. Regresión transitoria BY DESIGN bajo R-01; M13 retira el guard y los `skipIf`, y DOC-17.03/28.01 se reanudan solos. PKG-01.02 (entry points) SÍ corrió. Aceptado bajo R-01/D-05.

## Desviaciones aceptadas en el lote 4

- **D-12. Known-failure UT-RMT-05.05 (M15d) = regresión de núcleo.** `attachments/engine.py::_reason_error` pierde `hint`/`detail` con `PluginError(Reason.TIMEOUT)`; registrado sin enmascarar, fix enrutado a M16 (`work/M15d-proposals.md` §1).
- **D-13. Known-failures de núcleo M15a/M15c/M15e enrutados a M16.** Watchdog Outlook, `MessageNotFound` swallow (`runtime._execute`), `parse_native_id` en show, `com_call_failed`, apple_mail int/str (`recipients`/`parse_native_id`), goldens TC-09.03/04; sin skip ni aserciones debilitadas (`work/M15a-proposals.md` §6/§7, M15c, M15e §2).
- **D-14. Split de M16 (aprobado por el dueño 2026-12-28).** El brief de M16 solo cubría AST+versión+docs UC1, pero D-05/MASTER-PLAN exigen suite 100% verde al cerrar lote 4. Se divide en partes secuenciales: M16-1 fixes de núcleo (src; sub-split por área si ≥4 archivos) y M16-2 AST+versión 3.0.0a9+docs UC1+suite/cov verde. Un explorer consolida las propuestas M14b/M15a–e en `work/M16-core-fixes-spec.md`; el orquestador revisa los briefs. Mantiene 23 milestones (partes, no milestones nuevos).

## Riesgos

- **R-01. Regresiones temporales entre M01 y M15e.** Mitigación: D-05 y D-06 (shims temporales hasta M13, gates unitarios no-CLI en M01–M12, migración dedicada en paralelo de tests CLI legados en M15a–M15e, primer push al PR solo al cerrar M16 con suite 100 % verde).
- **R-02. Pérdida de cobertura ≥ 85 % al añadir `src/mailquery_plugins` en `[tool.coverage.run]`.** Mitigación: `test_outlook.py` y `test_outlook_plugin.py` cubren Outlook con dobles portables en las 3 plataformas; se verifica cobertura acotada en M09+ y global en M16 y M18.
- **R-03. Superar límites de líneas o anidamiento en archivos legados (`cli.py`, `search.py`, `output.py`, `attachments/engine.py`, `test_cli.py`, `test_outlook.py`, etc.).** Mitigación: D-03 y `verify-milestone.py --worktree . --base <rama-lote>` obligatorio en cada milestone.
- **R-04. Colisión de anclas entre UC 1 y UC 2 al conciliar el PRD.** Mitigación: conciliar estrictamente UC 1 primero (paso 5 de `PROTOCOLO.md` repara anclas en UC 2) y UC 2 inmediatamente después en un segundo commit, validando `doc_14` y `doc_15` tras cada commit.

## Respuestas del dueño

- **2026-12-28:** Confirmado plan unificado para `arquitectura-plugins-agnostica.md` y `telemetria-desarrollo.md`, con ambas UCs comprometidas y subidas a `develop` (`3b5b5f2`, `[skip ci]`) antes de escribir el plan.
