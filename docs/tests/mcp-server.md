# Servidor MCP

#### UT-MCP-01 — Transporte y mensajes JSON-RPC

Requisitos: RF-84, AC-71 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-01**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Cada respuesta es un único objeto JSON-RPC 2.0 en una línea UTF-8 terminada en `\n`; nada más llega a stdout. |
| .02 | P | Una línea terminada en `\r\n` se atiende igual que la misma línea terminada en `\n`. |
| .03 | N | Una línea que no es JSON, o que no es UTF-8 válido ⇒ error `-32700` con `id` `null`; la sesión sigue atendiendo la línea siguiente. |
| .04 | N | Una petición sin `method` ⇒ `-32600`; un array vacío ⇒ `-32600` con `id` `null`. |
| .05 | N | Un método desconocido ⇒ `-32601` con el `id` de la petición. |
| .06 | P | Un lote con dos peticiones ⇒ un array con sus dos respuestas en orden; un lote solo de notificaciones ⇒ ninguna respuesta; un elemento que no es objeto ⇒ `-32600` dentro del array. |
| .07 | P | `notifications/initialized`, `notifications/cancelled` y una notificación desconocida ⇒ ninguna respuesta. |
| .08 | P | `tools/list` antes de `initialize` ⇒ la misma respuesta que después. |
| .09 | P | Con los flujos que arma la CLI sobre bytes, cada línea escrita termina en `\n` sin `\r` en todas las plataformas. |

#### UT-MCP-02 — `initialize` y `ping`

Requisitos: RF-84, AC-71 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-02**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `initialize` ⇒ `serverInfo` `{"name": "mailquery", "version": __version__}`, `capabilities.tools` sin `listChanged` e `instructions` igual a `SERVER_INSTRUCTIONS`. |
| .02 | P | Pedida cada una de `2024-11-05`, `2025-03-26`, `2025-06-18` y `2025-11-25` ⇒ `protocolVersion` igual a la pedida. |
| .03 | B | Pedida una versión no soportada, o ninguna ⇒ `2025-11-25`. |
| .04 | P | `ping` ⇒ resultado `{}`. |
| .05 | P | El contenido de `tools/list` y de `tools/call` es el mismo con cualquier versión negociada. |

#### UT-MCP-03 — Herramientas de `tools/list`

Requisitos: RF-85, AC-71, AC-81 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-03**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Exactamente `search`, `new`, `show`, `attachment`, `mailboxes` y `doctor`, en ese orden; ninguna para `mcp` ni para `--version`. |
| .02 | P | La `description` de cada herramienta es la de su subcomando y la de cada parámetro, el `help` de su opción. |
| .03 | P | Cada opción larga es un parámetro sin guiones y con `_`: `include_mailbox`, `has_attachments`, `strip_links`, `group_by`, `from`. |
| .04 | P | Tipos: indicador ⇒ `boolean`; `limit` ⇒ `integer`; `index` de `attachment` ⇒ `integer`; opción repetible o con lista ⇒ `array` de `string`; una opción con `choices` ⇒ `string` con `enum`; el resto ⇒ `string`. |
| .05 | P | `log_level` está en todas las herramientas, opcional, `string` con el `enum` de `--log-level`. |
| .06 | N | `doctor` no tiene `json`; `show` no tiene `show_native_id`; ninguna tiene `help`. |
| .07 | P | `uid` es obligatorio en `show` y `attachment`; todas las herramientas tienen `additionalProperties: false`. |
| .08 | P | Una opción nueva añadida a un parser de prueba aparece en su herramienta sin otro cambio. |
| .09 | P | La descripción de `fields` de `search` y `new` termina en `valid fields: ` y los campos de la fila con `all`; la de `show`, en `valid fields: ` y los campos de `message` con `all`; la de `mailboxes`, en sus campos de carpeta; `items` es `{"type": "string"}`, sin `enum` (AC-81). |

#### UT-MCP-04 — Argumentos de la CLI

