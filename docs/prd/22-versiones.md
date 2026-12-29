---
aliases: ["Sección 22", "Versiones"]
tags: [prd]
---

## 22. Versiones

### 22.1 v1 (macOS + Apple Mail)

Implementada y validada (PRD v0.13). La búsqueda de contenido sin filtros (índice FTS local) queda fuera del alcance y requeriría un ADR nuevo.

### 22.2 Cambios de comportamiento en macOS (únicos)

Por ADR-16, la versión 2.0.0 cambia en macOS exactamente esto; todo lo demás debe quedar idéntico:

**Tabla: Cambios de comportamiento de 2.0.0 en macOS**

| Cambio | Antes (1.x, PRD v0.13) | Después (2.0.0) |
|--------|---------------|----------------|
| `show` fuera de las cuentas declaradas | Busca el uid en todo el store y no lee `[scope]` | Solo cuentas declaradas; fuera ⇒ `E_ACCOUNT_NOT_IN_SCOPE`; un `[scope]` que no resuelve falla como en `search` (§12.4) |
| Primera corrida de `new` sin estado | No emite nada (baseline); sin cuentas declaradas, solo `W_NO_ACCOUNTS` | Emite `[más reciente − lookback, más reciente]`; `warnings` según §12.3 paso 6 |
| Mensajes con fecha futura en `new` | Entran en la ventana y pueden mover el cursor al futuro | Se ignoran hasta que su fecha deja de ser futura (§12.3) |
| `[commands.new].lookback` | Solo se toma en la corrida base | Se aplica en cada corrida |
| Warning de cuerpo ilegible | `W_EMLX_UNREADABLE` | `W_BODY_UNREADABLE` (mismo texto de motivo) |
| `mailboxes` | Sin relación de stores excluidos | Relación de stores excluidos vacía |
| Codificación de salida | La del sistema | UTF-8 siempre |
| Formato del JSON | Compacto, en una línea (`{"ok":true,…}`) | Formateado con indentación de 2 espacios en todas las salidas JSON (§12.5) |
| Rotación de logs | Diaria, `[runtime.logging].retention_days` (default 7) | Por tamaño, `[runtime.logging].max_size_mb` (default 10 MB, 5 rotados); un `config.toml` con `retention_days` ⇒ `E_CONFIG_INVALID` con el hint de §15.3 |
| Ayuda y versión | Sin `-v`; descripción "Apple Mail"; exit codes hasta 5; las ayudas de los subcomandos describen la primera corrida como baseline, los términos de filtro y el acotamiento de `--text` con las reglas anteriores | `-v`/`--version`; descripción multiplataforma; exit 6; la ayuda de la raíz y de cada subcomando sin contradicciones con este PRD (§12.7) |
| `body` en `search`/`new` | `{available, partial, truncated}`; un S/MIME sale con `available=true` y sin marca | `{available, readable, partial, truncated, quoted_chars}` con la tabla de §12.5 (RF-04, §11.1) |
| Fecha nula, ≤ 0 o no representable | Una fecha no representable aborta la consulta con `E_INTERNAL` | `null` y la consulta continúa (RNF-08, §17); `new` ignora esos mensajes (§12.3) |
| INBOX | Cualquier carpeta cuyo último segmento es "Inbox" (sin distinguir mayúsculas) | Solo la carpeta de primer nivel cuyo path es `INBOX` sin distinguir mayúsculas, o la etiqueta INBOX de Gmail (§11.3) |
| Resolución de referencias de carpeta | Primera carpeta cuyo nombre, path o URL coincide, en el orden del catálogo | `INBOX` siempre la bandeja de entrada; una coincidencia exacta de path o URL gana a una de nombre (§15.3) |
| Términos de filtro | `--subject` con comodines no se parte en AND; `--text`/`--from`/`--to`/`--cc` se parten por espacios | `--subject` siempre AND por espacios; los demás, un único patrón (§12.2) |
| Primera corrida con `--limit` menor que la ventana | — | Los `--limit` más recientes, en orden ascendente (§12.3) |
| `doctor` | Sin `not evaluated`; `config` solo lista las claves; `envelope_index` solo comprueba permisos; `state` sin cursor no explica la primera corrida | `not evaluated: <chequeo> failed` según las dependencias de §12.8; `config` muestra la resolución real de cada bloque y, sin bloques y con su dependencia fallida, `available accounts: unknown (<chequeo> failed)`; `envelope_index` abre la base con la estrategia de §9.3 (`live_ro`/`copy_ro`); `state` sin cursor con el detalle de §12.8 (RF-23) |
| Hint de `E_STATE_CORRUPT` | Dice que la siguiente corrida es una línea base y no emite nada | Dice que la siguiente corrida es una primera corrida y emite la ventana de lookback (§11.2, §12.3, §17) |
| Errores y warnings en el log | Errores: solo el `code`; warnings: solo su número | Errores: `code` + mensaje; warnings: número y códigos `W_*`; siempre con la redacción de §14 |
| Permisos de archivos | Los logs rotados y las copias temporales del `Envelope Index` no se fuerzan a 0600 (la copia hereda el modo del original) | 0600 en todos los archivos que crea mailquery, incluidos los logs rotados y las copias de `tmp/` (RNF-05) |
| Formato del uid en `show` | `E_USAGE` con el mensaje genérico `invalid int value …` | `E_USAGE` con el mensaje `invalid uid …: expected an integer` (§12.4) |
| Warnings | `W_ACCOUNT_LABELS_UNAVAILABLE` solo en `mailboxes`; S/MIME con `W_EMLX_CORRUPT` espurio y sin `W_ATTACHMENTS_UNAVAILABLE` | `W_ACCOUNT_LABELS_UNAVAILABLE` también en `search`/`new`/`show` (§15.2); S/MIME solo con `W_BODY_UNREADABLE`, y `W_ATTACHMENTS_UNAVAILABLE` en `show` si el `Envelope Index` tiene adjuntos para el mensaje (§12.10) |
| Estado (`state.json`) | Acepta uid 0 y un cursor que es un objeto vacío | uids ≥ 1; `cursor` ausente o `null` = primera corrida; un objeto sin campos válidos es `E_STATE_CORRUPT` (§11.2) |
| Correcciones de conformidad | `--text` con un filtro vacío pasa sin acotar; `--include-mailbox` inexistente no lista carpetas; catálogo bloqueado ⇒ `E_INTERNAL`; disco lleno ⇒ exit 3; log sin el campo de backend y con `.` en los milisegundos | `E_UNBOUNDED_SCAN` (RF-15); hint con las carpetas válidas (§15.3); `E_CLIENT_BUSY` tras un reintento (§17); exit 1 con el cursor intacto (§17); formato de §14 con el campo de backend |

