# Propuestas M06 — `AppleMailBackend` como plugin

Documentos compartidos (solo los actualiza el orquestador). Base: `a3179ea`; commits de M06: `1db2684`, `5b9d49c`, `640dccd`, `aec5de4` y el commit posterior de documentación.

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

## Corrección cruzada — `tests/test_store.py::PluginImportBoundaryTests` (APLICADA con ampliación autorizada)

- **Estado:** aplicada en `aec5de4` tras autorización del orquestador (ámbito ampliado solo a la clase `PluginImportBoundaryTests`).
- **Causa raíz:** el test era más estricto que AC-180 (L334) y RF-113 (L87): la frontera prohíbe imports de `mailquery` fuera de `mailquery.plugins`, no dependencias opcionales de terceros. El AST marcaba los imports perezosos de pywin32 en `src/mailquery_plugins/outlook/com_client.py` (`win32com`, `pythoncom`, `pywintypes`, `win32com.client`), que son legítimos.
- **Cambio:** se mantiene intacta la comprobación de `mailquery`; se admiten como raíces opcionales `win32com`, `pythoncom` y `pywintypes`; docstring de clase y método renombrado a `test_plugin_modules_import_only_public_plugin_api` para describir AC-180/RF-113. `tests/test_store.py`: 835 → 843 líneas (≤1.050), sin violaciones de línea ni anidamiento.
- **Resultado:** `test_store.py` 52/52 OK; puerta combinada de M06 148/148 OK; `verify-milestone.py` PASS. No se propone nada más para `outlook/` ni `src/mailquery_plugins/outlook/`.
