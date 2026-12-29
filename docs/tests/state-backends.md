# Estado, store, backends y uid

UT-BE-01 (selección del backend por SO) está retirado: lo sustituyen `UT-PL-08` en [plugins.md](plugins.md) y `UT-PL-03`/`UT-CLI-28`; consta en [retired.md](retired.md).

#### UT-BE-02 — Imports

Requisitos: RNF-02, ADR-14 · Archivo: `tests/test_backends.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Fuera de `win32`, tras importar todos los módulos, `win32com` no está en `sys.modules`. |
| .02 | P | Solo `outlook_com.py` importa `win32com`/`pythoncom` (AST). |
| .03 | N | Ningún otro import fuera de la stdlib. |
| .04 | N | Nadie invoca `osascript` ni AppleScript. |
| .05 | N | `search.py` y `config.py` no contienen SQL ni COM ni importan `store`, `emlx` o `accounts`. |

#### UT-BE-03 — Interfaz

Requisitos: RF-36 · Archivo: `tests/test_backends.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `MailBackend` declara exactamente las operaciones de la interfaz de backend. |
| .02 | N | Una subclase incompleta no se instancia. |

#### UT-BE-04 — Contrato de backend

Requisitos: RF-11, RF-12 · Archivo: `tests/test_backends.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | B | `query(since=…)` incluye el segundo exacto. |
| .02 | B | `query(until=…)` excluye el segundo exacto. |
| .03 | P | `query(unread=True)`. |
| .04 | P | `resolve_mailbox` por `INBOX`, nombre, path y URL; path o URL exactos ganan a un nombre; con dos carpetas del mismo nombre, la primera de `mailboxes`. |
| .05 | N | `resolve_mailbox` inexistente ⇒ `None`. |

#### UT-BE-05 — `conversation_id` en Apple Mail

Requisitos: RF-68, AC-82, AC-84 · Archivo: `tests/test_backends.py`

**Tabla: Casos de UT-BE-05**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `query()` y `find_message()` devuelven `conversation_id` en decimal para enteros positivos (`918273645` ⇒ `"918273645"`) y negativos `< -1` (`-6123456789012345678` ⇒ `"-6123456789012345678"`). |
| .02 | B | `NULL`, `0` y `-1` en `messages.conversation_id` dan `None` en `query()` y `find_message()`. |
| .03 | N | Un `Envelope Index` cuya tabla `messages` no tiene la columna `conversation_id` abre sin `E_SCHEMA_UNSUPPORTED` y devuelve `conversation_id: null` en `query()` y `find_message()`. |

#### UT-BE-06 — Frontera arquitectónica del núcleo y los plugins (AST)

Requisitos: RF-112, RF-113, AC-179, AC-180, AC-191, AC-196 · Archivo: `tests/test_architecture.py`

**Tabla: Casos de UT-BE-06**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | El núcleo (`src/mailquery`) no importa `mailquery_plugins` (AST). |
| .02 | N | Los plugins (`src/mailquery_plugins`) solo importan `mailquery.plugins`, nunca otros módulos internos de `mailquery`. |
| .03 | N | `sys.platform`/`platform.system` solo aparecen en `_platform.py`, `init_wizard.py` y `_version_line` de `cli.py`. |
| .04 | N | Sin constantes ni comparaciones de control por nombre de cliente en `src/mailquery`. |
| .05 | N | `telemetry.py` y `telemetry_hooks.py` no importan `mailquery_plugins`, no consultan la plataforma ni nombran clientes; `telemetry_hooks.py` no importa módulos `mailquery` en nivel superior (frontera perezosa, AST). |
| .06 | P | `__version__` sigue en `3.0.0a9`; `telemetry.py` y `telemetry_hooks.py` cumplen ≤ 800 líneas, ≤ 120 columnas y anidamiento ≤ 4. |

#### UT-ST-01 — Lock

Requisitos: RF-20 · Archivo: `tests/test_state.py`

Los 7 tests de `RunLockTest`, en los 3 SO; `_lock_fd`/`_unlock_fd` delegan en `_platform.lock_fd`/`unlock_fd` y el modo `0600`/`0700` se aplica vía `_platform`.

**Tabla: Casos de UT-ST-01**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `test_lock_path_and_modes`. |
| .02 | N | `test_second_acquisition_raises_e_locked`. |
| .03 | P | `test_lock_can_be_taken_again_after_release`. |
| .04 | P | `test_context_manager_releases_on_exit`. |
| .05 | P | `test_context_manager_releases_on_exception`. |
| .06 | P | `test_acquire_is_idempotent_per_instance`. |
| .07 | N | `test_release_without_acquire_is_safe`. |

#### UT-ST-02 — Validación de `state.json` en macOS

Requisitos: AC-06 · Archivo: `tests/test_state.py`

Casos con `schema: 3`; el hint de `E_STATE_CORRUPT` indica renombrar o eliminar `~/.mailquery/state.json`.

**Tabla: Casos de UT-ST-02**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Un cursor de driver con forma inválida (no objeto) ⇒ `E_STATE_CORRUPT`. |
| .02 | N | `last_date_received` negativo en un cursor ⇒ `E_STATE_CORRUPT`. |
| .06 | P | Cursor ausente o `null` ⇒ valores por defecto. |

#### UT-ST-04 — `E_STATE_CORRUPT`

Requisitos: AC-06 · Archivo: `tests/test_state.py`

**Tabla: Casos de UT-ST-04**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Hint: renombrar o eliminar `~/.mailquery/state.json`; la siguiente corrida es una primera corrida que emite la ventana. |

#### UT-ST-05 — Escritura del estado

Requisitos: RF-21 · Archivo: `tests/test_state.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `ENOSPC` ⇒ `E_INTERNAL`, exit 1, cursor previo intacto. |
| .02 | N | `EACCES` ⇒ `E_PERMISSION`, cursor previo intacto. |