Requisitos: RF-85, RF-86, AC-72, AC-73 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-04**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | El ejecutor recibe `[<intérprete>, "-P", "-m", "mailquery", …]` con el intérprete del servidor. |
| .02 | P | `log_level` va antes del comando (`--log-level=debug search …`). |
| .03 | P | Cada valor va como `--opción=valor`; un `array` da una opción por elemento; `true` da el indicador y `false` lo omite. |
| .04 | P | `uid` va al final, detrás de `--`, con un argumento por elemento del array. |
| .05 | P | `doctor` lleva siempre `--json`; con `failures: true`, también `--failures`. |
| .06 | P | `search` con `{"since": "1w", "unread": true, "fields": ["snippet"]}` ⇒ `search --since=1w --unread --fields=snippet`. |
| .07 | B | `subject` con un valor que empieza por `-` llega como `--subject=<valor>`. |
| .08 | P | `attachment` con `index: 2` ⇒ `--index=2` y el `uid` detrás de `--`. |

#### UT-MCP-05 — Resultado de una llamada

Requisitos: RF-86, AC-72, AC-74 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-05**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Exit 0 ⇒ un único bloque `text` con la salida estándar sin el salto final e `isError: false`. |
| .02 | P | Exit distinto de 0 ⇒ el mismo texto e `isError: true`. |
| .03 | N | Salida vacía, que no es JSON, con dos objetos o con un array ⇒ `E_INTERNAL` con `message` `the command did not write a JSON object`, `hint` ``run `mailquery doctor` and check the mailquery log``, `command` igual a la herramienta e `isError: true`. |
| .04 | N | Un proceso hijo que no se puede lanzar ⇒ el mismo `E_INTERNAL`. |
| .05 | P | Tras un `E_INTERNAL`, la llamada siguiente se atiende con normalidad. |
| .06 | P | El JSON de `E_INTERNAL` tiene las claves, el orden y el formato del JSON de error de la CLI. |
| .07 | P | El ejecutor real lanza el argv sin shell, con stdin vacío, stderr descartado, el entorno y el directorio de trabajo del servidor y, en Windows, sin ventana de consola (con el lanzamiento de procesos sustituido). |

#### UT-MCP-06 — Validación previa

Requisitos: RF-86, AC-73 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-06**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Un parámetro desconocido ⇒ `E_USAGE` con `command` igual a la herramienta, un `hint` que nombra el parámetro e `isError: true`, sin llamar al ejecutor. |
| .02 | N | Un `integer` con texto, un `boolean` con texto o un `array` con un elemento que no es texto ⇒ el mismo resultado. |
| .03 | N | `show` o `attachment` sin `uid` ⇒ el mismo resultado; `show` con `uid: []` también. |
| .04 | N | `show` con `show_native_id` ⇒ el mismo resultado. |
| .05 | N | Un valor con el carácter NUL ⇒ el mismo resultado. |
| .06 | B | Un argv que supera el límite de longitud de la plataforma ⇒ el mismo resultado, con el `hint` del parámetro más largo (también `uid`). |
| .07 | N | `tools/call` con una herramienta que no está en `tools/list` ⇒ error JSON-RPC `-32602`. |
| .08 | P | El JSON de `E_USAGE` tiene las claves, el orden y el formato del JSON de error de la CLI. |

#### UT-MCP-07 — Llamadas en serie y cierre

Requisitos: RF-84, RF-86, AC-74 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-07**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Dos peticiones escritas seguidas ⇒ respuestas en orden, y la segunda ejecución empieza después de que termina la primera. |
| .02 | P | `ping` y `tools/list` escritos durante una llamada responden después de ella. |
| .03 | P | Fin de stdin con una llamada en curso ⇒ la llamada se responde y `serve` devuelve 0. |
| .04 | N | Durante la sesión no se escribe nada en stderr. |

#### UT-MCP-08 — Dependencias e importaciones

Requisitos: RF-84, AC-76 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-08**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `mcp_server.py` solo importa módulos de la biblioteca estándar y de `mailquery`. |
| .02 | P | `[project].dependencies` de `pyproject.toml` es exactamente la lista de la línea base. |
| .03 | N | Importar `mcp_server` y generar las herramientas no carga entry points ni instancia drivers. |

#### UT-MCP-09 — Servidor real

