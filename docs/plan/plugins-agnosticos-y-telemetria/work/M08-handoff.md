# Handoff M08 → M09 / M15a — `OutlookBackend` listo

**Estado:** M08 completo y en verde. `tests/test_outlook_plugin.py`: 7/7 `OK`; `verify-milestone.py` sobre la base del lote: `PASS` y árbol limpio. Sin fallos abiertos dentro del alcance de M08.

## Qué se hizo

- Creado `src/mailquery_plugins/outlook/backend.py` (439 líneas) con `OutlookBackend` y `src/mailquery_plugins/outlook/__init__.py` que lo reexporta.
- Creado `tests/test_outlook_plugin.py` (230 líneas): UT-PL-10 `.01`–`.07`.
- Eliminados `src/mailquery/backends/outlook.py` y `src/mailquery/backends/outlook_com.py`; el shim `backends/__init__.py` y el núcleo no los importaban.
- Sin cambios en `pyproject.toml`, `apple_mail/`, `tests/mocks/__init__.py`, `tests/test_outlook.py` ni códigos de error del núcleo.
- Evidencia en `evidencia/M08.md`; propuestas en `work/M08-proposals.md`.

## Contrato para M09

- **Entry point sugerido:** `outlook = mailquery_plugins.outlook:OutlookBackend` en `[project.entry-points."mailquery.backends"]`.
- **Constructor:** `OutlookBackend(context)` posicional (como llama `BackendRegistry.open`); seams solo para tests: `outlook_app`, `registry`, `security_center`, `pywin32`, `gen_path`, `tmp_root`, `watchdog`.
- **Contexto:** el backend usa `context.home`, `context.tmp_dir`, `context.native_ids` (cierre idempotente en `close()`), `context.emit_warning`, `context.log_event` y `context.abort_on_timeout`. M09 debe construir `PluginContext(emit_warning=...)` para que los avisos lleguen a `warnings` de la operación con formato `"<code>: <detail>"`.
- **`W_STORE_EXCLUDED`:** lo emite `MailboxesService` una vez por instancia al clasificar el perfil (primera llamada a `accounts()` o `mailboxes()`); el detalle es `<etiqueta> at <ruta> is excluded: <reason>` (o `<etiqueta> is excluded: <reason>` sin ruta). Al omitir cuentas declaradas con `excluded_reason`, reutilizar/suprimir ese aviso para no duplicarlo.
- **`doctor`:** `doctor_checks()` devuelve los 5 chequeos `pywin32`, `outlook`, `stores`, `readonly_strategy`, `object_model_guard`; `bind_doctor_timeout(finish)` y `bind_command(command)` ya están implementados. El `doctor` del núcleo debe seguir sin lanzar Outlook.
- **Compatibilidad:** `check_compatibility()` exige `sys.platform == "win32"` y `win32com` importable; lanza `PluginError(OS_INCOMPATIBLE, plugin_code="E_OUTLOOK_UNSUPPORTED_OS")` o `PluginError(DEPENDENCY_MISSING, plugin_code="E_OUTLOOK_PYWIN32_MISSING")` (vía `com_proxy.dependency_missing()`).
- **Cobertura:** pendiente de M09 al añadir `src/mailquery_plugins` a `[tool.coverage.run].source`; medir con `tests/test_outlook_plugin.py`.

## Contrato para M15a (migración de `tests/test_outlook.py`)

- El seam `bind_home` ya no existe: la ruta viene en `PluginContext(home=..., tmp_dir=...)`; `tmp_root` sigue aceptándose para confinar `gen_py`.
- `excluded_stores()`, `labels_available`, `parse_uid` y `ExcludedStoreError` están retirados: `find_message` devuelve `None` para uids de stores excluidos; `AccountRow` lleva `excluded_reason`.
- El staging de adjuntos vive bajo `context.tmp_dir/staging`.
- `get_drive_type` fuera de Windows devuelve `DRIVE_UNKNOWN`: usar rutas UNC o parchear `get_drive_type` para probar `network_path` en unidad mapeada.
- Los avisos `W_STORE_EXCLUDED` los emite el plugin; el núcleo los añade a `warnings` desde el sink.

## Fallos abiertos / fuera de alcance

- **Preexistente (base `a3179ea`):** `python3 scripts/run-test.py one tests.test_store.PluginImportBoundaryTests` falla por `com_client.py` (M07) importando `win32com`, `pythoncom` y `pywintypes`; el test de `tests/test_store.py` solo admite stdlib + `mailquery_plugins`/`mailquery`. AC-180 solo restringe imports de `mailquery` fuera de `mailquery.plugins` (0 en `outlook/`). Propuesta de ajuste en `work/M08-proposals.md`; no forma parte de la puerta de M08.
- **Esperados hasta hitos siguientes:** `tests/test_outlook.py` y demás tests que importan `mailquery.backends.outlook*` fallan hasta M15a; la suite completa no se ejecutó (R-01/D-05 fuera de alcance); cobertura diferida a M09.

## Comando siguiente

`python3 scripts/run-test.py one tests/test_outlook_plugin.py` y, tras M09, cocer la puerta de lote con `verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-2 ...`.