#### UT-ST-07 — Validación schema 3 y conservación de drivers

Requisitos: AC-06 · Archivo: `tests/test_state.py`

**Tabla: Casos de UT-ST-07**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `cursor.last_uid` que no es un uid prefijado del mismo driver que la clave del cursor, o con formato inválido, o > 1024 ⇒ `E_STATE_CORRUPT`. |
| .02 | N | Un elemento de `emitted_uids` que no es un uid prefijado del mismo driver, o con formato inválido, o > 1024 ⇒ `E_STATE_CORRUPT`. |
| .03 | P | `cursor.last_uid` de un driver no instalado ya no es corrupto; los elementos de `emitted_uids` de drivers no instalados se conservan intactos (no se podan). |
| .04 | N | `schema` ausente, booleano o distinto de 3 ⇒ `E_STATE_CORRUPT`. |
| .05 | P | Un anillo de más de 1.000 uids se recorta a los últimos 1.000. |

#### UT-ST-08 — Reintento del lock

Requisitos: RF-89, AC-79 · Archivo: `tests/test_state.py`

El lock ocupado se consigue con otro `RunLock` sobre el mismo directorio; las pausas, con un `sleep` sustituido que las registra en milisegundos enteros.

**Tabla: Casos de UT-ST-08**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Lock libre: se toma en el primer intento y `sleep` no se llama. |
| .02 | N | Lock siempre ocupado y `LockConfig` por defecto: seis intentos, pausas de 150, 300, 600, 1200 y 2400 ms, y `E_LOCKED` con el `message` `another mailquery run is already in progress` y el `hint` `still held after 5 retries: <ruta>; retry later ([runtime.lock] in ~/.mailquery/config.toml sets the retries)`, comparados literalmente con la ruta del lock. |
| .03 | B | `retries = 3`, `initial_delay_ms = 1000`, `backoff_factor = 3`: pausas de 1000, 3000 y 5000 ms. |
| .04 | B | `retries = 3`, `initial_delay_ms = 100`, `backoff_factor = 1.5`: pausas de 100, 150 y 225 ms. |
| .05 | N | `retries = 0`, y también sin `retry`: un solo intento, sin pausa, y `E_LOCKED` con el `hint` `wait for the running invocation to finish and retry (the harness should only retry exit code 5)`. |
| .06 | P | Lock ocupado que se libera durante la segunda pausa: `acquire` lo toma en el siguiente intento y no hay más pausas. |
| .07 | N | El archivo del lock no se puede abrir: `E_PERMISSION` y `sleep` no se llama. |
| .08 | N | `sleep` lanza `KeyboardInterrupt`: se propaga, el lock no queda tomado y, al liberarlo su dueño, otro `RunLock` lo toma. |
| .09 | B | Pausas truncadas: `initial_delay_ms = 10` y `backoff_factor = 1.25` dan 10, 12 y 15 ms. |