Requisitos: RF-84, RF-86, AC-71, AC-72, AC-74 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-09**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Sin `config.toml`, `mailquery mcp serve` responde a `initialize` y a `tools/list`. |
| .02 | P | Con un `config.toml` inválido, arranca y responde a `tools/list`; una llamada devuelve `E_CONFIG_INVALID` con `isError: true`; tras corregir el archivo, la llamada siguiente ya no lo devuelve, sin reiniciar. |
| .03 | P | `search` con `{"since": "bogus"}` ⇒ el mismo JSON que `mailquery search --since=bogus` (salvo `generated_at`) con `isError: true`, también con un `json.py` en el directorio de trabajo del servidor. |
| .04 | P | Al cerrar stdin con una llamada en curso, el servidor la responde y sale con exit 0; su stderr queda vacío. |
| .05 | P | Cada línea de la salida estándar del proceso termina en `\n` sin `\r`, también en Windows. |
| .06 | N | `attachment` con `index` y `all` a la vez ⇒ el mismo JSON `E_USAGE` que la CLI con `--index` y `--all`, con `isError: true`: las reglas entre opciones las valida el proceso hijo. |
| .07 | P | Dos servidores lanzados a la vez con el mismo HOME responden cada uno a `tools/list` y a una llamada, sin interferir. |

#### UT-MCP-10 — Plugin que no carga

Requisitos: RF-84, AC-76 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-10**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Con un plugin instalado cuya carga falla, el servidor responde a `initialize` y a `tools/list`. |

#### UT-MCP-11 — Log del servidor

Requisitos: RF-84, RF-88, AC-75 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-11**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | El log tiene `event=start command=mcp`, una línea `event=call` por llamada con `tool`, `exit_code` y `duration_ms`, y `event=end` al cerrar stdin. |
| .02 | N | Ninguna línea del servidor contiene los valores de los parámetros de una llamada. |
| .03 | P | Entre dos eventos, el archivo de log del servidor no está abierto: se puede renombrar y borrar, también en Windows. |
| .04 | P | `--log-level` antes de `mcp` fija el nivel del log del servidor; con `[runtime.logging].json = true`, los eventos del servidor van a `mailquery.jsonl`; un cambio de `[runtime.logging]` durante la sesión no cambia el log del servidor, que lee la tabla una vez al arrancar. |
| .05 | N | Un fallo al escribir el log del servidor no escribe en stdout ni en stderr y el servidor sigue respondiendo. |

#### UT-MCP-12 — Rotación con el servidor en marcha

Requisitos: RF-84, RF-88, AC-78 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-12**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | B | Formato de texto, `max_size_mb = 1` y `mailquery.log` precargado justo por debajo del tope: la llamada siguiente rota sin errores, aparece `mailquery.log.1` y la línea `event=call` está en el `mailquery.log` nuevo. |
| .02 | B | Lo mismo con `[runtime.logging].json = true`, `mailquery.jsonl` y `mailquery.jsonl.1`. |

#### UT-MCP-13 — Lock ocupado en una llamada MCP

Requisitos: RF-89, AC-79, AC-80 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-13**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Lock retenido 2 s por otro proceso, sin `[runtime.lock]`: `tools/call` de `search` devuelve el resultado de la CLI, salvo `generated_at` y `scan.duration_ms`, con `isError: false` y una sola ejecución del comando. |
| .02 | N | `[runtime.lock] retries = 11`: `mailquery mcp serve` arranca, y una llamada a `search` devuelve `E_CONFIG_INVALID` con `isError: true`. |

#### UT-MCP-14 — `conversation_id` y `thread` en el servidor MCP

Requisitos: RF-68, RF-69, RF-70, RF-85 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-14**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `tools/list`: la descripción de `fields` de `search`, `new` y `show` incluye `conversation_id` justo después de `message_id`, y la descripción de `group_by` de `search` incluye `thread` al final de las claves (`from, domain, mailbox, account, day, week, month, thread`). |
| .02 | P | `tools/call`: `search` con `group_by: ["thread"]` devuelve `groups[]` agrupado por `thread`; `search` con `fields: ["conversation_id"]` y `show` con `fields: ["conversation_id"]` devuelven `conversation_id`. |

#### UT-MCP-15 — `uid` de `show` como `array`

