# Multi-driver y errores de plugin

#### UT-ERR-01 — Mapeo `reason`→`code`/exit

Requisitos: AC-16 · Archivo: `tests/test_plugins.py`

**Tabla: Casos de UT-ERR-01**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Tabla completa en operación de adjuntos: `invalid_uid`/`not_found` ⇒ `E_USAGE` (2); `not_local`/`not_downloaded`/`unsupported`/`network` ⇒ `E_ATTACHMENT_UNAVAILABLE` (3); `corrupt`/`smime`/`unreadable` ⇒ `E_ATTACHMENT_UNREADABLE` (3); `permission`/`auth` ⇒ `E_PERMISSION` (3); `busy` ⇒ `E_CLIENT_BUSY` (5); `timeout` ⇒ `E_CLIENT_TIMEOUT` (3). |
| .02 | P | Tabla completa en el resto de operaciones: `invalid_uid`/`not_found` ⇒ `E_USAGE`; el resto de motivos de adjunto ⇒ `E_PLUGIN_FAILED`; `permission`/`auth`, `busy`, `timeout` conservan su código. |
| .03 | N | `reason` desconocido (p. ej. `com_call_failed`), vacío o no string ⇒ `E_PLUGIN_FAILED` (3), nunca `E_INTERNAL`; el `MailqueryError` mapeado conserva `plugin_code E_OUTLOOK_COM_UNAVAILABLE`, `hint` no vacío y HRESULT en el mensaje, y el log `event=error code=E_PLUGIN_FAILED` lleva el `log_message` saneado sin traceback (solo `E_INTERNAL` lo lleva). |
| .04 | N | El plugin intenta fijar `code`/`exit` (p. ej. atributo extra o excepción con código propio) ⇒ se ignora; el código pertenece siempre al conjunto cerrado del núcleo. |
| .05 | P | El objeto `error` es `{code, message, hint}` y `command` y `generated_at` siguen el contrato de salida (§12.5). |


#### UT-ERR-02 — Saneado, límites y plantillas

Requisitos: AC-16/AC-19 · Archivo: `tests/test_plugins.py`

**Tabla: Casos de UT-ERR-02**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `hint` de 301 bytes, `detail` de 201 y `log_message` de 201 se truncan a ≤ 300/200/200 bytes sin partir un carácter. |
| .02 | N | Controles (`\x00`, `\r`, `\n`, ANSI, `\u202e`) en `hint`/`detail`/`log_message` se eliminan. |
| .03 | P | El `message` usa la plantilla del motivo y añade el `detail` saneado después de `: `; table-driven con las plantillas de §12.6 (`not available in the local store`, `could not be retrieved from its origin`, `cannot be recovered by driver '<driver>'`, `is corrupt or unreadable`, `is S/MIME protected and cannot be extracted`, `cannot be read: permission denied`, `is temporarily unavailable`, `did not respond within the timeout`) y sus motivos (`not_local`, `not_downloaded`, `unsupported`, `network`, `corrupt`, `unreadable`, `smime`, `permission`, `busy`, `timeout`). |
| .04 | P | El log registra el `log_message` saneado y nunca el `hint` ni el `detail`. |
| .05 | N | `hint`/`detail` con uid, nombre de archivo, ruta, cuenta o término **nunca** llegan al log; el `log_message` se sanea (controles, ≤ 200 bytes). La obligación de que el plugin no incluya PII en `log_message` se prueba en el doble, no como saneado del núcleo. |
| .06 | P | Los `hint` de §12.6 se respetan: `E_DRIVER_UNKNOWN` lista los drivers instalados e indica `pipx inject mailquery <paquete>`; `E_PLUGIN_FAILED` sugiere `run "mailquery doctor"`; el hint de un motivo de adjunto es el del motivo. |


#### UT-ERR-03 — Fallos no mapeados

Requisitos: AC-16 · Archivo: `tests/test_multidriver.py`, `tests/test_plugins.py`

**Tabla: Casos de UT-ERR-03**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Excepción no mapeada en una operación ⇒ `E_PLUGIN_FAILED` (3), sin traceback de plugin en el JSON. |
| .02 | N | Tipos de retorno inválidos (fila no dict, `native_id` no string, lista de adjuntos mal formada) ⇒ `E_PLUGIN_FAILED`. |
| .03 | P | Un fallo inesperado del núcleo (no del plugin) sigue siendo `E_INTERNAL` (exit 1), sin cambio. |
| .04 | N | El comando falla sin resultados parciales y cierra los drivers abiertos. |


#### UT-ERR-04 — Timeout de metadatos

