# Propuestas de M08 — documentos compartidos

M08 no modifica documentos compartidos; estas propuestas son para el orquestador y los hitos consumidores (M09, M15a).

## Avance de unidades de cambio

**Tabla: Propuestas de avance de RC-11, RC-12, RC-25 y RC-30**

| Unidad | Documento destino | Propuesta | Evidencia |
|---|---|---|---|
| RC-11 | `docs/prd/09-arquitectura.md` (`### 9.1`, `### 9.2`) | Avance: el plugin `outlook` está completo bajo `src/mailquery_plugins/outlook/` (`backend.py` con `OutlookBackend` y `__init__.py` que lo reexporta) sobre los 6 módulos auxiliares; delega todas las operaciones, implementa `check_compatibility()`, `doctor_checks()` y los hooks de comando. Se retiran `src/mailquery/backends/outlook.py` y `outlook_com.py`; no quedan referencias en el núcleo. Pendiente M09: entry point `mailquery.backends` en `pyproject.toml`. | `evidencia/M08.md`, `src/mailquery_plugins/outlook/backend.py` |
| RC-12 | `docs/prd/10-carpetas-y-cache.md` (`### 10.1`) | Avance: `src/mailquery_plugins/outlook/` contiene los 8 módulos finales (`__init__`, `backend`, `com_proxy`, `com_client`, `mailboxes`, `messages`, `body`, `attachments`); `src/mailquery/backends/outlook.py` y `outlook_com.py` ya no existen. Pendiente M09: empaquetar `mailquery_plugins`, declarar el entry point y añadir `src/mailquery_plugins` a `[tool.coverage.run].source`. | `evidencia/M08.md` |
| RC-25 | `docs/prd/12.10-warnings.md` | Avance parcial: el plugin `outlook` emite `W_STORE_EXCLUDED` por `PluginContext.emit_warning` (una vez por perfil, al clasificar stores) y los warnings de mensaje por `BodyRow.warnings` (`W_BODY_NOT_LOCAL`, `W_BODY_UNREADABLE`, `W_ATTACHMENTS_UNAVAILABLE`, etc.); `warnings.group_warnings` agrupa `W_STORE_EXCLUDED` genéricamente sin conocer el código. Pendiente M09: conectar el sink de `emit_warning` con `warnings` de la operación. | `evidencia/M08.md` (caso `.04`), `src/mailquery_plugins/outlook/mailboxes.py` |
| RC-30 | `docs/prd/15-2-stores-windows.md` (`### 15.7`) | Avance parcial: los stores excluidos se exponen como `AccountRow.excluded_reason` (`network_path`, `shared_mailbox`, `public_folders`, `online_mode`, `unsupported_account_type`, `unavailable`) y como aviso `W_STORE_EXCLUDED` con detalle `<etiqueta> at <ruta> is excluded: <reason>` (sin ` at <ruta>` si no hay ruta); `excluded_stores()` y `ExcludedStoreError` ya no existen en el plugin. Pendiente M09/M11: consumir `excluded_reason` para omitir la cuenta declarada sin duplicar el aviso y resolver por `uid` con prefijo `outlook:`. | `evidencia/M08.md` (casos `.04`–`.05`) |

## Notas de integración para M09 y M15a

**Tabla: Propuestas de coordinación entre hitos**

| Tema | Propuesta | Hitos afectados |
|---|---|---|
| Entry point y constructor | Registrar `outlook = mailquery_plugins.outlook:OutlookBackend` (clase reexportada en `__init__.py`) en `[project.entry-points."mailquery.backends"]`. El registro invoca `OutlookBackend(context)` posicional; los seams (`outlook_app`, `registry`, `security_center`, `pywin32`, `gen_path`, `tmp_root`, `watchdog`) son solo para tests. | M09 |
| Sink de `emit_warning` | Construir `PluginContext(emit_warning=...)` para cada plugin de modo que el aviso se renderice `"<code>: <detail>"` y se añada a la lista `warnings` de la operación; `outlook` emite `W_STORE_EXCLUDED` al clasificar el perfil (primera llamada a `accounts()` o `mailboxes()`). Evitar un segundo `W_STORE_EXCLUDED` al omitir cuentas declaradas con `excluded_reason`. | M09, M11 |
| Límite de `check_compatibility()` | En hosts no Windows el registro mapea `PluginError(OS_INCOMPATIBLE, plugin_code="E_OUTLOOK_UNSUPPORTED_OS")` a `E_PLUGIN_INCOMPATIBLE` (exit 3) antes de instanciar; en Windows sin pywin32 usa `E_OUTLOOK_PYWIN32_MISSING`. No requiere cambios en el registro. | M09, M11 |
| Cobertura | Añadir `src/mailquery_plugins` a `[tool.coverage.run].source` y medir `src/mailquery_plugins/outlook/backend.py` con `tests/test_outlook_plugin.py` (la cobertura queda diferida a M09 según el brief). | M09 |
| Migración de `tests/test_outlook.py` | Sustituir `get_backend(platform="win32", ...)` por `OutlookBackend(PluginContext(...), **seams)`; retirar aserciones de `excluded_stores()`, `ExcludedStoreError` (ahora `find_message` devuelve `None` para stores excluidos), `bind_home`, `tmp_root/staging` y `labels_available`; los avisos `W_STORE_EXCLUDED` ya los emite el plugin al clasificar el perfil. | M15a |
| Fallo preexistente de frontera | `tests/test_store.py::PluginImportBoundaryTests` falla desde `a3179ea` porque `com_client.py` (M07) importa `win32com`, `pythoncom` y `pywintypes`, y el test solo admite stdlib. AC-180 solo restringe los imports de `mailquery` fuera de `mailquery.plugins`. Propuesta: ampliar la lista permitida con los módulos de `pywin32` o limitar la comprobación a raíces `mailquery*` ajenas a `mailquery.plugins`. Archivo fuera del alcance de M08 (`tests/test_store.py` y `com_client.py`). | M07/M09/M16 |