Requisitos: RF-85, RF-86, AC-90, AC-72, AC-73 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-15**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `tools/list`: el `uid` de `show` es `{"type": "array", "items": {"type": "string"}, …}` y está en `required`; el de `attachment` es `{"type": "string", …}` y está en `required`; la descripción de `show` es `Show one or more messages by uid.`; ninguno lleva `minItems` ni `maxItems`. |
| .02 | P | `show` con `{"uid": ["A", "B"], "fields": ["subject", "body_text"]}`: el argv termina en `show`, `--fields=subject`, `--fields=body_text`, `--`, `A`, `B`. |
| .03 | N | `show` sin `uid` y con `"uid": []`: `E_USAGE` con `command` `show`, un `hint` que nombra `uid` e `isError: true`, sin proceso hijo. |
| .04 | N | `show` con `"uid": "A"` y `attachment` con `"uid": ["A"]`: `E_USAGE` de tipo, sin proceso hijo. |
| .05 | B | Un elemento que empieza por `-` (`-x`) llega al hijo detrás de `--`, sin cambios. |
| .06 | N | Un elemento con NUL: `E_USAGE` sin proceso hijo. |
| .07 | P | Con el ejecutor real, `show` con 51 uids devuelve el JSON de error de la CLI (`show accepts at most 50 uids, got 51`) con `isError: true`. |

#### UT-MCP-16 — Parámetro `keep_quoted` en el servidor MCP

Requisitos: RF-85, RF-91, AC-103 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-16**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `tools/list` incluye `keep_quoted` de tipo `boolean` con la descripción de la ayuda de `--keep-quoted` en `search`, `new` y `show`, y no lo incluye en `attachment`, `mailboxes` ni `doctor`. |
| .02 | P | `tools/call` con `"keep_quoted": true` pasa `--keep-quoted` al proceso hijo; con `false` u omitido no lo pasa. |
| .03 | N | `"keep_quoted": "yes"` devuelve `E_USAGE` sin proceso hijo. |

#### UT-MCP-17 — Salida JSON compacta en el servidor MCP

Requisitos: RF-85, RF-86, RF-93, AC-109, AC-71, AC-72, AC-73 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-17**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `--compact` es una opción del parser raíz y ningún subcomando la declara, así que `tools/list` no la incluye en ninguna de las 6 herramientas; `tools/call` con `{"compact": true}` devuelve `E_USAGE` en JSON compacto de una línea con `isError: true`, sin lanzar proceso hijo. |
| .02 | P | Cada `tools/call` pasa `--compact` al proceso hijo antes del comando (y antes de `--log-level` cuando lo hay) y entrega en `content[0].text` la salida del ejecutor sustituido sin el `\n` final, sin re-serializarla. |
| .03 | P | Con el ejecutor en proceso sobre el fixture, las 6 herramientas devuelven `content[0].text` en JSON compacto de una sola línea, idéntico literalmente a `mailquery --compact <cmd> …` sin el `\n` final (incluido `search` con `{"since": "bogus"}` con `isError: true`). |
| .04 | P | Los errores propios del servidor (`E_USAGE` de validación previa y `E_INTERNAL` cuando el hijo no emite un objeto JSON) salen en JSON compacto de una sola línea con `isError: true`. |
| .05 | P | Con `SubprocessToolRunner` y un proceso hijo `mailquery` real, `content[0].text` de `doctor` es una sola línea JSON compacta, sin el `\n` final, con el mismo objeto que `mailquery --compact doctor --json` (campos de ejecución enmascarados). |
| .06 | P | `tools/call` de `attachment` con `{"uid": "not-a-uid", "index": 1}` (y con `unknown_driver:1`) devuelve `isError: true` y `content[0].text` en JSON compacto de una sola línea con `E_USAGE`/`E_DRIVER_UNKNOWN`. |

#### UT-MCP-18 — Parámetro `max_bytes` en el servidor MCP

Requisitos: RF-94, RF-85, RF-86, RF-92, AC-116, AC-110 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-18**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `tools/list` expone `max_bytes` de tipo `integer` con la descripción literal de "Ayuda" en `search`, `new` y `show`, y no lo expone en `mailboxes`, `attachment` ni `doctor`. |
| .02 | N | `tools/call` con `max_bytes` no entero (`"4096"`, `true`, `4096.5`) devuelve `E_USAGE` en JSON compacto sin lanzar proceso hijo. |
| .03 | P | `tools/call` a `search` con `max_bytes: N` y contenido UTF-8 multibyte sobre el servidor real devuelve JSON compacto válido en `content[0].text`, de tamaño `≤ N − 1` bytes UTF-8, y entrega al menos tantas filas como la CLI indentada con el mismo `N`. |

#### UT-MCP-19 — Filtros de exclusión en el servidor MCP

