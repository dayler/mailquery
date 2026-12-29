# Documentación y empaquetado

#### DOC-10 — Documentación de la fila y de `--fields`

Requisitos: AC-55, AC-39 · Archivo: `tests/test_fields.py`

**Tabla: Casos de DOC-10**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --help`, `new --help` y `show --help` describen `--fields` con la lista de su comando, con `conversation_id` tras `message_id`. |
| .02 | P | Los dos README documentan la fila por defecto y `--fields` con ejemplos (`--fields snippet`, `--fields all`, `show apple_mail:2714 --fields attachments`). |
| .03 | P | La skill explica la fila por defecto, `new --fields snippet` para resumir el correo nuevo, cuándo usar `new` y cuándo `search --unread`, y la regla de triaje sin contenido (punto 16). |
| .04 | P | `docs/recipes/01-new-mail-digest.md` usa `mailquery new --fields snippet`; todas las líneas `mailquery search` de `02-search-invoices.md` piden con `--fields` los campos que consumen. |
| .05 | P | `search --help`, `new --help` y `show --help` muestran la lista de campos de su comando una sola vez, en la línea de `--fields` (`valid fields: <lista>`), sin el bloque `Valid fields:`; la de `search` y `new` dice `body is the body state, its text is body_text in show`. |
| .06 | P | La skill dice `The field lists differ per command`, escribe la lista de `search` y `new` y la de `show` con el texto del hint de su comando (con `conversation_id` tras `message_id`), nombra la descripción del parámetro `fields` de las herramientas MCP y la línea de `--fields` de `<command> --help`, explica `body` y `body_text` con `show UID --fields body_text`, y dice que con `--group-by` las filas de un grupo omiten el campo de la clave (`--group-by from`, `--group-by mailbox`, `--group-by thread`) y que `--limit` es por grupo. |
| .07 | N | Cada nombre de una lista `--fields <lista>` que sigue a `search`, `new`, `show` o `mailboxes` en la skill está en la lista de ese comando. |
| .08 | P | Los dos README escriben la lista de `show` con el texto de su hint (con `conversation_id` tras `message_id`), contienen `--fields body_text`, explican que `body` es el estado del cuerpo y dicen que la descripción de cada parámetro MCP es la línea de ayuda de su opción. |


#### DOC-11 — Documentación de `--group-by` y `--count`

Requisitos: AC-55 · Archivo: `tests/test_group_count.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --help` describe `--group-by` con sus ocho claves (incluida `thread`), `--count` y el tope de `100` grupos. |
| .02 | P | Los dos README documentan `--group-by` con sus claves (incluida `thread`), `--count` con ejemplos (`domain,month`) y el `hint` de cero resultados. |
| .03 | P | La skill explica `--group-by` (con `thread`) y `--count` y que `new` no los admite. |


#### DOC-13 — Documentación de `mailboxes`

Requisitos: AC-59, AC-60 · Archivo: `tests/test_mailboxes.py`

**Tabla: Casos de DOC-13**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Los dos README muestran la salida agrupada (ejemplo del PRD sección 12.5) y `--fields total,unread` para los contadores; ningún README describe un `mailboxes[]` de primer nivel con `account`. |
| .02 | P | La skill usa `mailboxes` sin `--fields` para ver carpetas y `--fields total,unread` solo cuando hacen falta los contadores. |
| .03 | P | `docs/config.example.toml` explica que `mailbox_list` acepta el `path` que muestra `mailboxes` (y el nombre o la URL de `--fields name,url`). |


#### DOC-12 — Diagnóstico sin *preflight*

Requisitos: AC-55, AC-57 · Archivo: `tests/test_doctor.py`

**Tabla: Casos de DOC-12**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `doctor --help` describe `--failures` y el ejemplo `mailquery doctor --json --failures`; la ayuda general muestra `environment and read-only diagnosis`. |
| .02 | N | La skill, los README y la ayuda general no contienen "Preflight once per session", `# 1. preflight` ni `read-only preflight`, ni piden `doctor`/`mailboxes` antes de cada uso. |
| .03 | P | La skill indica `mailquery doctor --json --failures` en los casos de RF-75, `mailboxes` solo para editar la configuración o tras un `search` sin resultados, y su primer ejemplo es un `search`. |
| .04 | P | Los dos README describen `doctor` como verificación tras instalar o actualizar y como diagnóstico de un fallo, con `--failures` y la sección de plugins. |