### 22.3 Versión del paquete

`3.0.0` (mayor). El cambio de tipo y forma de `uid` (incluido `cursor.*.last_uid`), la forma de la salida de `show` (`messages[]`, `failed[]` y `not_delivered[]`, y la fila mínima sin `--fields`, RF-90, RF-69), la forma de `show.messages[].attachments[]`, el esquema de `[scope]`, el corte del texto citado por defecto en `body_text` y en el `snippet` de `show`, `search` y `new` (RF-91), la forma de `mailbox` (de objeto a cadena `"<etiqueta>/<path>"`, RF-92) y la semántica de errores son incompatibles para un harness que consume la 2.0.x. El formato de `--version` es aditivo. Se aplica la misma regla que justificó `2.0.0`, cuyos cambios (§22.2) eran incompatibles para un harness que ya consumía la 1.x en macOS.

**Estado:** `develop` anuncia una pre-release de `3.0.0`, en la forma PEP 440 normalizada `3.0.0aN` (`3.0.0-alpha.N`). Su número se declara solo en `mailquery.__version__` (`src/mailquery/__init__.py`): `pyproject.toml` lo toma de ahí como versión dinámica, y los metadatos del paquete, `--version`, `doctor` y el `serverInfo` del servidor MCP muestran ese mismo número; el PRD y los documentos no lo repiten. Se usa la forma normalizada porque los metadatos instalados (`pip`/`pipx`, `doctor`) siempre la normalizan y `--version` debe coincidir con ellos. Sigue sin publicarse: sin tag de release, sin merge a `main` y sin publicación; ningún documento debe presentar el `3.0.0` como publicado. El release llegará cuando se complete el resto del alcance del `3.0.0`.

### 22.4 Cambios visibles en 3.0.0 (amplían §22.2)