Requisitos: RF-95, AC-122 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-19**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | En `tools/list`, `search` expone `not_from` y `not_subject` opcionales de tipo `array` de `string` con las descripciones literales de "Ayuda". |
| .02 | N | `new` y el resto de herramientas distintas de `search` no exponen `not_from` ni `not_subject`; pasarlos a `new` en `tools/call` da `E_USAGE`. |
| .03 | P | `build_argv` y `tools/call` con `{"since": "2w", "not_from": ["jira"], "not_subject": ["weekly report"]}` generan `--since=2w`, `--not-from=jira` y `--not-subject=weekly report`; un `not_from` que no es `array` da `E_USAGE`. |

#### UT-MCP-20 — Parámetro `since` obligatorio en el servidor MCP

Requisitos: RF-85, RF-96, AC-127 · Archivo: `tests/test_mcp_server.py`

**Tabla: Casos de UT-MCP-20**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | En `tools/list`, `search` incluye `"since"` en `inputSchema.required` con tipo `"string"` y no expone ningún parámetro de anulación de `[commands.search].max_age`. |
| .02 | N | `tools/call` a `search` sin `since` devuelve `E_USAGE` en JSON compacto sin lanzar proceso hijo. |
| .03 | N | `tools/call` a `search` con `since` anterior a `[commands.search].max_age` devuelve `E_TIME_OUT_OF_RANGE` en JSON compacto. |
| .04 | P | `tools/call` a `search` con `{"since": "2w"}` funciona y `new`, `mailboxes` y `doctor` no requieren `since`. |

#### UT-MCP-21 — Parámetro `text_any` en la CLI y el servidor MCP

Requisitos: RF-97, RF-85, AC-133 · Archivo: `tests/test_mcp_text_any.py`

**Tabla: Casos de UT-MCP-21**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `new --text-any x`, `show --text-any x <uid>`, `attachment <uid> --all --text-any x`, `mailboxes --text-any x` y `doctor --text-any x` ⇒ `E_USAGE` (exit 2). |
| .02 | P | En `tools/list`, `search` expone `text_any` opcional (`array` de `string`) con el texto literal de `--text-any` y la descripción de `text` lo referencia; ninguna otra herramienta lo expone y pasarlo a `new` en `tools/call` da `E_USAGE`. |
| .03 | P | `build_argv` y `tools/call` con `{"since": "2mo", "text": ["admin.webcasts.com"], "text_any": ["password", "contrase"]}` generan `--since=2mo`, `--text=admin.webcasts.com`, `--text-any=password` y `--text-any=contrase`, equivalentes a la CLI; un `text_any` que no es lista de cadenas ⇒ `E_USAGE`. |
| .04 | P | Invocación real por `cli.main` de `search --since 2mo --text ... --text-any ...` devuelve el JSON esperado en una sola pasada (`scan.mode == "text"`). |
| .05 | P | `search --help` contiene el texto literal de `--text-any`, el ejemplo combinado con `--since` y la nota anti-inflado (`--limit`/`--count`/`--group-by`, `show`); `initialize` incluye la guía de `text_any` en `instructions`. |

#### UT-MCP-22 — Parámetro `matches` en el servidor MCP

Requisitos: RF-98, RF-85, AC-139 · Archivo: `tests/test_mcp_matches.py`

**Tabla: Casos de UT-MCP-22**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `tools/list` expone `matches` en `search.inputSchema.properties` (`type: "boolean"`, no requerido, `description` literal de `--matches`); ninguna otra herramienta lo expone. |
| .02 | P | `build_argv("search", {"since": "2mo", "text": [...], "matches": True})` equivale a `mailquery search --since=2mo --text=... --matches`. |
| .03 | P | `build_argv` con `matches: False` omite `--matches`. |
| .04 | N | `matches: "yes"` ⇒ `E_USAGE` (tipo incorrecto); `matches: True` en `new`/`show` ⇒ `E_USAGE` (parámetro desconocido). |
| .05 | P | `tools/call` a `search` con `matches: true` + `text` devuelve `matches[]` en JSON compacto; `matches: true` sin `text` devuelve `E_USAGE`. |

#### UT-MCP-23 — Paridad de `warnings[]` en el servidor MCP

Requisitos: RF-99, RF-100, AC-145 · Archivo: `tests/test_warnings_integration.py`