Requisitos: AC-17, RNF-21 · Archivo: `tests/test_multidriver.py`, `tests/test_plugins.py`

**Tabla: Casos de UT-ERR-04**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Una operación de metadatos de plugin que supera 30 s (plazo inyectado) ⇒ `E_CLIENT_TIMEOUT` (3), sin reintento automático. |
| .02 | N | El timeout no deja resultados parciales ni estado escrito. |
| .03 | P | Una operación por debajo del plazo no se interrumpe. |
| .04 | N | Una operación de metadatos del backend nativo también está envuelta: con plazo inyectado superado ⇒ `E_CLIENT_TIMEOUT` (3), sin tocar el watchdog COM de Outlook. |
| .05 | N | El timeout de una operación durante el merge cierra los drivers abiertos y no emite `messages[]` parcial. |

#### UT-ERR-05 — Catálogo extensible de razones y códigos de plugin

Requisitos: RF-116, AC-186 · Archivo: `tests/test_plugins_v1.py`

**Tabla: Casos de UT-ERR-05**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `Reason` tiene 19 miembros; `OS_INCOMPATIBLE` ⇒ `E_PLUGIN_INCOMPATIBLE` (3), `CLIENT_NOT_RUNNING` ⇒ `E_CLIENT_NOT_RUNNING` (6), `CLIENT_UNSUPPORTED` ⇒ `E_CLIENT_UNSUPPORTED` (3), `DEPENDENCY_MISSING` ⇒ `E_DEPENDENCY_MISSING` (3), `STORE_NOT_FOUND` ⇒ `E_STORE_NOT_FOUND` (3), `SCHEMA_UNSUPPORTED` ⇒ `E_SCHEMA_UNSUPPORTED` (3), en contexto genérico y de adjuntos. |
| .02 | P | `BUSY` ⇒ `E_CLIENT_BUSY` (exit 5); `CLIENT_NOT_RUNNING` ⇒ `E_CLIENT_NOT_RUNNING` (exit 6) con `plugin_code` válido propagado; la línea plana es `driver [E_CLIENT_NOT_RUNNING\|<PLUGIN_CODE>]: ...`. |
| .03 | P/N | `PluginError.plugin_code` válido (1–64, `[A-Z0-9_]`) se conserva y propaga al error mapeado; valores inválidos (vacío, minúsculas, guion, espacio, símbolo, 65 caracteres, no string) se descartan y la línea omite `\|`; motivo desconocido con `plugin_code` válido ⇒ `E_PLUGIN_FAILED` con el código de plugin. |
| .04 | P | Hints por defecto de las 6 razones nuevas; saneado y truncado de `hint`/`detail`/`log_message`; `sanitize_error_field` con no strings, controles C0/C1/bidi, UTF-8 multibyte y sustitutos sueltos. |
| .05 | P | `map_plugin_error` directo conserva el contexto de adjuntos, el `hint`/`detail` del plugin y `plugin_code`; motivo desconocido ⇒ `E_PLUGIN_FAILED` (nunca `E_INTERNAL`). |
| .06 | P/N | Fallo no mapeado ⇒ `E_PLUGIN_FAILED` (3) sin texto del plugin; retornos inválidos (incluido `parse_native_id` con `bool`/`None`/float/lista/dict/bytes) ⇒ `E_PLUGIN_FAILED`; los retornos válidos (incluido `parse_native_id` `int\|str`) pasan los validadores. |
| .07 | N | `METADATA_TIMEOUT_SECONDS` se lee de `mailquery.plugins.api` en cada llamada; plazo inyectado superado ⇒ `E_CLIENT_TIMEOUT` (3) con hint. |
| .08 | P/N | `AttachmentStreamGuard`: stream sin política, presupuesto agotado (`TimeoutError`), `PluginError` preservado, fallo inesperado ⇒ `E_PLUGIN_FAILED`, bloque lento cortado y cierre limpio. |

#### UT-ERR-06 — Validador de `parse_native_id`

Requisitos: RF-50, AC-16, AC-181, AC-186 · Archivo: `tests/test_plugins_v1.py`

**Tabla: Casos de UT-ERR-06**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P/N | `parse_native_id` acepta `int\|str` y devuelve el valor tal cual; rechaza `bool`, `None`, float, lista, dict y bytes ⇒ `E_PLUGIN_FAILED` (exit 3). |

#### UT-MD-01 — Carga y fail-fast

Requisitos: AC-04 · Archivo: `tests/test_multidriver.py`