#### UT-ST-09 — `state.json` schema 3 con cursores por driver

Requisitos: RF-115, AC-179, AC-185 · Archivo: `tests/test_state_v3.py`

**Tabla: Casos de UT-ST-09**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Sin `state.json`: `AppState()` con `schema: 3`, `cursors == {}`, `load_info` vacío y sin crear el home. |
| .02 | P | Escritura/lectura `schema: 3` con dos cursores por driver y forma exacta en disco (`cursors[<driver>]` con `last_date_received` entero, `last_uid`, `emitted_uids`, `lookback_seconds`, `updated_at`), `updated_at`/`last_run` raíz y modos `0600`/`0700`. |
| .03 | P | Una entrada de driver no declarado o no instalado se conserva intacta al cargar y guardar, sin error ni poda. |
| .04 | P | `record_new(..., drivers=[...])` avanza solo los drivers sanos (marca, `last_uid`, anillo, `lookback_seconds`, `updated_at`) y conserva intactos los demás; el estado previo no se muta. |
| .05 | P | Driver sano sin emisiones conserva marca y anillo; una primera corrida sin emisiones no crea cursor. |
| .06 | P | Agrupación por driver, orden `(date_received, driver, native_order_key)`, `last_uid` más reciente y `last_run.command`. |
| .07 | P | La marca solo avanza (fecha anterior no mueve; misma fecha con uid distinto avanza; mismo uid se deduplica). |
| .08 | P | Anillo de 1.000 por driver al registrar y recorte a los últimos 1.000 al cargar, independiente por driver. |
| .09 | N | `schema` 1, 2, 4, booleano, cadena o ausente ⇒ `E_STATE_CORRUPT` (exit 3) con hint `rename or delete ~/.mailquery/state.json`; sin migración `schema: 1`. |
| .10 | P | Claves opcionales/desconocidas y nulos toman valores por defecto. |
| .11 | N | Formas corruptas (JSON inválido, raíz no objeto, `last_run`/`cursors`/cursor mal tipados, fecha negativa/no entera, `lookback` no positivo, uid no prefijado/inválido/de otro driver, anillo no lista o con elemento inválido, clave de driver inválida, UTF-8 inválido) ⇒ `E_STATE_CORRUPT`; `PermissionError` ⇒ `E_PERMISSION` (exit 3) y otro `OSError` de lectura ⇒ `E_STATE_CORRUPT`. |
| .12 | N | Fallos de escritura (`ENOSPC` ⇒ `E_INTERNAL` exit 1, `EACCES`/`EPERM` ⇒ `E_PERMISSION` exit 3, otros errno se propagan, `mkstemp`/`os.replace`/`os.fsync`/`mkdir`), estado previo intacto, sin temporales, permisos delegados en `_platform`. |
| .13 | P | Lock (`StateLockTests`, 8 métodos): adquisición/liberación, modos `0600`/`0700`, `E_LOCKED` (exit 5), liberación en contexto y en excepción, pausas y hint de reintentos, éxito tras liberar el titular, `KeyboardInterrupt` que cierra el descriptor, `E_PERMISSION` y delegación en `_platform.lock_fd`/`unlock_fd`. |
| .14 | P | `logging_setup` (`LoggingPlatformTests`, 10 métodos): permisos vía `_platform.chmod_private_dir`/`chmod_private_file`, `close_logging`/`_close_handlers` restablecen `_current_run_id = "-"` y reabren con run id nuevo, errores al cerrar ignorados, formatos texto/JSON y cero `sys.platform`/`platform.system` en `uid.py`, `state.py` y `logging_setup.py`. |

#### UT-STO-01 — Copias temporales

Requisitos: RNF-05 · Archivo: `tests/test_store.py`

POSIX, con los originales en 0644.

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Copia del `Envelope Index` y de su WAL ⇒ 0600. |
| .02 | P | Copia de `Accounts4.sqlite` ⇒ 0600. |

#### UT-STO-02 — Store del plugin `apple_mail` y frontera de imports

Requisitos: RF-113, RNF-23, AC-180, AC-186 · Archivo: `tests/test_store.py`

