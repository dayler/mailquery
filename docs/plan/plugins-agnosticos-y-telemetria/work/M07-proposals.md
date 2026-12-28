# Propuestas de M07 — documentos compartidos

M07 no modifica documentos compartidos; estas propuestas son para el orquestador / los hitos consumidores.

## Avance parcial de unidades de cambio

**Tabla: Propuestas de avance de RC-11, RC-12 y RC-30**

| Unidad | Documento destino | Propuesta | Evidencia |
|---|---|---|---|
| RC-11 | `docs/prd/09-arquitectura.md` (`### 9.1`, `### 9.2`) | Avance parcial: existen ya los 6 módulos auxiliares del plugin `outlook` bajo `src/mailquery_plugins/outlook/` (COM: `com_proxy`, `com_client`; auxiliares: `mailboxes`, `messages`, `body`, `attachments`), sin imports internos de `mailquery` fuera de `mailquery.plugins`. La clase `OutlookBackend` y su registro de entry point llegan en M08/M09. | `evidencia/M07.md` |
| RC-12 | `docs/prd/10-carpetas-y-cache.md` (`### 10.1`) | Avance parcial: `src/mailquery_plugins/outlook/` contiene `com_proxy.py` y `com_client.py` (división del proxy COM), además de `mailboxes.py`, `messages.py`, `body.py` y `attachments.py`; `__init__.py` y `backend.py` quedan para M08 y la retirada de `backends/outlook*.py` para M13. | `evidencia/M07.md` |
| RC-30 | `docs/prd/15-2-stores-windows.md` (`### 15.7`) | Avance parcial: los stores excluidos se exponen como `AccountRow.excluded_reason` y el plugin emite `W_STORE_EXCLUDED` por `PluginContext.emit_warning` al clasificar el perfil (una vez por instancia), con detalle `<etiqueta> at <ruta> is excluded: <reason>`; ya no existe `excluded_stores()`. Pendiente en M09: cómo consume `config` ese `excluded_reason` sin duplicar el aviso. | `src/mailquery_plugins/outlook/mailboxes.py` |

## Notas de integración para M09/M11/M15a

**Tabla: Propuestas de coordinación entre hitos**

| Tema | Propuesta | Hitos afectados |
|---|---|---|
| Emisión de `W_STORE_EXCLUDED` | El plugin emite el aviso de cada store excluido al construir el perfil (lo que ocurre en `accounts()` o `mailboxes()`). M09 debería omitir la cuenta declarada con `excluded_reason` reutilizando/supeditando ese aviso en vez de fabricar un segundo `W_STORE_EXCLUDED` distinto (sin ruta), para no producir una agrupación `W_STORE_EXCLUDED (2)` con dos textos del mismo store. | M09, M11 |
| `body_html` y citas | El plugin devuelve `BodyRow.body_html` crudo (sin convertir) y `body_text=""` para items HTML; `reply_evidence` va calculado. M11 debe aplicar HTML→texto, `W_HTML_NO_TEXT`, `W_HIDDEN_CONTENT` y el corte de citas a cualquier plugin, incluido `outlook`. | M11 |
| `dedupe_key` | `outlook` devuelve `dedupe_key` entero (`None` si el Message-ID falta o está vacío) y `duplicate_counts` indexado por ese entero; el núcleo debe tratar `None` como mensaje único (equivalente semántico del antiguo `0`). | M11 |
| `message_class` fuera del contrato | `show`/`load_headers` recuperan S/MIME con `MessagesService.message_class_of(row)` (clase recordada por EntryID); `unreadable_attachments` usa lo mismo y, si no la conoce, se comporta como no S/MIME (emite `W_ATTACHMENTS_UNAVAILABLE` si `has_attachments`). | M08, M11, M15a |
| `NOT_FOUND_HINT` sin `excluded_stores` | El hint de uuid no encontrado ya no menciona `excluded_stores` (`mailboxes` ya no tiene ese campo). Si el PRD/catálogo cita el texto anterior, actualizarlo en la conciliación. | M16 |
| Códigos propios de error | Se usan `E_OUTLOOK_PYWIN32_MISSING` (dependencia) y `E_OUTLOOK_COM_UNAVAILABLE` (cliente no corriendo y fallo COM inesperado); `CLIENT_UNSUPPORTED`, `BUSY`, `PERMISSION`, `TIMEOUT`, `UNREADABLE`, `CORRUPT`, `SMIME`, `NOT_FOUND`, `UNSUPPORTED`, `NOT_DOWNLOADED` van sin `plugin_code` adicional. | M08, M15a |
| `ExcludedStoreError` retirado | Un uid de un store excluido ya no lanza `ExcludedStoreError`: `find_message` devuelve `None` y las operaciones de adjuntos lanzan `Reason.NOT_FOUND`. Ajustar las aserciones legadas de `E_ACCOUNT_NOT_IN_SCOPE` por uid en M15a. | M15a |
| Staging de adjuntos | El staging pasa a `context.tmp_dir/staging/outlook-*` (propiedad del plugin), no a `<home>/tmp/staging` del núcleo; los tests legados que inspeccionan `tmp_root/staging` deben adaptarse. | M08, M15a |