**Tabla: Casos de UT-MD-01**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Solo se cargan los drivers declarados (más el nativo si hay bloques sin prefijo); los no declarados no se importan. |
| .02 | N | Fallo total de un plugin declarado que no carga (config con solo ese plugin) ⇒ sobre plano (`ok: false`, `code: E_PLUGIN_INCOMPATIBLE`, `errors[]`, `hint`) y sin resultados parciales; la degradación parcial con otro plugin sano está en UT-MD-15 y AC-182. |
| .03 | N | Un driver falla en runtime a mitad del merge ⇒ el comando falla con el código mapeado; no hay `messages[]` parcial. |
| .04 | P | Todos los drivers se cierran aunque el comando falle. |


#### UT-MD-02 — Merge y orden

Requisitos: AC-04 · Archivo: `tests/test_multidriver.py`

**Tabla: Casos de UT-MD-02**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search` con dos drivers: orden `(date_received DESC, driver ASC, native_order_key DESC)`. |
| .02 | P | `new` con dos drivers: orden ascendente; el cursor avanza con el último emitido. |
| .03 | P | Mismo `message_id` en dos drivers ⇒ dos resultados, `duplicate_count` independiente por driver. |
| .04 | P | Duplicado dentro de un driver sigue eligiendo la copia canónica (INBOX/carpeta normal) y `duplicate_count: 2`. |
| .05 | B | Misma fecha y mismo driver, distinto `native_order_key` numérico y textual ⇒ desempate estable y determinista. |
| .06 | B | Misma fecha y distinto driver ⇒ desempata por `driver` ascendente. |


#### UT-MD-03 — `mailboxes` multi-driver

Requisitos: AC-04 · Archivo: `tests/test_multidriver.py`

**Tabla: Casos de UT-MD-03**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `accounts[]` (cada uno con su `mailboxes[]`) concatenados en el orden de los bloques `[scope]`; `excluded_stores` no existe en `mailboxes` y su ausencia se comprueba. |
| .02 | P | Un plugin que excluye stores lo reporta con `W_STORE_EXCLUDED` (AC-188, RF-117); `accounts[]` con `label`/`uuid` opacos y sus carpetas en `mailboxes[]`, sin `excluded_stores`. |
| .03 | B | Un driver sin cuentas declaradas no aporta bloques y no rompe el comando. |


#### UT-MD-04 — Cursor y lookback

Requisitos: AC-04 · Archivo: `tests/test_multidriver.py`

**Tabla: Casos de UT-MD-04**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Cada driver se consulta con su propio `last_date_received`/`[commands.new].lookback` y `cursors[driver] = {previous, current}` ISO en `state.json` `schema: 3` y en la salida `new`. |
| .02 | P | Primera corrida con anillo por driver (`cursors[driver].emitted_uids`, uids prefijados) y `lookback_seconds` por cursor. |
| .03 | N | El cursor de un driver instalado pero no declarado se conserva intacto y no aparece en `payload["cursors"]`. |
| .04 | P | Los anillos de drivers no declarados permanecen en `cursors` sin romper `new`. |


#### UT-MD-05 — Límites y `scan`

Requisitos: AC-04 · Archivo: `tests/test_multidriver.py`

**Tabla: Casos de UT-MD-05**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `--limit` se aplica tras el merge; `truncated`/`hint` se calculan sobre el resultado fusionado. |
| .02 | P | `scan.messages_read` y `scan.candidates` suman por driver usando `registry` (sin `drivers=`/`native=` en `run_search`). |
| .03 | B | `--limit` mayor que el total ⇒ sin `truncated` ni `hint`. |


#### UT-MD-06 — Log multi-driver

Requisitos: AC-19 · Archivo: `tests/test_multidriver.py`

**Tabla: Casos de UT-MD-06**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `event=start` registra solo `command` y `drivers=<lista declarada>`, sin `backend=` (RF-112). Método: `test_ut_md_06_01_start_logs_declared_drivers`. |
| .02 | N | El log no registra uids, `native_id`, cuentas, rutas, asuntos ni términos. |
| .03 | P | Un comando con solo un driver declarado registra `drivers=` con ese driver, sin `backend=`. Método: `test_ut_md_06_03_one_declared_driver_logs_that_driver`. |


#### UT-MD-07 — `show` con driver externo declarado

Requisitos: AC-05, AC-07 · Archivo: `tests/test_multidriver.py`

**Tabla: Casos de UT-MD-07**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `show <plugin>:<native_id>` carga el plugin declarado y devuelve uid prefijado, cuerpo (`body_local: true` o `false`) y `attachments[]` con `{index, name, cached_path}`; `cached_path` es `null` si no hay caché. |
| .02 | P | Un plugin con `body_local: false` obtiene el cuerpo del plugin; si no está disponible, aplica `W_BODY_NOT_LOCAL`/`W_BODY_UNREADABLE` (§12.10). |
| .03 | N | `show` de un plugin instalado pero no declarado ⇒ `E_ACCOUNT_NOT_IN_SCOPE` (exit 2) sin importar/cargar el plugin. |
| .04 | N | `show` de un plugin con `attachments: "none"` ⇒ `attachments: []`; no se llama a la operación de adjuntos. |
| .05 | N | `show` de un plugin con `attachments: "remote"` y `network: true` devuelve solo nombres (sin red en el núcleo); `show` no escribe ni descarga. |
| .06 | P | `native_order_key` del plugin se usa en el orden de `search`/`show` con la capacidad `native_order` declarada. |


#### UT-MD-08 — `conversation_id` y `--group-by thread` en plugins y multi-driver

Requisitos: RF-36, RF-38, RF-68, RF-70, AC-82, AC-83 · Archivo: `tests/test_multidriver.py`

**Tabla: Casos de UT-MD-08**

**Tabla: Casos de UT-MD-08**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Plugin API 1 con `conversation_id` válido: `search` y `new` sin `--fields` mantienen la fila por defecto de seis campos sin `conversation_id`; con `--fields conversation_id` o `--fields all` y `show` sin `--fields` incluyen `"<plugin>:<id>"` tras `message_id`; `show --fields conversation_id` devuelve solo `uid` y `conversation_id` sin leer cuerpo ni adjuntos. |
| .02 | N | Plugin API 1 que omite `conversation_id`, devuelve `None`, `""`, un valor no cadena (`123`) o un valor fuera del formato de RF-38 (espacio, salto de línea, `ESC`, `.abc`, `a..b` o más de 1.024 caracteres) emite `conversation_id: null` sin error ni warning, y sus mensajes sin conversación caen en un único grupo `"thread": null` al final. |
| .03 | P | Multi-driver (`apple_mail` + plugin): con el mismo id nativo de conversación (`"999"`) en ambos drivers, `search --group-by thread` produce dos grupos distintos (`"apple_mail:999"` y `"<plugin>:999"`) sin mezclarlos. |
| .04 | P | `search --group-by thread` con un plugin respeta `--limit`, el tope de 100 grupos y la omisión de `conversation_id` en las filas de grupo. |


#### UT-MD-09 — Uid completo en los warnings de un plugin

Requisitos: AC-91 · Archivo: `tests/test_multidriver.py`

**Tabla: Casos de UT-MD-09**

**Tabla: Casos de UT-MD-09**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Un warning de cuerpo del plugin sin uid, en `show` y en `search --fields snippet`: termina en ` in <driver>:<native>`. |
| .02 | P | Un warning del plugin que dice `for uid <native>`: pasa a `for uid <driver>:<native>`. |
| .03 | B | Un warning del plugin que ya nombra `<driver>:<native>` no cambia. |


#### UT-MD-10 — `show` con uids de varios drivers

Requisitos: RF-90 · Archivo: `tests/test_multidriver.py`

**Tabla: Casos de UT-MD-10**

**Tabla: Casos de UT-MD-10**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Uids de `apple_mail` y de un plugin alternados: `messages[]` en el orden pedido; cada driver se abre una vez, el plugin también con dos uids suyos. |
| .02 | N | El plugin rechaza un uid con `invalid_uid` y no encuentra otro (`not_found`): los dos en `failed[]` con el `code`, `message` y `hint` de su `show` aislado; los demás se entregan. |
| .03 | N | El plugin no carga: la llamada falla con el error de hoy, sin `messages`. |
| .04 | N | Un plugin instalado sin bloque `[scope]`: su uid en `failed[]` con `E_ACCOUNT_NOT_IN_SCOPE`, sin cargarlo; los uids de `apple_mail` se entregan. |
| .05 | N | El plugin da `E_PLUGIN_FAILED` al buscar el segundo de sus uids: la llamada falla con ese error. |

#### UT-MD-11 — Corte de citas en un driver de plugin (`plugin_api = 1`)

Requisitos: RF-53, RF-91, ADR-52, AC-105 · Archivo: `tests/test_multidriver.py`

**Tabla: Casos de UT-MD-11**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Un mensaje de plugin con asunto `RE: Contrato` y `-----Original Message-----` en su `body_text` devuelve el texto anterior y `[quoted text omitted: N chars]` con `quoted_chars: N`; con `--keep-quoted`, el cuerpo completo y `quoted_chars: 0`. |
| .02 | P | El mismo mensaje con asunto `Contrato` sale completo con `quoted_chars: 0` aunque el plugin entregue `quote_segments` o `reply_evidence`, que se ignoran en los plugins. |

#### UT-MD-12 — Paridad de `mailbox` como cadena en plugins

Requisitos: RF-92, AC-106, AC-107 · Archivo: `tests/test_multidriver.py`

**Tabla: Casos de UT-MD-12**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --fields mailbox`, `new --fields mailbox`, `show --fields mailbox`, sus variantes `--fields all` y `search --group-by mailbox` con un plugin emiten `"mailbox": "<etiqueta>/<path>"`. |