**Tabla: Casos de UT-STO-02**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | AST: todo módulo bajo `src/mailquery_plugins/` importa solo stdlib, módulos hermanos o `mailquery.plugins` (sin otros módulos de `mailquery`). |
| .02 | N | Ningún módulo de `src/mailquery_plugins/` importa `mailquery.config`. |
| .03 | N | `run_query` reintenta una vez un Envelope Index bloqueado y, si persiste, lanza `PluginError(Reason.BUSY, plugin_code="E_APPLE_MAIL_STORE_BUSY")`. |
| .04 | N | `run_query` propaga los errores operativos de SQLite que no son bloqueo. |
| .05 | P | `run_query(..., first=True)` devuelve una sola fila. |
| .06 | P | `probe_envelope_index` detecta estrategia de copia (`copy_ro`) sin dejar temporales. |
| .07 | P | `probe_envelope_index` detecta estrategia viva (`live_ro`) cuando existe `-shm`. |
| .08 | N | `probe_envelope_index` sin Envelope Index lanza `PluginError(Reason.STORE_NOT_FOUND, plugin_code="E_APPLE_MAIL_STORE_NOT_FOUND")`. |

#### UT-EML-01 — Parseo `.emlx` del plugin `apple_mail`

Requisitos: RF-113, RF-118, RNF-23, AC-180, AC-187 · Archivo: `tests/test_emlx.py`

**Tabla: Casos de UT-EML-01**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Varias partes `text/html` ⇒ `body_text=""` y `body_html` unido con `\n`. |
| .02 | P | `In-Reply-To`/`References` ⇒ `reply_evidence=True`; `Authentication-Results` y `Reply-To` se exponen desplegados. |
| .03 | P | `parse_emlx_headers` lee el bloque de cabeceras sin cargar el cuerpo. |
| .04 | N | `parse_emlx_headers` de archivo ausente ⇒ `read=False`, cabeceras vacías. |
| .05 | N | `parse_emlx_headers` con línea de longitud inválida ⇒ `read=False`. |
| .06 | P | `parse_attachments` de adjunto en línea: índice, nombre, orden nativo y tamaño. |
| .07 | P | `attachment_stream` en línea entrega tantos bytes como el tamaño declarado. |
| .08 | P | `parse_attachments` de `.partial.emlx` con archivo externalizado verificable. |
| .09 | P | `attachment_stream` de `.partial.emlx` entrega el contenido externalizado. |
| .10 | N | Externalizado sin archivo verificable ⇒ `unsupported` en metadatos y en el stream. |
| .11 | N | Índice de adjunto inexistente ⇒ `AttachmentReadError` con `reason="not_local"`. |
| .12 | N | Base64 inválida ⇒ `corrupt` en metadatos y en el stream. |
| .13 | N | Archivo ausente ⇒ `EmlxAttachments(available=False, readable=False, items=())`. |
| .14 | N | S/MIME cifrado ⇒ `smime="encrypted"`, no legible y stream con `reason="unreadable"` (comportamiento heredado). |

#### UT-ACC-01 — Etiquetas de cuenta del plugin `apple_mail`

Requisitos: RF-113, RF-116, AC-180, AC-187 · Archivo: `tests/test_accounts.py`

**Tabla: Casos de UT-ACC-01**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Sin bases de datos o con base ilegible, `unavailable_warning()` empieza por `W_ACCOUNT_LABELS_UNAVAILABLE:` e incluye el motivo; el código de módulo coincide con `W_ACCOUNT_LABELS_UNAVAILABLE`. |
| .02 | P | Con etiquetas disponibles, `unavailable_warning()` devuelve `None`. |

#### UT-UID-01 — Formato y parseo

Requisitos: AC-05, RF-38 · Archivo: `tests/test_uid.py`

**Tabla: Casos de UT-UID-01**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `apple_mail:83143` ⇒ driver `apple_mail`, nativo `83143`; `outlook:ABC123` ⇒ driver `outlook`, nativo `ABC123`. |
| .02 | P | `native_id` acepta `[A-Za-z0-9._=-]`; el punto se acepta en posiciones interiores (`a.b`) pero se rechaza como primer carácter (`.a`) y la secuencia `..`; split en el primer `:` (`a:b:c` ⇒ nativo `b:c`, inválido por `:`). |
| .03 | N | Driver vacío, con mayúsculas, guion o > 64 ⇒ `E_USAGE` (el formato del uid es inválido); un driver válido pero no instalado ⇒ `E_DRIVER_UNKNOWN` (caso separado). |
| .04 | N | `native_id` con `/`, espacio, `:` o > 1024; punto inicial; `..`; cadena vacía ⇒ `E_USAGE`. |
| .06 | N | La validación de un uid inválido ocurre antes de crear el home, leer la config y abrir el store; no escribe estado ni caché. |
| .07 | P | Identificador estable de ruta: 32 hex en minúsculas = primeros 32 caracteres de `SHA-256(uid UTF-8)`; determinista entre plataformas. |

