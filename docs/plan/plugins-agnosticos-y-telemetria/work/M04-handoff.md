# Handoff M04 — consumidores fuera de alcance pendientes de migrar

M04 quedó **verde** en su puerta (`one`, `cov` 100.0 % y `verify-milestone.py` PASS) en `067afcc`. No se editó ningún archivo fuera del ámbito.

## 1. Hecho

- `registry.py`: descubrimiento exclusivo por entry points `mailquery.backends` (sin fallback estático, sin nombres reservados y sin filtro por SO); `entries()`/`installed()`/`versions()`/`declared()` solo usan metadata; `info()`/`load()` cargan solo el driver solicitado; `open()` invoca `check_compatibility()` antes de `cls(context)` y mapea `PluginError` de importación, hook o constructor a un `MailqueryError` con `code`, `plugin_code`, `message` y `hint`.
- `backends/__init__.py`: shim mínimo (D-06); no importa `mailquery.config` ni backends a nivel de módulo; `get_backend` y `backend_class` lanzan `RuntimeError`.
- `attachments/paths.py` y `cli_style.py`: plataforma vía `mailquery._platform`; `paths.py` reexporta de `_platform` las constantes `WINDOWS_PATH_BUDGET_BYTES`, `POSIX_COMPONENT_MAX_FALLBACK` y `POSIX_PATH_MAX_FALLBACK` que importa `mailquery.attachments.__init__`.
- `tests/test_registry_dynamic.py`: 50 tests nuevos (UT-PL-08, 100 % de cobertura de los tres módulos); `tests/test_cli_style.py`: parches de plataforma migrados y guard de importación para las vistas.

## 2. Contrato nuevo del registro que consumen M09–M13

**Tabla: Cambios de API del registro y del shim**

| Punto | Antes | Ahora |
|---|---|---|
| Construcción | `BackendRegistry(platform=..., entry_points=...)` | `BackendRegistry(entry_points=...)`; sin `platform` |
| Versiones | `versions(platform=...)` filtraba built-ins por SO | `versions()` sin parámetro; lista alfabética de todos los entry points desde metadata |
| Metadatos | `DriverMetadata` incluía `internal` | Sin `internal`; `capabilities` incluye `execution` solo si el plugin lo declara |
| Apertura | `open()` instanciaba sin comprobar compatibilidad | `open()` exige `check_compatibility()` invocable en el entry point (clase o fábrica) y lo llama antes de `cls(context)` |
| Errores | `PluginError` del constructor/hook se envolvía en `E_PLUGIN_INCOMPATIBLE` | `PluginError` se mapea por `reason` con `plugin_code`; los errores propios del registro llevan `plugin_code = None` |
| Shim `backends` | Reexportaba `BackendRegistry`/`DriverMetadata`/`package_version` y seleccionaba backend por SO | Solo `backend_class`/`get_backend`, stubs que lanzan `RuntimeError`; se elimina en M13 |

## 3. Pendientes por archivo y milestone

**Tabla: Migraciones fuera del ámbito de M04**