**Ambas plataformas.** `3.0.0` cambia en macOS y en Windows exactamente esto:

**Tabla: Cambios visibles de 3.0.0 en ambas plataformas**

| Cambio | Antes (2.0.x) | Después (3.0.0) |
|---|---|---|
| Campos de contenido (asunto, nombres, `headers`, cuerpo, `snippet`, nombres de adjuntos, warnings, errores) | Solo `body_text` y `snippet` sin ANSI, C0 ni DEL | Todos sin ANSI, C0 (salvo `\n`/`\t`), DEL, C1, `Cf`, selectores de variación (salvo `U+FE0E`/`U+FE0F`) ni rellenos Hangul |
| Cuerpo de un mensaje con HTML y texto plano | Sale del texto plano | Sale del HTML convertido, también para `--text` |
| Cuerpo HTML | Incluye el texto de elementos ocultos | Lo omite, también para `--text`, incluido el oculto por una hoja `<style>`, y lo señala con `W_HIDDEN_CONTENT` |
| Filtros de texto de `search` | Un carácter invisible en medio de una palabra impide la coincidencia | Se ignora |
| URLs del asunto, los nombres, `headers`, el cuerpo y `snippet` | Salen enteras | Salen neutralizadas (RF-54: `hxxps://`, `[:]`, `www[.]`, `[\\]`, dominio no ASCII en punycode y, si pasan de 2.048 caracteres, acortadas a 256 más `…[+N characters]`); con `[commands].url_display = "keep"` salen como antes |
| `config.toml` | — | `[commands].url_display` |
| Warnings de `search`, `new` y `show` | — | `W_EXTERNAL_LINKS`, `W_SCRIPT_LINK`, `W_LONG_URL`, `W_HIDDEN_CONTENT`, `W_NON_ASCII_DOMAIN`, `W_SENDER_AUTH_FAILED`, `W_REPLY_TO_MISMATCH` |
| Dependencias instaladas | macOS: ninguna; Windows: `pywin32` | macOS y Windows: `css-inline` `~=0.23.1` (parches: §13.3); Windows: además `pywin32` |
| Respuestas de éxito de `search`, `new`, `show` y `attachment` | — | Campo `content_notice` con un texto fijo de contenido no confiable |
| Fila de `search` y `new` | 16 campos, con `snippet` y `mailbox` como objeto | `uid`, `subject`, `from`, `date_received`, `is_read` y `has_attachments`; el resto, con `--fields` (`--fields all --keep-quoted` da la fila anterior más `conversation_id` y con `mailbox` como cadena `"<etiqueta>/<path>"`) |
| Cuerpo sin texto citado | Cuerpo completo en `body_text` y `snippet` | `body_text` y `snippet` sin el texto citado por defecto, con `[quoted text omitted: N chars]` por cita, el campo `quoted_chars` (y `body.quoted_chars`) y `--keep-quoted` para el cuerpo completo (RF-91) |
| Salida compacta y `mailbox` como cadena | JSON siempre formateado con 2 espacios; `mailbox` como objeto de seis claves en las filas y `{"account", "path"}` en los grupos | Flag global `--compact` para toda salida JSON (una sola línea sin sangría), salida compacta automática en `mcp serve` y `mailbox` como cadena `"<etiqueta>/<path>"` en `search`, `new`, `show` y `--group-by mailbox` (RF-92, RF-93) |
| Campo `conversation_id` y agrupación por conversación | No existen | `conversation_id` con `--fields` en `search`, `new` y `show` (`"<driver>:<id>"` o `null`), y la clave `thread` de `search --group-by`, que omite `conversation_id` en las filas de sus grupos |
| Opciones de `search`, `new` y `show` | — | `--strip-links`, `--fields`, `--keep-quoted` y `--max-bytes` en los tres; `--not-from` y `--not-subject` en `search`; `--group-by` y `--count` en `search`; `--show-native-id`, opción de depuración, en `show` |
| Opciones de `doctor` | `--json` | `--json` y `--failures` |
| `hint` de `search` sin resultados | `null` | Cuántas carpetas y cuentas se buscaron y cómo ampliar el alcance |
| Skill y ayuda de `doctor` | `doctor` y `mailboxes` antes de usar `mailquery` en cada sesión; `doctor` como *preflight* | Sin *preflight*: `doctor` y `mailboxes` solo para diagnosticar; `doctor` como diagnóstico |
| Warnings del estado del cuerpo en `search` y `new` (`W_BODY_UNREADABLE`, `W_EMLX_MISSING`, `W_EMLX_CORRUPT`, `W_BODY_NOT_LOCAL`, `W_HTML_NO_TEXT`) | Siempre que el cuerpo falla | Solo con `--fields snippet`, `body` o `all` |
| Salida de `mailboxes` | `accounts[]` y un `mailboxes[]` de primer nivel con `account`, `name`, `path`, `url`, `total`, `unread` e `included` en cada carpeta | Cada cuenta de `accounts[]` con su `mailboxes[]`, cada carpeta con `path` e `included`; `name`, `url`, `total` y `unread` con `--fields` |
| Opciones de `mailboxes` | — | `--fields` (sin `all`), `--account` y `--text` |
| Comandos | — | `mcp serve`: servidor MCP por stdio con una herramienta por comando de lectura (RF-84–RF-87) |
| Lock de ejecución ocupado | `E_LOCKED` (exit 5) al instante | Hasta 5 reintentos con pausas crecientes (4,65 s como mucho) antes de `E_LOCKED`; configurables en `[runtime.lock]` con `retries`, `initial_delay_ms` y `backoff_factor` (RF-89) |
| `config.toml` y logs | — | `[runtime.logging].json` (por defecto `false`, sin cambio en el log); con `true`, el log va a `mailquery.jsonl` en JSON Lines (RF-88) |
| `--since` obligatorio y `[commands.search].max_age` | `mailquery search` admite omitir `--since` y `--text` exige un filtro de acotamiento adicional (`E_UNBOUNDED_SCAN`, RF-15) | `search` exige siempre `--since` y está sujeto a `[commands.search].max_age` (default `"1y"`, `"none"` lo desactiva, sin flag de anulación); un `--since`/`--until` anterior al tope falla con `E_TIME_OUT_OF_RANGE` (exit 4); se retira `E_UNBOUNDED_SCAN` (RF-96, RF-15) |
| Filtro disyuntivo de cuerpo `--text-any` | Repetir `--text` es AND; buscar sinónimos o variantes exige una llamada por variante | `search` acepta `--text-any PATRÓN` repetible (OR sobre el cuerpo), combinable con `--text` (AND) en una sola pasada de lectura; `text_any` (`array` de `string`) en el MCP; sujeto a `[commands.search].max_scan` (`E_SCAN_TOO_LARGE`) (RF-97) |
| Contexto de coincidencia `--matches` en `search` | Solo el `snippet` con `--fields snippet`, sin motivo visible de la coincidencia | `search` acepta `--matches` junto a `--text` y añade a cada fila `matches[]` con `pattern`, `in` (`body`/`quoted`), `text` (ventana de ~80/120 caracteres en una línea) y `hits`; `matches` (`boolean`) en el MCP (RF-98) |
| Aviso de escaneo costoso `W_COSTLY_SCAN` en `search` | — | Un `search` de texto que lee al menos 150 cuerpos o tarda al menos 3000 ms añade `W_COSTLY_SCAN` a `warnings[]` con el formato `W_COSTLY_SCAN: read <n> bodies in <s> s; filter these results or use show UID instead of rescanning` (RF-99) |
| Agrupación homogénea de warnings repetidos | Cada mensaje con warning añade su propia entrada aunque el código se repita | Los warnings con el mismo código `W_*` se agrupan en una sola entrada `W_CODE (<N>): <item_1>, ...` en la posición de su primera aparición, sin tope de ítems, en `search`, `new`, `show`, `attachment` y `mailboxes` (RF-100) |
| Recursos embebidos en el paquete | — | El paquete Python incluye `config.example.toml` y `SKILL.md` como recursos accesibles vía `importlib.resources`, sincronizados con `docs/config.example.toml` y `skills/mailquery/SKILL.md` (RF-101) |
| Comandos de instalación para el harness | Solo scripts externos (`scripts/install.*`, `skills/install.*`, `claude mcp add`) | `mailquery mcp install` imprime instrucciones y especificación JSON para registrar el servidor MCP en cualquier harness; `mailquery skill install` imprime instrucciones, metadatos JSON y el contenido íntegro de `SKILL.md` para instalar la skill (RF-102, RF-103) |
| Scripts de instalación del repositorio | Método principal para instalar y configurar el paquete y la skill | Deprecados: se mantienen funcionales y actualizados, pero muestran un aviso recomendando la instalación desde PyPI y los comandos de la CLI (RF-101) |
| Instalación del paquete | `pipx install .` desde el repositorio clonado | `pipx install mailquery` o `uv tool install mailquery` desde PyPI como canal principal; `pipx install .` como opción de desarrollo (§13.2) |
| `mailboxes --text` y `--account` | Solo salida JSON; sin filtro de cuenta | `mailquery mailboxes --text` imprime una vista tabular en texto en inglés con los `path` exactos y marcador `*` en las carpetas incluidas; `--account <account>` filtra la salida a una cuenta (RF-104) |
| Comando `init` | — | `mailquery init` ejecuta el preflight, selecciona cuentas de todos los plugins instalados, y genera `~/.mailquery/config.toml` de forma guiada o no interactiva (RF-106) |
| Comando `config` | — | `mailquery config` consulta y edita `~/.mailquery/config.toml` de forma validada y atómica: `path`, `list`, `get`, `set`, `add` y `remove`, con respaldo y escritura atómica `0600` (RF-105) |
| Control de `--include-mailbox` | `--include-mailbox` disponible sin restricción; `hint` sin resultados lo sugiere | `[commands.search].allow_include_mailbox` (default `false`, sin flag de anulación, editable con `mailquery config set`); si es `false` falla con `E_INCLUDE_MAILBOX_DISABLED` (exit 4) antes de abrir el cliente; si es `true` y añade carpetas externas emite `W_SCOPE_EXPANDED`; `hint` sin resultados y reglas de skill/MCP prohíben ampliar sin autorización (RF-107) |
| Paginación de `search` con `--cursor` | El truncado por `--limit` no tiene continuación y el de `--max-bytes` continúa con `--until <date_received>`, retrocediendo al segundo anterior cuando hace falta | `search` incluye `next_cursor` en toda respuesta truncada plana y acepta `--cursor TOKEN` (`cursor` en MCP); `--max-bytes` corta fila a fila y `--raw-cursor` solo existe en la CLI (RF-108) |
| Límites de `search` y `--group-by` | `--limit` hasta `200` filas y `--group-by` hasta `50` grupos | `--limit` hasta `500` filas en búsquedas solo de metadatos y hasta `200` cuando se escanea o lee el cuerpo; `--group-by` hasta `100` grupos (RF-109) |
| Tope de bytes del servidor MCP | `mcp serve` no aplica ningún tope de bytes por defecto | `mcp serve` inyecta `--max-bytes` (default `40000`, configurable en `commands.mcp.max_bytes`) cuando la llamada de `search` (sin `count`), `new` o `show` omite `max_bytes`; `search --count` queda excluido (RF-110) |
| `config.toml` en tres raíces | Siete tablas raíz planas (`[logging]`, `[search]`, `[new]`, `[attachments]`, `[content]`, `[lock]` y `[scope]`) | Solo `[scope]`, `[commands]` (con `url_display` y las subtablas `[commands.*]`) y `[runtime]` (con `[runtime.logging]`, `[runtime.lock]` y `[runtime.telemetry]` solo manual para desarrollo); una sección heredada falla con `E_CONFIG_INVALID` y un `hint` de migración (RF-111) |
| Núcleo agnóstico y plugins estándar | El núcleo conoce `apple_mail` y `outlook`, con nombres reservados y primitivas de SO dispersas | `apple_mail` y `outlook` son plugins independientes bajo `src/mailquery_plugins/`, instalados por defecto y registrados solo por entry points `mailquery.backends`; el núcleo no conoce clientes y las primitivas de runtime se aíslan en `_platform.py` (RF-112, RF-113) |
| Prefijo `<driver>:` obligatorio | `[scope."<cuenta>"]` sin prefijo usa un driver según el SO; `uid` y argumentos de cuenta aceptan formas sin prefijo | El prefijo `<driver>:` es obligatorio en `[scope."<driver>:<cuenta>"]`, en `uid` y en `mailboxes --account`, `config add`/`remove` e `init --yes --account`; omitirlo en config ⇒ `E_CONFIG_INVALID` y en CLI ⇒ `E_USAGE` (RF-115) |
| Cursor por driver y `schema: 3` | Cursor global en `state.json` con migración de esquema; `new` emite `cursor` | `state.json` `schema: 3` con `cursors["<driver>"]` (anillo de 1.000 por driver, entradas de plugins no declarados conservadas); `new` emite `cursors: {"<driver>": {"previous", "current"}}`; sin migración de esquemas anteriores; `schema != 3` ⇒ `E_STATE_CORRUPT` (RF-115) |
| Error JSON plano | objeto de error anidado con `code`, `message` y `hint` | Claves raíz `ok`, `command`, `code`, `errors`, `hint` para 1 o N fallos; gramática `"core [<CODE>]: <message>"`, `"<driver> [<CODE>]: <message>"` o `"<driver> [<CODE>|<PLUGIN_CODE>]: <message>"`; `E_CLIENT_NOT_RUNNING` (exit 6) y `E_CLIENT_BUSY` (exit 5) (RF-116) |
| Degradación parcial y `W_PLUGIN_UNAVAILABLE` | Un plugin incompatible o no disponible (o un driver nativo) hace fallar el comando entero | En `search`, `new` y `mailboxes`, un plugin declarado incompatible o no disponible se omite con `W_PLUGIN_UNAVAILABLE` y el comando sigue con los plugins sanos (`exit 0`); falla si todos fallan o en `show`/`attachment` dirigido; `doctor` también emite el warning (RF-114) |
| Warnings extensibles de plugins | Solo el catálogo del núcleo con códigos específicos de Apple Mail y Outlook | El núcleo conserva solo el catálogo genérico; cada plugin emite sus propios `W_*` por mensaje (`BodyRow.warnings`) y por sesión (`PluginContext.emit_warning`), y `warnings.py` los agrupa y renderiza de forma genérica (RF-116) |
| `source` de `show` | Ruta del `.emlx` | `source.location` (RF-118) |
| `doctor` sin privilegios de cliente | `checks[]` con los chequeos nativos del cliente y los plugins externos en `plugins[]` | `checks[]` solo con los chequeos comunes del núcleo (`python`, `home`, `driver`, `config`, `state`, `lock`); todos los plugins declarados, incluidos `apple_mail` y `outlook`, en `plugins[]` con sus `doctor_checks()` y su `config` (RF-117) |
| `--version` | Línea con `backend <backend>` y filtro por SO de los drivers internos | `mailquery <versión> (Python <x.y.z>; <plataforma>; drivers: <driver> <versión>, ...)`, con todos los plugins descubiertos por entry points en orden alfabético, sin importarlos ni filtrarlos por SO (RF-117) |
| `mailboxes` sin relación de stores excluidos | Campo de stores excluidos en JSON y bloque en `--text` | Sin relación de stores excluidos; el plugin que excluye stores lo reporta con `W_STORE_EXCLUDED` en `warnings` (RF-117) |
| Telemetría local de desarrollo | — | `[runtime.telemetry]` (`enabled`, `format`, `max_size_mb`) se activa solo editando `config.toml` a mano; con `enabled = true`, cada ejecución post-config de `search`, `new`, `show`, `attachment`, `mailboxes` y `doctor` añade un registro en `~/.mailquery/logs/queries.jsonl` o `queries.csv` (`0600`, rotación de 5 respaldos) con 11 claves y `result` como objeto JSON (RF-119, RF-120) |