#### UT-UID-02 — uid prefijado en comandos

Requisitos: AC-05 · Archivo: `tests/test_uid.py`

**Tabla: Casos de UT-UID-02**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search`, `new` y `show` emiten `uid` string con el prefijo del driver; `new` emite `cursors.<driver>.previous/current` con marcas ISO-8601. |
| .02 | P | Orden de `search`/`show` por `(date_received DESC, driver ASC, native_order_key DESC)` y de `new` ASC; con Apple Mail el orden numérico no cambia respecto de 2.0.1. `native_order_key` se toma de la fila del backend, nunca del texto del uid. |
| .04 | N | `show` sin prefijo o malformado ⇒ `E_USAGE`; driver desconocido ⇒ `E_DRIVER_UNKNOWN`; ambos antes de crear el home, leer config o abrir el store, sin escribir estado ni caché. |
| .05 | N | `show` con prefijo de un driver instalado pero no declarado ⇒ `E_ACCOUNT_NOT_IN_SCOPE`; el parser del driver no declarado no se carga (`load_calls == 0`) y no se abre el backend; la validación con `parse_native_id` solo corre para drivers declarados en `[scope]`. |

#### UT-UID-03 — Apple Mail sin caché de ids nativos

Requisitos: RF-81, AC-63 · Archivo: `tests/test_uid.py`

**Tabla: Casos de UT-UID-03**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Con solo `apple_mail`, el uid sigue siendo `apple_mail:<n>` y, tras `search`, `new`, `show` y `attachment`, no existen `~/.mailquery/db/` ni `cache.db`. |

#### UT-UID-04 — Prefijo `<driver>:` obligatorio en uid

Requisitos: RF-112, RF-115, AC-179, AC-185 · Archivo: `tests/test_state_v3.py`

**Tabla: Casos de UT-UID-04**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `parse_uid`/`split_uid` sin prefijo (`83143`, `ABC123`, texto plano, vacío) ⇒ `E_USAGE` (exit 2) con hint `<driver>:<native_id>`; `split_uid` corta en el primer `:`. |
| .02 | N | `parse_uid`/`split_uid` con valores no string (`None`, entero, lista) ⇒ `E_USAGE`. |
| .03 | P | Cualquier `<driver>:<native_id>` válido se acepta (`driver` `[a-z0-9_]{1,64}`, nativo `[A-Za-z0-9._=-]{1,1024}` sin punto inicial ni `..`); `format_uid` reconstruye el uid canónico. |
| .04 | N | Un driver válido pero no instalado ⇒ `E_DRIVER_UNKNOWN` (exit 2). |
| .05 | N | Driver inválido o nativo inválido (`/`, espacio, `:`, `..`, > 1024, > 64) ⇒ `E_USAGE`. |
| .06 | P/N | `platform_native_driver` retirado de `uid.py` y de `__all__`; `is_valid_driver`, `is_valid_native_id`, `driver_unknown` y `stable_identifier`; ausencia de `apple_mail`, `outlook`, `native_driver` y `sys.platform` en `uid.py`. |

#### UT-UID-05 — Validación temprana de la parte nativa en `show`/`attachment`

Requisitos: RF-50, AC-05, AC-186, AC-189 · Archivo: `tests/test_uid.py`

**Tabla: Casos de UT-UID-05**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Con el driver declarado en `[scope]` y `parse_native_id` lanzando `PluginError(INVALID_UID/NOT_FOUND)` ⇒ `E_USAGE` (exit 2) con `invalid uid part '<native>': <detail>` y el hint del plugin, sin crear home, store ni caché. |
| .02 | N | Otro `PluginError` (p. ej. `BUSY`) o excepción arbitraria del parser ⇒ `E_PLUGIN_FAILED` (exit 3), sin crear home, store ni caché. |
