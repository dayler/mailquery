# Propuestas M05 — catálogo de pruebas, matriz, RC y notas para milestones consumidores

Documento de propuestas para el orquestador; no modifica documentos compartidos.

## 1. `docs/tests/state-backends.md`

**Tabla: Alta propuesta de UT-STO-02 (store del plugin `apple_mail`)**

| Bloque | Contenido propuesto |
|---|---|
| Título | `#### UT-STO-02 — Store del plugin apple_mail y frontera de imports` |
| Requisitos y archivo | `Requisitos: RF-113, RNF-23, AC-180, AC-186 · Archivo: tests/test_store.py` |
| `.01` | AST: todo módulo bajo `src/mailquery_plugins/` importa solo stdlib, módulos hermanos o `mailquery.plugins` (sin otros módulos de `mailquery`). |
| `.02` | Ningún módulo de `src/mailquery_plugins/` importa `mailquery.config`. |
| `.03` | `run_query` reintenta una vez un Envelope Index bloqueado y, si persiste, lanza `PluginError(Reason.BUSY, plugin_code="E_APPLE_MAIL_STORE_BUSY")`. |
| `.04` | `run_query` propaga los errores operativos de SQLite que no son bloqueo. |
| `.05` | `run_query(..., first=True)` devuelve una sola fila. |
| `.06` | `probe_envelope_index` detecta estrategia de copia (`copy_ro`) sin dejar temporales. |
| `.07` | `probe_envelope_index` detecta estrategia viva (`live_ro`) cuando existe `-shm`. |
| `.08` | `probe_envelope_index` sin Envelope Index lanza `PluginError(Reason.STORE_NOT_FOUND, plugin_code="E_APPLE_MAIL_STORE_NOT_FOUND")`. |

**Tabla: Alta propuesta de UT-EML-01 (parseo `.emlx` del plugin `apple_mail`)**

| Bloque | Contenido propuesto |
|---|---|
| Título | `#### UT-EML-01 — Parseo .emlx del plugin apple_mail` |
| Requisitos y archivo | `Requisitos: RF-113, RF-118, RNF-23, AC-180, AC-187 · Archivo: tests/test_emlx.py` |
| `.01` | Varias partes `text/html` ⇒ `body_text=""` y `body_html` unido con `\n`. |
| `.02` | `In-Reply-To`/`References` ⇒ `reply_evidence=True`; `Authentication-Results` y `Reply-To` se exponen desplegados. |
| `.03` | `parse_emlx_headers` lee el bloque de cabeceras sin cargar el cuerpo. |
| `.04` | `parse_emlx_headers` de archivo ausente ⇒ `read=False`, cabeceras vacías. |
| `.05` | `parse_emlx_headers` con línea de longitud inválida ⇒ `read=False`. |
| `.06` | `parse_attachments` de adjunto en línea: índice, nombre, orden nativo y tamaño. |
| `.07` | `attachment_stream` en línea entrega tantos bytes como el tamaño declarado. |
| `.08` | `parse_attachments` de `.partial.emlx` con archivo externalizado verificable. |
| `.09` | `attachment_stream` de `.partial.emlx` entrega el contenido externalizado. |
| `.10` | Externalizado sin archivo verificable ⇒ `unsupported` en metadatos y en el stream. |
| `.11` | Índice de adjunto inexistente ⇒ `AttachmentReadError` con `reason="not_local"`. |
| `.12` | Base64 inválida ⇒ `corrupt` en metadatos y en el stream. |
| `.13` | Archivo ausente ⇒ `EmlxAttachments(available=False, readable=False, items=())`. |
| `.14` | S/MIME cifrado ⇒ `smime="encrypted"`, no legible y stream con `reason="unreadable"` (comportamiento heredado). |

**Tabla: Alta propuesta de UT-ACC-01 (etiquetas de cuenta del plugin `apple_mail`)**

| Bloque | Contenido propuesto |
|---|---|
| Título | `#### UT-ACC-01 — Etiquetas de cuenta del plugin apple_mail` |
| Requisitos y archivo | `Requisitos: RF-113, RF-116, AC-180, AC-187 · Archivo: tests/test_accounts.py` |
| `.01` | Sin bases de datos o con base ilegible, `unavailable_warning()` empieza por `W_ACCOUNT_LABELS_UNAVAILABLE:` e incluye el motivo; el código de módulo coincide con `W_ACCOUNT_LABELS_UNAVAILABLE`. |
| `.02` | Con etiquetas disponibles, `unavailable_warning()` devuelve `None`. |

## 2. `docs/tests/TEST-CATALOG.md`

**Tabla: Filas propuestas en el catálogo de pruebas**

| Grupo | Nombre | Archivo(s) | Documento |
|---|---|---|---|
| UT-STO-02 | Store del plugin `apple_mail` y frontera de imports | `tests/test_store.py` | `state-backends.md` |
| UT-EML-01 | Parseo `.emlx` del plugin `apple_mail` | `tests/test_emlx.py` | `state-backends.md` |
| UT-ACC-01 | Etiquetas de cuenta del plugin `apple_mail` | `tests/test_accounts.py` | `state-backends.md` |

## 3. `docs/tests/acceptance-matrix.md`

**Tabla: Cambios propuestos en la matriz de aceptación**