**macOS.** Además de lo que el §22.2 y la tabla común ya listan, `3.0.0` cambia en macOS exactamente esto:

**Tabla: Cambios visibles en macOS en 3.0.0**

| Cambio | Antes (2.0.x) | Después (3.0.0) |
|---|---|---|
| `uid` en `search`/`new`/`show` | Entero | String `"apple_mail:<n>"` |
| `uid` en `state.json` | Entero | String prefijado, `schema: 3` con `cursors["apple_mail"]` (sin migración automática) |
| `show.messages[].attachments[]` | `[{"name": "..."}]` | `[{"index", "name", "cached_path"}]` |
| Salida de `show` | `message` con el mensaje completo; un solo `uid` | `messages[]`, `failed[]` y `not_delivered[]`; fila mínima sin `--fields`; hasta 50 uids y 60.000 caracteres de cuerpo por llamada; sin warning de truncado |
| Warnings de un mensaje en `search`, `new` y `show` | Nombran la parte nativa (`for uid 83143`) o ningún uid | Nombran el uid completo del mensaje (`for uid outlook:k3f9q2m7xa`), el mismo valor de su campo `uid` |
| `show.messages[].attachments[]` en S/MIME | Nombres del `Envelope Index` (`smime.p7m`) y `W_ATTACHMENTS_UNAVAILABLE` | `[]` sin nombres; el warning queda solo para cuerpo ilegible no S/MIME |
| `[scope]` | `[scope."<cuenta>"]` | `[scope."<driver>:<cuenta>"]` con prefijo `<driver>:` obligatorio (RF-115) |
| `doctor` | `python`, `home`, chequeos del backend, `config`, `state`, `lock` | `checks[]` con los chequeos comunes del núcleo y `plugins[]` con todos los plugins declarados (RF-117) |
| `--version` | `... (con campo de backend; Python x; macOS y)` | `... (Python x; macOS y; drivers: ...)` sin `backend` ni filtro por SO (RF-117) |
| Ayuda raíz | Cinco comandos | Diez comandos (`attachment`, `mcp`, `skill`, `config` e `init`) |
| `uid` en `new` (`cursor.previous/current.last_uid`) | Entero | String `"apple_mail:<n>"` |
| Logs | campo de backend | solo `drivers=` con la lista declarada (RF-112) |
| Errores nuevos | — | §12.6 (incluye `E_ATTACHMENT_UNAVAILABLE` y `E_IO`) |