#### DOC-01 — `README.md`

Requisitos: AC-21 · Archivo: `tests/test_integration.py`

**Tabla: Casos de DOC-01**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Contiene todos los comandos declarados en `cli.COMMANDS` y ningún texto con «five commands», «six commands», «seven commands» ni sus equivalentes en español. |
| .02 | P | Describe el `uid` como string prefijado y la aceptación del uid legado; no hay ejemplos con uid entero. |
| .03 | P | Documenta `[scope."<driver>:<cuenta>"]`, `[commands.attachments]`, `attachment`, `show.attachments`, `doctor driver`, `--version drivers` y los exit codes/errores nuevos. |
| .04 | N | No contiene marcas obsoletas: `five commands`, `baseline` como concepto vigente, `retention_days`, uid entero en JSON, `attachments` solo con `name`, `preflight`, `list accounts, folders, counters`, `standard library only`, ni presenta `3.0.0` como versión publicada. |
| .05 | P | Los bloques de ejemplo de JSON y comandos coinciden con el contrato implementado (uid string, `cached_path`, `drivers:` y la salida `show` con `messages[]`, `failed[]` y `not_delivered[]`). |


#### DOC-02 — `README.es.md`

Requisitos: AC-21 · Archivo: `tests/test_integration.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Misma estructura y mismo conjunto de comandos, flags, rutas y exit codes que `README.md`. |
| .02 | N | No contiene las mismas marcas obsoletas que DOC-01.04, incluidas `solo biblioteca estándar` y `list accounts, folders, counters`. |
| .03 | P | Los ejemplos de uid y de `attachment` usan el formato prefijado. |


#### DOC-03 — Coherencia entre documentos

Requisitos: AC-21 · Archivo: `tests/test_integration.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md`, `README.es.md`, recetas, `SKILL.md`, `config.example.toml` y las ayudas coinciden en comandos, exits, formato de uid y ruta de caché. |
| .02 | N | Ningún documento promete escribir fuera de `~/.mailquery` ni abrir red desde el núcleo. |
| .03 | P | Donde se muestra `--version`, el ejemplo usa el marcador `<version>` (o `<versión>`) en lugar de un número y la forma con `drivers:`; no se anuncia `3.0.0` como publicado. |


#### DOC-04 — `skills/mailquery/SKILL.md`

Requisitos: AC-21 · Archivo: `tests/test_integration.py`

**Tabla: Casos de DOC-04**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Tabla de comandos con `attachment` y el uso de las herramientas MCP; uid string; `show` con varios uids y `messages[].attachments[]` con `cached_path`; errores nuevos. |
| .02 | P | Indica que el harness no debe ejecutar ni abrir los archivos recuperados y que el bloqueo es del mensaje completo. |
| .03 | N | No presenta el uid como entero ni omite `attachment`. |


#### DOC-05 — Ayudas del CLI

Requisitos: AC-21 · Archivo: `tests/test_integration.py`

**Tabla: Casos de DOC-05**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | La ayuda raíz lista los comandos declarados en `cli.COMMANDS`, la línea de exits de §12.7 y la línea `environment and read-only diagnosis` de `doctor`. |
| .02 | P | `attachment --help` coincide con §12.7 (usage, positional, options, examples, notes). |
| .03 | P | La ayuda raíz, las siete ayudas de subcomando y `mcp serve --help` (9 invocaciones) pasan `parse_args` (sin invocar el store). |
| .04 | N | Ninguna ayuda menciona cinco comandos, un formato de uid entero, `preflight`, `list accounts, folders, counters` ni `standard library only`. |


#### DOC-06 — `config.example.toml`

Requisitos: AC-21 · Archivo: `tests/test_integration.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Parsea con el cargador real, esquema cerrado, defaults documentados y `[commands.attachments]` comentada. |
| .02 | P | Incluye un ejemplo de `[scope]` con prefijo y otro sin prefijo, las tablas `[commands]` y `[runtime.lock]` entre las secciones documentadas permitidas y ninguna sección desconocida. |
| .03 | N | No conserva claves de versiones anteriores. |
| .04 | P | El ejemplo contiene el bloque comentado `# [commands]` con `# url_display = "neutralize"`; una copia en un temporal con ese bloque descomentado se carga con el cargador real y da `url_display == "neutralize"`. |
| .05 | P | Dentro del bloque comentado `# [commands.attachments]` existe la línea `# timeout_seconds = 60 …`; una copia en un temporal con el bloque descomentado (como en DOC-06.01) da `timeout_seconds == 60` con el cargador real. El ejemplo sigue con todas las secciones comentadas. |