#### UT-MD-13 — Filtros de exclusión con plugins

Requisitos: RF-95, AC-117 · Archivo: `tests/test_multidriver.py`

**Tabla: Casos de UT-MD-13**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --not-from` y `--not-subject` descartan filas entregadas por un plugin `plugin_api = 1` sin capacidad nueva. |
| .02 | P | En consulta multi-driver (driver nativo y plugin), las exclusiones filtran las filas de ambos drivers antes de merge, `count`, `--group-by` y `--limit`. |

#### UT-MD-14 — Paridad de un plugin externo

Requisitos: RF-118, AC-181, AC-187, AC-188 · Archivo: `tests/test_multidriver_degradation.py`

**Tabla: Casos de UT-MD-14**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Plugin externo: `PluginContext` (driver, home, tmp_dir, short_id, native_ids, emit_warning, log_event, abort_on_timeout) y `Capabilities.execution="direct"` corre en el hilo llamador; `worker_thread` por defecto no. |
| .02 | P | `load_headers()` alimenta `show --fields headers` (`From`, `To`, `Cc`, `Subject`, `Date`, `Message-ID`) y los avisos `W_SENDER_AUTH_FAILED`/`W_REPLY_TO_MISMATCH`; sin hook o con retorno `None` no hay avisos ni lectura de cuerpo. |
| .03 | P | `body_html` legible → texto visible, `hidden_chars` y `W_HIDDEN_CONTENT`; HTML sin texto visible → `W_HTML_NO_TEXT` y snippet vacío; citas HTML (`gmail_quote`) se cortan como en nativos. |
| .04 | P | `reply_evidence=True` corta citas de texto plano de cualquier plugin (`quoted_chars`), `--keep-quoted` las conserva y las ventanas de coincidencia respetan las citas; `scan.messages_read` cuenta lecturas. |
| .05 | P | `AccountRow.excluded_reason` omite la cuenta con el warning del plugin (`W_STORE_EXCLUDED`) sin fallar; `mailboxes` conserva la cuenta y no emite `excluded_stores`; `dedupe_key` colapsa copias con `duplicate_count` y las claves nulas quedan únicas. |
| .06 | P | `bind_command` recibe cada comando; sesión de warnings `emit_warning` saneada (sin ANSI, códigos inválidos descartados) y agrupación genérica de códigos de plugin en el sobre. |

#### UT-MD-15 — Degradación parcial, fallo total y `cursors` por driver

Requisitos: RF-114, RF-115, RF-116, AC-182, AC-183, AC-185, AC-187, AC-188 · Archivo: `tests/test_multidriver_degradation.py`

**Tabla: Casos de UT-MD-15**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Degradación parcial en `search`, `new` y `mailboxes`: plugin incompatible por SO (`E_PLUGIN_INCOMPATIBLE\|E_TEST_OS`) y fallo de importación (`E_PLUGIN_INCOMPATIBLE` sin `plugin_code`) se omiten con `W_PLUGIN_UNAVAILABLE`, resultados del sano y log `event=plugin_unavailable` sin PII. |
| .02 | P/N | Fallo total: `PluginUnavailableError` con `code` del primer fallo en orden de declaración, todas las líneas en `errors[]`, sobre plano; fallo directo en `show`; `open_for_uids` con varios fallidos lista todos; driver no declarado ⇒ `E_ACCOUNT_NOT_IN_SCOPE` sin cargar; no instalado o ausente del registro ⇒ `E_DRIVER_UNKNOWN`. |
| .03 | P | `new` con `cursors` por driver: avance solo de sanos, cursor fallido preservado y `W_FIRST_RUN` parcial; primera corrida con todos los drivers, `--peek` sin guardar, segunda corrida sin `W_FIRST_RUN`, primera corrida sin mensajes, y ámbito solo con cuentas excluidas ⇒ `W_NO_ACCOUNTS` y sin cursores. |
| .04 | P | `mailboxes` sin `[scope]` devuelve `accounts: []` + `W_NO_ACCOUNTS` sin abrir ni cargar plugins; `search` en el mismo ámbito tampoco los abre. |