Todo lo demás de macOS debe quedar idéntico.

**Windows.** Además de la tabla común, en Windows `3.0.0` cambia exactamente esto; el resto debe quedar idéntico:

**Tabla: Cambios visibles de 3.0.0 solo en Windows**

| Cambio | Antes (2.0.x) | Después (3.0.0) |
|---|---|---|
| `[scope]` | `[scope."<cuenta>"]` | `[scope."<driver>:<cuenta>"]` con prefijo `<driver>:` obligatorio (RF-115) |
| `uid` | String `EntryID` hexadecimal | String `"outlook:<parte del uid>"`, de 18 caracteres, o 20 o más con sufijo (RF-81); el `EntryID` no se acepta como uid |
| Archivos de `~/.mailquery` | — | Carpeta `db/` con `cache.db`, la caché de ids nativos, desde el primer `search`, `new`, `show` o `attachment` con el driver `outlook` que lee un mensaje o resuelve un uid (§11.4) |
| `uid` en `state.json` | String `EntryID` | String prefijado, `schema: 3` con `cursors["outlook"]` (sin migración automática) |
| `show.messages[].attachments[]` | `[{"name": "..."}]` | `[{"index", "name", "cached_path"}]` |
| Salida de `show` | `message` con el mensaje completo; un solo `uid` | `messages[]`, `failed[]` y `not_delivered[]`; fila mínima sin `--fields`; hasta 50 uids y 60.000 caracteres de cuerpo por llamada; sin warning de truncado |
| Warnings de un mensaje en `search`, `new` y `show` | Nombran la parte nativa (`for uid 83143`) o ningún uid | Nombran el uid completo del mensaje (`for uid apple_mail:83143`), el mismo valor de su campo `uid` |
| `doctor` | `python`, `home`, chequeos del backend, `config`, `state`, `lock` | `checks[]` con los chequeos comunes del núcleo y `plugins[]` con todos los plugins declarados (RF-117) |
| `--version` | `... (con campo de backend; Python x; Windows y)` | `... (Python x; Windows y; drivers: ...)` sin `backend` ni filtro por SO (RF-117) |
| Ayuda raíz | Cinco comandos | Diez comandos (`attachment`, `mcp`, `skill`, `config` e `init`) |
| Logs | campo de backend | solo `drivers=` con la lista declarada (RF-112) |
| Errores nuevos | — | §12.6 (incluye `E_ATTACHMENT_UNAVAILABLE` y `E_IO`) |
| `from`, `to` y `cc` del usuario de una cuenta Exchange | `address: ""` cuando el item no trae la dirección SMTP del remitente o del destinatario | La dirección de esa cuenta; el resto sigue con la dirección del item o `""` (§11.3) |

---