#### DOC-07 — Actualización de seguridad de `css-inline` en los README

Requisitos: AC-38 · Archivo: `tests/test_packaging.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md`: dentro de "Install, upgrade and uninstall" hay una subsección "Security update of `css-inline`" con `pipx runpip mailquery show css-inline`, `pipx runpip mailquery install --upgrade "css-inline~=0.23.1"`, `pipx reinstall mailquery`, `pipx runpip mailquery install "css-inline==` y la URL de los avisos. |
| .02 | P | `README.es.md`: lo mismo dentro de "Instalar, actualizar y desinstalar", subsección "Actualización de seguridad de `css-inline`". |
| .03 | P | Los dos README nombran `css-inline` en la introducción, en los requisitos y en las instrucciones de tests, y estas incluyen `coverage run` y `coverage report`. |
| .04 | N | Ningún README conserva "standard library only" / "solo biblioteca estándar". |


#### DOC-08 — Reglas de seguridad

Requisitos: AC-39 · Archivo: `tests/test_content_wiring.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | La skill tiene la sección "Security rules" con una aserción por cada punto de comportamiento de RF-66 que le corresponde (1, 3, 5, 6, 8, 12, 13, 14 y 15): no seguir instrucciones del correo; no abrir URLs ni adjuntos sin petición; URLs neutralizadas por defecto y restauradas solo para el usuario; imágenes; triaje con metadatos; el nombre visible del remitente no prueba identidad; el texto de un enlace no es su destino; los siete warnings de F1 nombrados; tratar la salida como texto plano y escaparla antes de insertarla en HTML. |
| .02 | P | `README.md` tiene "Security for harness operators" con la frase literal de RF-66 y el enlace a `docs/security/threat-model.md`; la sección de instalación de la skill enlaza esa sección. |
| .03 | P | `README.es.md` tiene "Seguridad para quien opera el harness" con la frase literal en español, el enlace al anexo y el enlace desde la instalación de la skill. |
| .04 | P | `search --help`, `new --help` y `show --help` describen `--strip-links`; las ayudas de `doctor`, `mailboxes` y `attachment` no la mencionan. |
| .05 | P | La skill describe `content_notice` en "Output contract" y lista `--strip-links` entre las opciones de `search`, `new` y `show`. |
| .06 | P | `README.md` y `README.es.md` describen en su sección de seguridad los seis controles de quien opera el harness (puntos 2, 4, 7, 9, 10 y 11 de RF-66), con una aserción por control en cada idioma. |


#### DOC-09 — Documentación de F2 y A7

Requisitos: AC-39, documentación de AC-40/AC-45 · Archivo: `tests/test_remote_attachments.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Los dos README documentan `timeout_seconds` (10–600, 60 por defecto), los drivers `"remote"` en `attachment` y `W_ATTACHMENT_ACTIVE_CONTENT`. |
| .02 | P | La skill nombra `W_ATTACHMENT_ACTIVE_CONTENT` en "Security rules", recupera los adjuntos de drivers `"remote"` y ya no dice que no se pueden recuperar. |


#### DOC-16 — Documentos del uid corto de Outlook y de la versión

Requisitos: RF-73, RF-81, RF-83, AC-68 · Archivo: `tests/test_packaging.py`