**Tabla: Casos de UT-MCP-23**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `mailquery mcp serve` (`tools/call` de `search`) devuelve `warnings[]` parseado idéntico al CLI estándar con `W_COSTLY_SCAN` y warnings agrupados. |
| .02 | P | `mailquery mcp serve` (`tools/call` de `show` o `mailboxes`) devuelve `warnings[]` agrupado idéntico al CLI estándar. |

[partición pendiente] Este archivo supera 300 líneas; se recomienda separar los grupos de paridad de salida en un área propia.


#### UT-MCP-24 — Ayudas de instalación y superficie de `tools/list`

Requisitos: RF-102, RF-103, AC-150 · Archivo: `tests/test_harness_install.py`

**Tabla: Casos de UT-MCP-24**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `mailquery mcp --help`, `mailquery mcp install --help`, `mailquery skill --help` y `mailquery skill install --help`: exit `0`, texto plano sin ANSI, secciones `Options:`, `Examples:` y `Notes:`, ancho ≤ 100. |
| .02 | P | `tools/list` de `mailquery mcp serve` devuelve exactamente las 6 herramientas (`search`, `new`, `show`, `attachment`, `mailboxes`, `doctor`) y nunca `mcp install` ni `skill install`. |


#### UT-MCP-25 — `mailboxes` oculta `text` y expone `account`

Requisitos: RF-104, AC-161 · Archivo: `tests/test_mailboxes_cli.py`

**Tabla: Casos de UT-MCP-25**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | El esquema de la herramienta `mailboxes` en `tool_definitions` no contiene `text` y sí expone `account`. |
| .02 | N | `build_argv("mailboxes", {"text": True})` falla con `E_USAGE`; `build_argv("mailboxes", {"account": "Work"})` genera `mailboxes --account=Work`. |


#### UT-MCP-26 — Exclusión de `init` y `config` en la superficie MCP

Requisitos: RF-105, RF-106, AC-161 · Archivo: `tests/test_harness_docs.py`

**Tabla: Casos de UT-MCP-26**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `tools/list` de `mailquery mcp serve` expone solo las 6 herramientas de lectura (`search`, `new`, `show`, `attachment`, `mailboxes`, `doctor`), sin `init`, `config`, `skill` ni `mcp install`, y `mailboxes` no incluye `text`. |
| .02 | N | `build_argv("init", {})` y `build_argv("config", {})` fallan con `E_USAGE` (exit `2`). |

#### UT-MCP-27 — `commands.mcp.max_bytes` automático y `cursor` en MCP

Requisitos: RF-108, RF-110, AC-167, AC-172, AC-175 · Archivo: `tests/test_mcp_max_bytes.py`

**Tabla: Casos de UT-MCP-27**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search` sin `count`, `new` y `show` que omiten `max_bytes` en MCP inyectan `--max-bytes=40000` tras el subcomando (detrás de `--log-level=debug` si se pasa y antes de `--` seguido de `-weird-uid` en `show`). |
| .02 | P | `search` con `count: true` y sin `max_bytes` NO inyecta `--max-bytes` y se ejecuta con éxito en MCP. |
| .03 | N | `search` con `count: true` y `max_bytes: 10000` explícito reenvía `--max-bytes=10000` y devuelve `E_USAGE`. |
| .04 | P | `commands.mcp.max_bytes = 24576` en `config.toml` se aplica al omitir `max_bytes` en MCP; editar `config.toml` en disco surte efecto desde la siguiente `tools/call` sin reiniciar el servidor. |
| .05 | P | Pasar `max_bytes: 12000` en la llamada MCP prevalece sobre `commands.mcp.max_bytes`. |
| .06 | P | `mcp serve` arranca sin error cuando falta `config.toml` o tiene `commands.mcp.max_bytes = "bad"`; con el valor inválido la llamada al hijo reporta `E_CONFIG_INVALID` (sin `config.toml`, el hijo usa los valores por defecto y la búsqueda responde sin ese error). |
| .07 | P | Paginación completa de `search` vía MCP encadenando `next_cursor` → `cursor` con truncado automático por `max_bytes`, sin exceder `N − 1` bytes en `content[0].text`. |
| .08 | P | `tools/list` de `search` expone `cursor` (`type: "string"`) y oculta `raw_cursor`. |
| .09 | P | `SERVER_INSTRUCTIONS` documenta `cursor`/`next_cursor`, `commands.mcp.max_bytes` / `40000`, la restricción de `count` y `[commands.search].allow_include_mailbox`. |