| Archivo | Punto | Cambio requerido | Milestone |
|---|---|---|---|
| `src/mailquery/cli.py` | L30 (`from mailquery.backends import backend_class, get_backend`), L887/L901 (`backend_class`), L1322 (`get_backend`) | Dejar de usar los stubs (ahora lanzan `RuntimeError`) y resolver todo por `BackendRegistry`. | M13 |
| `src/mailquery/cli.py` | L289 (`BackendRegistry().versions(platform=sys.platform)`) | Llamar `versions()` sin `platform`; formato `--version` sin campo `backend` (RF-117). | M13 |
| `src/mailquery/cli.py` | L94 y L1933 (`RESERVED_DRIVER_NAMES`) | Sustituir el filtro por nombre por `Capabilities.execution` y retirar el import del alias. | M09/M13 |
| `src/mailquery/cli.py` | `_record_driver_check`/`_native_driver_metadata` (~L2951–L3000) y `_open_drivers` (~L1384–L1423) | `DriverMetadata` ya no trae `internal`; validar plugins por `open()`/`check_compatibility()` y degradar fallos en `doctor`; construir `PluginContext` completo y pasar `native_ids`. | M13 |
| `src/mailquery/config_cli.py` | L20 y L667 (`get_backend`) | Abrir el driver declarado con `BackendRegistry.open_drivers([driver], context=...)`. | M10 |
| `src/mailquery/init_wizard.py` | L22/L166 (`get_backend`), L337 (`registry.info`), L341 (`metadata.get("internal")`), L346 (`registry.open`) | Abrir cada plugin con el registro (exige `check_compatibility()`), retirar `internal` y `get_backend` y construir `PluginContext` completo. | M10 |
| `src/mailquery/config.py` | L110 (`from mailquery.backends.registry import BackendRegistry`) | Sin cambio por M04; sigue roto por `platform_native_driver` (M09). Al migrarlo no necesita cambios de registro (`BackendRegistry()` e `is_installed` siguen vigentes). | M09 |
| `tests/fakes/plugin.py` | `FakePluginBackend` y `plugin_factory` no definen `check_compatibility` | Añadir el hook (clase y fábrica) para que `registry.open()` los acepte; revisar `internal_entry_points()` si deja de usarse. | M09 |
| `tests/test_packaging.py` | L128, L154–L155 (`BackendRegistry(..., platform="darwin")`) | Retirar `platform=` y validar los entry points de `pyproject.toml`. | M09 |
| `tests/test_plugins.py`, `test_multidriver.py`, `test_search_cursor.py`, `test_group_count.py`, `test_content_wiring.py`, `test_warnings_integration.py`, `test_search.py`, `test_mailboxes_cli.py`, `test_config_writer.py`, `test_doctor.py`, `test_fields.py`, `test_uid.py`, `test_remote_attachments.py`, `test_backends.py`, `test_body_sources.py` | Constructores `BackendRegistry(..., platform=...)`; aserciones de `internal`, nombres reservados, filtro SO y fallback de desarrollo; imports o llamadas a `get_backend`/`backend_class`; pruebas de selección por SO (UT-BE-01) | Migrar a registro solo por entry points (sin `platform`/`internal`/reservados), añadir `check_compatibility()` a dobles, retirar UT-BE-01 y usar entry points falsos con hook. | M15a–M15e |
| `tests/test_cli_style.py` | `InitAndInstallViewTests` (4 tests) | Guard ya añadido: se omiten mientras `config.py` falle por M03 y se reanudan solos al migrar `config.py`; verificar que corren en M09/M15. | M09 |
| `src/mailquery/backends/__init__.py` | Shim temporal D-06 | Eliminar el archivo cuando `cli.py`/`config_cli.py`/`init_wizard.py` dejen de importar `get_backend`/`backend_class`. | M13 |

## 4. Estado de importación tras M04

- Importan limpiamente (comprobado con `PYTHONPATH=src`): `mailquery.backends`, `mailquery.backends.registry`, `mailquery.attachments.paths`, `mailquery.cli_style`.
- Siguen fallando por `platform_native_driver` retirado en M03: `config.py` y sus consumidores (`config_writer.py`, `cli.py`, `cli_help.py`, `cli_validation.py`, `harness_install.py`, `init_view.py`, `mailboxes_text.py`, `mcp_server.py`, `config_cli.py`, `init_wizard.py`, `search.py`). Es la regresión temporal aceptada D-05/R-01; no la introduce M04.
- Los built-ins `apple_mail`/`outlook` son temporalmente indescubribles hasta que M09 declare sus entry points en `pyproject.toml`.

## 5. Siguiente comando

- Reproducir la puerta de M04 en `.worktrees/m04`:
  `python3 scripts/run-test.py one tests/test_registry_dynamic.py tests/test_cli_style.py`
  `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m04-cov.log --include="src/mailquery/backends/registry.py,src/mailquery/attachments/paths.py,src/mailquery/cli_style.py" -- tests/test_registry_dynamic.py tests/test_cli_style.py`
  `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-1 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## 6. Fallos abiertos

- Ninguno en el ámbito de M04. Las puertas `one` (58 tests, 4 omitidos), `cov` (100.0 %) y `verify-milestone.py` (`status: PASS`, árbol limpio) pasaron en `067afcc`.
- Los 4 tests omitidos de `test_cli_style.py` dependen de que M09 restaure `config.py`; no bloquean la puerta de M04 y se reanudan automáticamente.
- Los fallos de consumidores fuera de ámbito listados en §3 no bloquean la puerta de M04 y quedan asignados a M09/M10/M13/M15a–M15e.