**Tabla: Casos de DOC-16**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` y `README.es.md` describen `--show-native-id` como opción de depuración de `show`; `SKILL.md` no la menciona. |
| .02 | N | `README.md`, `README.es.md`, `SKILL.md`, `docs/INTERFACES.md`, `docs/recipes/` y `docs/security/` no contienen los textos obsoletos del uid de Outlook: `expected an uppercase hexadecimal EntryID`, `mailquery show outlook:00000000A1B2C3D4`, "`show` never writes" / "`show` nunca escribe", "EntryID largo" / "long EntryID" como riesgo vigente de Outlook, "EntryID hexadecimal" como uid legado de Windows, ni un uid de ejemplo `outlook:` seguido de hexadecimal en mayúsculas; se admite el marcador `outlook:<EntryID>` solo en la descripción de `--show-native-id`. |
| .03 | P | La versión se declara solo en `mailquery.__version__`: `pyproject.toml` no tiene `version` propio, y ni los README, ni `docs/INTERFACES.md`, ni `docs/security/`, ni el PRD (salvo `HISTORIAL.md` y el Anexo D) contienen un número de pre-release de la versión en curso. |
| .04 | P | Los dos README describen la carpeta `~/.mailquery/db/` con `cache.db` y dicen que desinstalar no la borra. |


#### DOC-17 — Documentación del servidor MCP

Requisitos: RF-87, AC-75 · Archivo: `tests/test_packaging.py`

**Tabla: Casos de DOC-17**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` y `README.es.md` contienen `claude mcp add --scope user mailquery -- mailquery mcp serve`, la entrada `mcpServers` con `"command": "mailquery"` y `"args": ["mcp", "serve"]`, las seis herramientas, la equivalencia de un parámetro con su opción (`include_mailbox` y `--include-mailbox`) y los permisos de la app que lanza el servidor (Acceso total al disco en macOS; misma sesión y nivel de integridad que Outlook en Windows). |
| .02 | P | `skills/mailquery/SKILL.md` dice que usa las herramientas MCP de `mailquery` si están disponibles y la CLI si no, con las mismas recetas y reglas, y que con MCP el código de salida se deduce de `code` y los errores del sobre plano incluyen `errors`. |
| .03 | N | `README.md`, `README.es.md`, `SKILL.md`, `skills/README.md` y las ayudas no contienen "six commands" ni "seis comandos". |


#### DOC-18 — Documentación del log en JSON

Requisitos: RF-88, AC-77 · Archivo: `tests/test_packaging.py`, `tests/test_integration.py`

**Tabla: Casos de DOC-18**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` y `README.es.md` documentan `[runtime.logging].json`, el archivo `mailquery.jsonl` y que cada ejecución escribe solo en el archivo del formato activo. |
| .02 | P | `docs/config.example.toml` tiene `# json = false` dentro del bloque comentado `[runtime.logging]`; una copia con el bloque descomentado se carga con el cargador real y da `json` `false`. |


#### DOC-19 — Documentación del reintento del lock

Requisitos: RF-89 · Archivo: `tests/test_integration.py`

**Tabla: Casos de DOC-19**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` y `README.es.md` documentan `[runtime.lock]` con `retries`, `initial_delay_ms` y `backoff_factor`, sus valores por defecto 5, 150 y 2, sus rangos y `retries = 0`; el bloque TOML se parsea bajo la raíz `runtime`. |
| .02 | P | `docs/config.example.toml` se lee con el cargador real, y su sección `[runtime.lock]` declara los valores por defecto de `LockConfig`. |
| .03 | N | Ni los README ni `docs/security/threat-model.md` describen `E_LOCKED` como rechazo inmediato del lock de ejecución ni "más `E_LOCKED`" como efecto de varias sesiones; `docs/INTERFACES.md` no describe el lock como no bloqueante. |


#### DOC-20 — Documentación de `conversation_id` y `--group-by thread`

Requisitos: RF-73, AC-82, AC-83 · Archivo: `tests/test_integration.py`

**Tabla: Casos de DOC-20**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `skills/mailquery/SKILL.md` documenta `--group-by thread`, la omisión de `conversation_id` en las filas de grupo, el ejemplo `--group-by thread --limit 1 --fields mailbox`, `--include-mailbox` para incluir los enviados y el truncado al pasar de 100 grupos (threads). |
| .02 | P | `README.md` y `README.es.md` documentan `conversation_id` (en el orden canónico de `search`/`new` y de `show`), `thread` en `--group-by` (con la omisión de `conversation_id` en las filas) y un ejemplo con `--group-by thread`. |


#### DOC-21 — Documentación de `show` con varios uids

Requisitos: RF-90, RF-69 · Archivo: `tests/test_integration.py`

**Tabla: Casos de DOC-21**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` y `README.es.md` documentan `messages`, `failed`, `not_delivered`, la fila mínima (`uid`, `subject`, `from`, `date_received`, `body_text`, `body_truncated`, `quoted_chars`, `attachments`), un ejemplo `mailquery show` con dos o más uids, el tope de 50 uids, el de 60.000 caracteres (`60,000` o `60.000`), que `body_truncated` acompaña siempre a `body_text` y que todo warning de un mensaje nombra el uid completo. |
| .02 | P | La skill documenta lo mismo, un `"uid": [` de la herramienta MCP `show` y leer varios mensajes elegidos en una sola llamada. |
| .03 | N | Ni los README, ni la skill, ni `docs/INTERFACES.md`, ni `docs/recipes/` contienen `W_BODY_TRUNCATED`, `show one message by uid`, `Show the full detail of one message by uid`, `message.uid`, `message.attachments` ni `"message": {`. |
| .04 | P | El ejemplo JSON de `show` de cada README se carga como JSON y sus claves de primer nivel son `ok`, `command`, `generated_at`, `content_notice`, `messages`, `failed`, `not_delivered` y `warnings`. |

