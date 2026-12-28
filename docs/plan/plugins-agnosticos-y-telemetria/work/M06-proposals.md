# Propuestas M06 — `AppleMailBackend` como plugin

Documentos compartidos (solo los actualiza el orquestador). Base: `a3179ea`; commits de M06: `1db2684`, `5b9d49c` y el commit de documentación.

## Avance de RC-11 — Arquitectura, diagrama y responsabilidades de módulos

- **Documento:** `docs/changes/arquitectura-plugins-agnostica.md`, fila `RC-11` (`09-arquitectura.md`, `### 9.1 Vista de componentes`, `### 9.2 Responsabilidades de módulos`).
- **Propuesta:** anotar avance con M06. `AppleMailBackend` ya reside en `src/mailquery_plugins/apple_mail/backend.py` (795 líneas) con `src/mailquery_plugins/apple_mail/__init__.py` reexportándolo; ambos importan solo `mailquery.plugins`, stdlib y módulos hermanos de `mailquery_plugins.apple_mail`. Se retiraron de `src/mailquery/` los módulos `backends/apple_mail.py`, `store.py`, `emlx.py` y `accounts.py`, y `tests/mocks/__init__.py` apunta a los módulos del plugin.
- **Pendiente para la reconciliación:** actualizar el diagrama y la tabla de responsabilidades de `09-arquitectura.md` (no se toca aquí).

## Avance de RC-12 — Estructura de carpetas del repositorio

- **Documento:** `docs/changes/arquitectura-plugins-agnostica.md`, fila `RC-12` (`10-carpetas-y-cache.md`, `### 10.1 Repositorio`).
- **Propuesta:** anotar avance con M06. Bajo `src/mailquery_plugins/apple_mail/` existen ya `__init__.py`, `backend.py`, `store.py`, `store_query.py`, `emlx.py`, `emlx_parse.py` y `accounts.py`; `src/mailquery/` ya no contiene `store.py`, `emlx.py`, `accounts.py` ni `backends/apple_mail.py`.
- **Pendiente:** reflejar la estructura final en `10.1` durante la reconciliación (incluye `outlook` y lo que reste de `src/mailquery/`).

## Avance de RC-25 — Catálogo genérico del núcleo vs warnings extensibles de plugins

- **Documento:** `docs/changes/arquitectura-plugins-agnostica.md`, fila `RC-25` (`12.10-warnings.md`, `### 12.10 Catálogo de warnings`).
- **Propuesta:** anotar avance con M06. `apple_mail` emite `W_ACCOUNT_LABELS_UNAVAILABLE` únicamente vía `PluginContext.emit_warning(code, detail)` (una vez por instancia, con el motivo de `AccountLabels.unavailable_warning()`), sin `labels_available` ni `E_ACCOUNT_LABELS_UNAVAILABLE`. Los warnings de mensaje propios (`W_EMLX_MISSING`, `W_EMLX_CORRUPT`, `W_BODY_UNREADABLE`) viajan por `BodyRow.warnings` y nombran el uid completo `apple_mail:<uid>`. La agrupación genérica del núcleo reconoce el código con `warnings.warning_code()`.
- **Pendiente para la reconciliación:** documentar en `12.10` que el sumidero de `PluginContext.emit_warning` que alimenta `warnings[]` de la operación se cablea en el núcleo en los hitos de integración (en la base `a3179ea` `cli.py` aún construye `PluginContext` sin `emit_warning` y `search.py` todavía lee `labels_available`).

## Propuesta de catálogo de pruebas — `docs/tests/plugins.md`

- Retirar `[pendiente]` en `UT-PL-09` casos `.01`–`.05` y anotar que los cubre `tests/test_apple_mail_plugin.py` (27 tests: los casos de catálogo más frontera, retirada de legados, cuerpo/cabeceras, adjuntos, modelo común, `describe`/`doctor`, `PluginContext.tmp_dir`, `parse_native_id` y `tests/mocks`).
- El siguiente ID libre del prefijo `UT-PL` sigue siendo `UT-PL-11` (`UT-PL-10` es de M08); M06 no crea IDs nuevos.

## Corrección cruzada propuesta — `tests/test_store.py` (fuera del ámbito de M06)

- **Problema:** `PluginImportBoundaryTests.test_plugin_modules_import_only_public_plugin_api_and_stdlib` falla ya en `a3179ea` porque el AST recorre `src/mailquery_plugins/outlook/com_client.py` y marca sus imports perezosos de pywin32 (`win32com`, `pythoncom`, `pywintypes`, `win32com.client`). Son dependencias opcionales de terceros importadas dentro de funciones/try, no imports internos de `mailquery`.
- **Cambio mínimo sugerido (M05 o M08/orquestador):** en `tests/test_store.py::PluginImportBoundaryTests`, admitir dependencias opcionales de Windows (`win32com*`, `pythoncom`, `pywintypes`) o limitar la comprobación a imports de nivel de módulo (o excluir `com_client.py` de la regla de terceros manteniendo la de `mailquery`). Es el único fallo de la puerta de M06: con él, `run-test.py one tests/test_apple_mail_plugin.py tests/test_store.py tests/test_emlx.py tests/test_accounts.py` queda 148/148 en verde.