| AC | Cambio propuesto |
|---|---|
| AC-180 | Anotar cobertura parcial de M05: `UT-STO-02.01–.02` (AST de frontera de imports y ausencia de `mailquery.config`), `UT-STO-02.03–.08`, `UT-EML-01.01–.14` y `UT-ACC-01.01–.02` (módulos base portados sin imports internos de `mailquery`); conservar `UT-BE-06` (M16) y los tests de `AppleMailBackend`/`OutlookBackend` de M06/M08 y de comandos de M11–M15 para el cierre. |
| AC-186 | Anotar cobertura parcial de M05 del mapeo de fallos de store/schema/permisos/bloqueo a `PluginError(reason, plugin_code)` (`UT-STO-02.03–.04`, `.08`); el sobre plano JSON y la gramática `driver [CODE|PLUGIN_CODE]` se cierran en M13/M14a. |
| AC-187 | Anotar cobertura parcial de M05: `W_EMLX_*`/`W_BODY_UNREADABLE` en `EmlxMessage.warnings` y helper `W_ACCOUNT_LABELS_UNAVAILABLE` en `accounts` (`UT-EML-01.01–.14`, `UT-ACC-01.01–.02`); la emisión por `BodyRow.warnings`/`PluginContext.emit_warning` se cierra en M06. |

## 4. `docs/changes/arquitectura-plugins-agnostica.md`

**Tabla: Avance parcial propuesto de RC-11, RC-12 y RC-25**

| RC | Propuesta |
|---|---|
| RC-11 | Anotar avance parcial en M05: los módulos base de `apple_mail` (`store`, `store_query`, `emlx`, `emlx_parse`, `accounts`) residen ya en `src/mailquery_plugins/apple_mail/` y consumen solo `mailquery.plugins` + stdlib; `AppleMailBackend` y la tabla de responsabilidades se cierran en M06/M16. |
| RC-12 | Anotar avance parcial en M05: existe `src/mailquery_plugins/__init__.py` y `src/mailquery_plugins/apple_mail/` con los cinco módulos base; los legados de `src/mailquery/` se retiran en M06 y el árbol de carpetas documentado se actualiza en M16. |
| RC-25 | Anotar avance parcial en M05: `W_EMLX_MISSING`, `W_EMLX_CORRUPT` y `W_BODY_UNREADABLE` se conservan en `EmlxMessage.warnings` para que M06 los traslade a `BodyRow.warnings`; `accounts` expone `W_ACCOUNT_LABELS_UNAVAILABLE` y `unavailable_warning()` para `PluginContext.emit_warning`. El catálogo genérico de warnings y su documentación se cierran en M06/M16. |

## 5. `TRAZABILIDAD.md`, `MASTER-PLAN.md` y `BITACORA.md`

- Marcar M05 como completado tras el merge de `feature/plugins-agnosticos-y-telemetria-m05` en la rama de lote 2 y registrar los commits `dc839e8`, `a32a974` y el commit de evidencia.
- Anotar que AC-180, AC-186 y AC-187 reciben cobertura parcial en M05 (`UT-STO-02`, `UT-EML-01`, `UT-ACC-01`) y se cierran en M06/M08 (backends), M11–M14a (comandos y sobre plano) y M16 (AST definitivo y documentos).
- Registrar que `tests/test_store.py`, `tests/test_emlx.py` y `tests/test_accounts.py` apuntan ya a `mailquery_plugins.apple_mail.*`; los módulos y tests legados de Apple Mail se retiran/migran en M06 y M15a.

## 6. Notas para el orquestador y milestones consumidores

- **Códigos de plugin elegidos para el store** (no venían fijados por el brief): `E_APPLE_MAIL_STORE_PERMISSION`, `E_APPLE_MAIL_STORE_BUSY`, `E_APPLE_MAIL_STORE_NOT_FOUND`, `E_APPLE_MAIL_SCHEMA_UNSUPPORTED`, `E_APPLE_MAIL_STORE_INTERNAL`. Si el orquestador prefiere otros nombres, el cambio está concentrado en `store_query.py` y en las aserciones de `tests/test_store.py`.
- **M06:** `apple_mail/__init__.py` no existe todavía (fuera del alcance de M05); los imports `mailquery_plugins.apple_mail.<módulo>` funcionan como paquete de namespace. `tests/mocks/__init__.py` sigue apuntando a los legados hasta M06. El contrato detallado de símbolos para el backend está en `work/M05-handoff.md`.
- **M06/M11/M12:** `emlx.parse_emlx` devuelve `body_html` (partes HTML unidas) y deja `body_text=""` cuando hay HTML; ya no emite `W_HTML_NO_TEXT`. El núcleo debe aplicar HTML→texto y `W_HTML_NO_TEXT`/`W_HIDDEN_CONTENT` a `body_html`; hasta que ese cableado exista (M11/M12/M13), los tests de backend de M06 deben validar el contrato de `BodyRow`/`EmlxMessage` y no la salida CLI de cuerpos HTML.
- **M09:** añadir `src/mailquery_plugins` a `[tool.coverage.run].source` en `pyproject.toml`; hasta entonces el comando `cov --include="src/mailquery_plugins/*"` devuelve `No data to report.`.
- **M15a:** los tests legados de adjuntos/cuerpos (`test_backends.py`, `test_body_sources.py`, `test_integration.py`, etc.) siguen importando `mailquery.emlx`/`mailquery.store`; se migran en M15a. `test_emlx.py` ya no prueba `mailquery.output.html_to_text` (lo cubre `tests/test_content.py`).
- **Comportamiento heredado conservado:** `attachment_stream` de S/MIME devuelve `reason="unreadable"` antes de comprobar `smime` (la rama `smime` queda inalcanzable desde el stream, igual que en el módulo legado); `AttachmentReadError` mantiene razones de cadena para el motor de adjuntos.
- No hay contradicciones bloqueantes en el ámbito de M05. La evidencia y las propuestas no contienen datos reales de correo ni variables de entorno privadas.