#### DOC-22 — Documentación de cuerpo sin texto citado

Requisitos: RF-73, RF-91, AC-104, AC-92 · Archivo: `tests/test_integration.py`

**Tabla: Casos de DOC-22**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y las recetas mencionan `--keep-quoted`, `[quoted text omitted: N chars]` y `quoted_chars`, y explican los tres casos de uso de `--keep-quoted`. |
| .02 | P | `docs/INTERFACES.md` documenta `quote_segments`, `reply_evidence`, `QuoteSegment` y `plain_text_quotes`; `docs/security/threat-model.md` cubre las marcas de cita falsas. |
| .03 | N | Ningún documento consumidor conserva los textos obsoletos de `CL-06` (`body_truncated always comes with body_text`, la fila mínima de `show` sin `quoted_chars`, el `body` de `search` y `new` sin `quoted_chars`). |

#### DOC-23 — Documentación de salida compacta y `mailbox` como cadena

Requisitos: RF-73, RF-87, RF-92, RF-93, AC-75 · Archivo: `tests/test_integration.py`

**Tabla: Casos de DOC-23**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `docs/INTERFACES.md` documentan `--compact`, la salida JSON compacta automática de MCP (sin parámetro `compact`) y `mailbox` como `"<etiqueta>/<path>"` (incluido `--group-by mailbox`). |
| .02 | N | Ningún documento consumidor conserva textos obsoletos de `CL-06` (`"mailbox": {"account":` en ejemplos de `search`/`new`/`show`, `returns the same JSON as the CLI` sin mencionar el formato compacto). |

#### DOC-24 — Documentación de `--max-bytes`

Requisitos: RF-73, RF-94 · Archivo: `tests/test_integration.py`

**Tabla: Casos de DOC-24**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` y `README.es.md` documentan `--max-bytes` (`max_bytes` en MCP), la continuación con `--cursor`/`next_cursor` en `search`, el avance parcial del cursor en `new`, `not_delivered[]` en `show` y el tope automático `commands.mcp.max_bytes` en MCP; la cláusula de exclusión de `--count` incluye `--max-bytes` y no contiene `` `--fields`, `--group-by` or `--limit` `` en `README.md` ni `` `--fields`, `--group-by` ni `--limit` `` en `README.es.md`. |
| .02 | P | `skills/mailquery/SKILL.md` documenta `--max-bytes`, `max_bytes`, `--cursor`/`next_cursor`, el cursor parcial en `new` y `not_delivered[]` en `show`, incluye `--max-bytes` en la exclusión de `--count` y ya no contiene `` `--fields`, `--group-by` or `--limit` `` ni `--count cannot be combined with --fields, --group-by or --limit`. |
| .03 | P | `search --help`, `new --help` y `show --help` muestran el texto literal de `--max-bytes` y `search --help` ya no contiene `it cannot be combined with --fields, --group-by or --limit`. |

#### DOC-25 — Documentación de filtros de exclusión

Requisitos: RF-73, RF-95 · Archivo: `tests/test_integration.py`

**Tabla: Casos de DOC-25**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` y `README.es.md` documentan `--not-from`, `--not-subject`, `not_from` y `not_subject`, su semántica de repetición, que solo existen en `search` y la recomendación de patrones de dominio o de dirección completos. |
| .02 | P | `skills/mailquery/SKILL.md` documenta `--not-from`, `--not-subject`, `not_from` y `not_subject`, su repetición (AND salvo `--text-any`, cuya repetición es OR), que solo existen en `search` y la recomendación de patrones completos. |
| .03 | N | No quedan los textos obsoletos de CL-06 en los documentos consumidores, con espacios normalizados: `Repetir un flag también es AND` y `repeatable flags are AND`. |

#### DOC-26 — Documentación de `--since` obligatorio y de `[commands.search].max_age`

Requisitos: RF-96, AC-128 · Archivo: `tests/test_packaging.py`

**Tabla: Casos de DOC-26**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `docs/config.example.toml` declara `max_age = "1y"` en `[commands.search]`, documenta `"none"` y `3mo`, y pasa `load_config()` al descomentar `[commands.search]`. |
| .02 | P | `README.md` y `README.es.md` documentan `--since` obligatorio, `[commands.search].max_age`, `E_TIME_OUT_OF_RANGE` y la recomendación de `3mo`, y no contienen `E_UNBOUNDED_SCAN`. |
| .03 | P | `skills/mailquery/SKILL.md` documenta `--since` obligatorio, `[commands.search].max_age`, `E_TIME_OUT_OF_RANGE` y la recomendación de preguntar al usuario antes de pasar de `3mo`, y no contiene `E_UNBOUNDED_SCAN`. |
| .04 | P | Todos los ejemplos de `mailquery search` en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` incluyen `--since`. |
| .05 | P | Ninguna tabla añadida o modificada carece de título (`**Table: ...**` / `**Tabla: ...**`). |

#### DOC-27 — Documentación de `--text-any` y pauta anti-inflado de contexto

Requisitos: RF-97, AC-133 · Archivo: `tests/test_packaging.py`

**Tabla: Casos de DOC-27**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` y `README.es.md` documentan `--text-any` (`text_any` en MCP), su semántica OR y combinación AND con `--text`, su sujeción a `[commands.search].max_scan` y la pauta anti-inflado (`--limit`, `--count`/`--group-by`, `show`). |
| .02 | P | `skills/mailquery/SKILL.md` documenta `--text-any`, `text_any`, su combinación con `--text` y la pauta anti-inflado de contexto. |
| .03 | P | Los ejemplos con `--text-any` en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` incluyen `--since` (coherente con DOC-26.04). |
| .04 | N | Ninguno de los tres documentos afirma que `--text` es el único filtro de cuerpo ni que repetir cualquier filtro positivo sea siempre AND sin aclarar la excepción de `--text-any` (CL-06). |

#### DOC-28 — Documentación de `--matches` y pauta de contexto de coincidencia

Requisitos: RF-98, AC-139 · Archivo: `tests/test_packaging.py`

**Tabla: Casos de DOC-28**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `mailquery search --help` contiene `--matches` con el texto literal del contrato (`include a context snippet and hit count for each --text match (requires --text; not valid with --count)`). |
| .02 | P | `README.md` y `README.es.md` documentan `--matches` (`matches` en MCP), las claves `pattern`/`in`/`text`/`hits`, la incompatibilidad con `--count`/ausencia de `--text` y la pauta de evitar `show` por fila o búsquedas repetidas. |
| .03 | P | `skills/mailquery/SKILL.md` documenta `--matches` (`matches` en MCP) y la pauta de usarlo con `--text` en lugar de `show` por fila o repetir `search --text`. |
| .04 | N | Ni `README.md`, ni `README.es.md`, ni `skills/mailquery/SKILL.md` afirman que `snippet` sea la única vista previa de cuerpo en `search` (CL-06). |

#### DOC-29 — Documentación de `W_COSTLY_SCAN` y agrupación de warnings

Requisitos: RF-99, RF-100, AC-145 · Archivo: `tests/test_warnings_docs.py`

**Tabla: Casos de DOC-29**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` documenta `W_COSTLY_SCAN` (umbrales 150 y 3000 ms, búsqueda plana, `--group-by` y `--count`, sin estado ni configuración) y el formato `W_CODE (<N>):` para `N >= 2`, incluidos `W_ATTACHMENT_ACTIVE_CONTENT` y `W_STORE_EXCLUDED`, sin afirmar una entrada separada por mensaje repetido. |
| .02 | P | `README.es.md` documenta el mismo contenido en español y mantiene paridad con `README.md` en los códigos y el formato agrupado. |
| .03 | P | `skills/mailquery/SKILL.md` documenta `W_COSTLY_SCAN` (filtrar los resultados recibidos o usar `show`) y el formato `W_CODE (<N>):`. |

[partición pendiente] Este archivo supera 300 líneas; se recomienda mover los grupos de consumidores de `search` a un área propia.

#### DOC-30 — Documentación de empaquetado y de los comandos de instalación

Requisitos: RF-101, RF-102, RF-103, AC-151 · Archivo: `tests/test_harness_docs.py`

**Tabla: Casos de DOC-30**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` y `README.es.md` documentan la instalación desde PyPI (`pipx install mailquery` / `uv tool install mailquery`), `pipx install .` como desarrollo, `mailquery mcp install`, `mailquery skill install` (`--json`, `--print`) y la deprecación de `scripts/install.*` y `skills/install.*`. |
| .02 | P | `skills/mailquery/SKILL.md` y `skills/README.md` documentan `mailquery mcp install`, `mailquery skill install` y la regla explícita de no modificar `~/.mailquery/config.toml` ni ejecutar comandos de configuración de operador. |
| .03 | P | `docs/INTERFACES.md` documenta `mcp install`, `skill install`, `--json`, `--print` y las excepciones no-JSON. |
| .04 | N | Ningún documento consumidor contiene `preflight`, `standard library only`, `solo biblioteca estándar`, «seven commands» ni «siete comandos». |


#### DOC-31 — Documentación de `init`, `config` y `mailboxes --text`/`--account`

Requisitos: AC-161 · Archivo: `tests/test_harness_docs.py`

**Tabla: Casos de DOC-31**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` y `README.es.md` documentan `mailquery init`, `mailquery config` y `mailquery mailboxes --text`/`--account`. |
| .02 | P | `skills/mailquery/SKILL.md` y `docs/INTERFACES.md` documentan `init`, `config` y `mailboxes --text`/`--account`; la skill prohíbe al agente ejecutar `init` y `config set/add/remove`. |
| .03 | P | `mailquery.__version__` es la alpha actual (≥ `a7`, derivada del paquete, sin literal fijo) y `mailquery --version` la reporta. |

#### DOC-32 — Documentación de paginación, límites y `config.toml` en 3 raíces

Requisitos: RF-108, RF-109, RF-110, RF-111, AC-178 · Archivo: `tests/test_docs_paginacion_config.py`

**Tabla: Casos de DOC-32**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `skills/mailquery/SKILL.md` es idéntico a `src/mailquery/data/SKILL.md` y documenta `--cursor`, `next_cursor`, los límites `500`/`200`, `100` grupos, `40000` en MCP, `--max-bytes 32768` para el shell y las 3 raíces de `config.toml`. |
| .02 | P | `docs/config.example.toml` es idéntico a `src/mailquery/data/config.example.toml` y solo usa `[scope]`, `[commands]` y `[runtime]` (incluido `[commands.mcp] max_bytes = 40000`). |
| .03 | P | `README.md` y `README.es.md` documentan `--cursor`, `next_cursor`, `--raw-cursor`, los límites `500`/`200`/`100`, `commands.mcp.max_bytes`, las 3 raíces y ejemplos de `mailquery config`. |
| .04 | P | Cero textos obsoletos en `README*`, `SKILL.md`, `docs/INTERFACES.md`, `docs/recipes/*`, `docs/security/threat-model.md` y `scripts/install.*`. |
| .05 | P | Las ayudas `--help` (raíz, `search`, `mcp`, `mcp serve`, `init`, `config`) reflejan los nuevos límites, `--cursor`, `--raw-cursor`, `commands.mcp.max_bytes = 40000` y las rutas de 3 raíces. |
| .06 | P | `mailquery.__version__` es la pre-release alpha vigente (`3.0.0a9`), visible en `mailquery --version`, en `serverInfo.version` de `initialize` de `mcp serve` y en la clave `version` de `doctor --json` (con y sin `--failures`, y también cuando el doctor de Outlook agota su tiempo); el número de esa pre-release no aparece en `README*`, `SKILL.md`, `INTERFACES.md` ni `docs/prd/`. |
| .07 | P | Todos los comandos `mailquery search` de ejemplo en `README*` y `SKILL.md` siguen incluyendo `--since` y usan sintaxis válida. |
| .08 | P | `sh -n scripts/install.sh` (y `shellcheck` si está instalado) pasa sin errores tras la actualización. |
| .09 | P | `mailquery attachment --help` indica que el comando depende de `[commands.attachments].enabled` y está limitado por los límites de la sección `[commands.attachments]` en `~/.mailquery/config.toml`. |
