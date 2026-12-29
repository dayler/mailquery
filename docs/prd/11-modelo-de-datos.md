---
aliases: ["Sección 11", "Modelo de datos"]
tags: [prd]
---

## 11. Modelo de datos

### 11.1 Modelo común

Lo que el núcleo y el JSON conocen; cada plugin lo rellena (correspondencias en §11.3).

**Tabla: Entidades del modelo común**

| Entidad | Campos | Notas |
|---------|--------|-------|
| Cuenta | `uuid`, `label`, `email`, `local`, `excluded_reason` | `uuid` con forma de UUID en los plugins estándar (§11.3) e identificador opaco y estable en cualquier otro plugin; `local` = cuenta sin servidor (p. ej. `On My Device`, un PST); `excluded_reason: str \| None` es opcional: si una cuenta declarada en `[scope]` tiene motivo de exclusión, el núcleo la omite con warning en vez de fallar con `E_CONFIG_ACCOUNT_UNKNOWN` (RF-118). |
| Carpeta | `id` interno, `account_uuid`, `name`, `path`, `url`, `is_inbox`, `is_aggregate`, `total`, `unread` | `id` no se expone en el JSON. |
| Mensaje (fila) | `uid`, `message_id`, `conversation_id`, `dedupe_key`, `subject`, remitente `{name, address}`, `date_sent`, `date_received` (epoch), carpeta, `is_read`, `is_flagged`, `has_attachments`, `size_bytes` | `uid`: `str` `"<driver>:<native_id>"` (RF-38). `dedupe_key: str \| int \| None` es la clave global de dedupe y se elimina `message_class` (RF-118). Los campos de contenido se emiten saneados (A2, RF-52); en `search`/`new`, la fila del JSON tiene por defecto seis campos y el resto sale con `--fields` (RF-67, RF-68). `conversation_id` se emite como `"<driver>:<id>"` (RF-38) y vale `null` cuando falta o no cumple ese formato; en un plugin es una clave opcional de `MessageRow`. El campo `mailbox` de la salida JSON se emite como la cadena `"<etiqueta>/<path>"` (RF-92). |
| Cuerpo | `available`, `readable`, `partial`, `headers`, `body_text`, `attachments[{index, name, cached_path}]`, `source{location, partial}`, `warnings`; claves opcionales `hidden_chars`, `authentication_results`, `reply_to`, `body_html`, `quote_segments` y `reply_evidence` | Valores por plataforma: §12.5. Selección y conversión del cuerpo: RF-53. `source.location` es la ruta absoluta de origen (RF-118). `body_html` y `reply_evidence` son opcionales para cualquier plugin: si entrega `body_html`, el núcleo aplica A3 y A6 con las mismas reglas que a `apple_mail` y `outlook`, y `reply_evidence` indica sus pruebas de respuesta; `quote_segments` es la lista de segmentos de cita (`text`, `kind` `own`, `wrap`, `plain_wrap` o `cut`, y `forward_mark`), que el núcleo obtiene de `body_html`/`body_text` cuando el plugin no la entrega (RF-91, RF-118, ADR-52). |

### 11.2 Estado local: `~/.mailquery/state.json`

Un único JSON atómico (ADR-02), con el mismo esquema (`schema: 3`) en todas las plataformas:

```json
{
  "schema": 3,
  "cursors": {
    "apple_mail": {
      "last_date_received": 1793573649,
      "last_uid": "apple_mail:83143",
      "emitted_uids": ["apple_mail:83135", "apple_mail:83138", "apple_mail:83143"],
      "lookback_seconds": 600,
      "updated_at": "2026-11-09T21:00:00-04:00"
    }
  },
  "updated_at": "2026-11-09T21:00:00-04:00",
  "last_run": {"command": "new", "at": "2026-11-09T21:00:00-04:00"}
}
```

**Tabla: Campos de `state.json` (`schema: 3`)**

| Campo | Contenido |
|---|---|
| `schema` | `3`. Cualquier otro valor, ausente o de otro tipo ⇒ `E_STATE_CORRUPT` (exit 3) con hint que indica renombrar o eliminar `~/.mailquery/state.json` para iniciar un cursor limpio; no existe migración de esquemas anteriores. |
| `updated_at`, `last_run` | Fecha de la última escritura y último comando que escribió estado. |
| `cursors` | Objeto `{"<driver>": {...}}`, un cursor independiente por plugin, con `last_date_received`, `last_uid`, `emitted_uids`, `lookback_seconds` y `updated_at`. |

En todas las plataformas, `last_uid` y los elementos de `emitted_uids` son strings `"<driver>:<native_id>"` válidos (RF-38).

- `cursors["<driver>"].emitted_uids`: anillo de los últimos 1.000 uids emitidos por ese driver (suprime duplicados del solape).
- `cursors["<driver>"].lookback_seconds` registra el lookback de la última corrida que escribió el cursor de ese driver; **no manda** (§12.3).
- **Avance independiente:** cada plugin sano avanza únicamente su propio cursor. Un plugin temporalmente no disponible, no declarado o desinstalado conserva su entrada en `cursors` intacta, sin borrarse ni fallar; los uids de drivers no declarados permanecen en el anillo y no se comparan.
- **Primera corrida por driver:** si un driver no tiene entrada en `cursors` (o su cursor es `null`), ese driver aplica su ventana de `lookback` y el comando emite `W_FIRST_RUN` indicando los drivers afectados, mientras los demás continúan desde su cursor (RF-115, §12.3).
- Escritura atómica (RF-21); permisos: RNF-05.
- Nunca contiene cuerpos, asuntos, direcciones ni rutas.
- Es estado corrupto: un JSON inválido; un campo conocido con tipo o valor inválido (`schema` distinto de 3, `updated_at` o `last_run` mal formados, `cursors` que no es objeto, `last_date_received` que no es entero ≥ 0, `lookback_seconds` que no es entero ≥ 1, `emitted_uids` que no es lista, `updated_at` del cursor mal formado); una entrada de cursor sin `last_date_received` y `last_uid` válidos; o un uid inválido. Uid válido: string `"<driver>:<native_id>"` con el formato de RF-38. Cualquier otro valor o tipo es inválido. Un `last_uid` o un elemento del anillo cuyo driver no está instalado tampoco rompe la carga: el cursor se conserva intacto y `new` lo ignora.
- **Ciclo de vida del plugin:** actualizar un plugin dentro de la API 1 no cambia `config.toml`, `state.json` ni la caché de adjuntos. Desinstalarlo deja sus bloques `[scope]` en `E_DRIVER_UNKNOWN`, pero su cursor y el anillo se conservan sin error; la caché de adjuntos y sus filas de la caché de ids nativos también se conservan. `plugin_api = 1` está cerrada para la línea 3.x; un cambio incompatible requiere una nueva versión de API y un PRD/ADR nuevo.
- Si está corrupto, `new` falla con `E_STATE_CORRUPT` (exit 3) y un hint que sugiere renombrarlo y avisa de que la siguiente corrida será una primera corrida (§12.3). `search`/`show`/`mailboxes` no se ven afectadas; `doctor` lo reporta en el chequeo `state` con `ok=false`.

### 11.3 Correspondencia de cada backend con el modelo común

**Tabla: Correspondencia de cada backend con el modelo común**

| Concepto | Apple Mail (macOS) | Outlook clásico (Windows) |
|----------|--------------------|---------------------------|
| `uid` | `"apple_mail:<n>"`: identificador del mensaje en el `Envelope Index` (entero) con el prefijo del driver. | `"outlook:<parte del uid>"`: el id corto de 10 caracteres del `EntryID` permanente del item, con su sufijo cuando lo lleva (RF-80, RF-81) y el prefijo del driver; cambia si el mensaje se mueve de carpeta (§18). |
| `message_id` | Message-ID del mensaje. | Message-ID de Internet. |
| `conversation_id` | `messages.conversation_id` del `Envelope Index`, leído solo si la columna existe (detección de columna); `NULL`, `0` y `-1` ⇒ `null` y cualquier otro entero en decimal, sin espacios ni separadores. | `PR_CONVERSATION_ID` (`0x30130102`) del item, leído de la tabla de la carpeta o de `PropertyAccessor.GetProperty`, en hexadecimal en mayúsculas; ausente o vacío ⇒ `null`. |
| Pruebas de respuesta (RF-91) | Cabeceras `In-Reply-To` o `References` con valor en el `.emlx`. | `PR_IN_REPLY_TO_ID` o `PR_INTERNET_REFERENCES` con valor, o un `PR_CONVERSATION_INDEX` de más de 22 bytes (uno de 22 bytes no es una respuesta). |
| Clave de dedupe (RF-06) | Identificador global del mensaje en Mail; nulo o 0 ⇒ mensaje único. | Message-ID; ausente o vacío ⇒ mensaje único. |
| `account.uuid` | Identificador de la cuenta en Mail (el mismo que en `Accounts4.sqlite`). | Identificador del store con forma de UUID en mayúsculas (`8-4-4-4-12`): único por store y estable aunque se mueva un PST. |
| `account.label` | Cuenta IMAP/Exchange: `{proveedor} ({email})` (p. ej. `iCloud (…)`, `Gmail (…)`); cuenta local: `On My Device`; sin email, la descripción disponible. | Según el tipo de store (§15.7). |
| `account.email` | Email de la cuenta. | Dirección SMTP de la cuenta; `null` para PST. |
| `mailbox.path` / `mailbox.name` | Path y nombre de la carpeta en Mail (`INBOX`, `[Gmail]/All Mail`). | Ruta de la carpeta dentro del store, con `/` como separador; dentro de cada segmento, `%` se escribe `%25` y `/` se escribe `%2F`; la bandeja de entrada se escribe siempre `INBOX`, también como prefijo (`INBOX/Facturas`). `name` es el último segmento, con la misma codificación. |
| `mailbox.url` | URL de la carpeta (`imap://…`, `local://…`). | `outlook://<account-uuid>/<path>`, con los segmentos de `path` decodificados y luego percent-encoded en UTF-8 (todo carácter que no sea *unreserved* según RFC 3986). |
| INBOX | Carpeta de primer nivel cuyo path es `INBOX` sin distinguir mayúsculas, o la etiqueta INBOX de Gmail. | La carpeta que Outlook tiene asignada como bandeja de entrada del store, en cualquier idioma. |
| Pertenencia a carpeta | Carpeta física o etiqueta (en Gmail todo el correo está en `[Gmail]/All Mail` y la pertenencia a INBOX y demás carpetas sale de las etiquetas). | Carpeta física. |
| Buzón agregado | Carpeta cuyo path contiene `all mail` (`[Gmail]/All Mail`). | No existe: `is_aggregate = false` siempre. |
| Carpetas listadas | Las carpetas de Mail. | Solo carpetas de correo, sin las ocultas (§15.7): no calendario, contactos, tareas ni carpetas de búsqueda. |
| Mensajes buscables | Los no borrados. | Correos (incluidos S/MIME) y convocatorias de reunión, sin marca de borrado IMAP; el resto (acuses, tareas, etc.) se ignora en `search`, `new`, `show` y contadores. |
| `total` / `unread` (con `mailboxes --fields`, RF-78) | Recuento real de los mensajes de la carpeta (no los contadores que guarda Mail). | Recuento de los items buscables de la carpeta. |
| `date_received` / `date_sent` | Fechas de recepción y envío de Mail. | Hora real de entrega y de envío. |
| `from` / `to` / `cc` | Dirección y nombre del mensaje. | Dirección SMTP que trae el propio item; si no la trae y su EntryID es el del usuario de una cuenta Exchange del perfil (`NameSpace.CompareEntryIDs`), la dirección de esa cuenta; si no, `address` es `""` y se conserva `name`. Nunca una dirección interna de Exchange ni una búsqueda en la libreta de direcciones. |
| `is_flagged` | Marcado. | Marcado y no completado; un marcado como completado es `false`. |
| Cabeceras de `show` | Las del mensaje. | Las de transporte; si faltan (correo interno), From/To/Cc/Subject/Date/Message-ID con los datos del item. |
| Cabeceras de A6 (RF-60, RF-61) | La primera `Authentication-Results` y `Reply-To` del `.emlx`. | La primera `Authentication-Results` y `Reply-To` de las cabeceras de transporte; ninguna en un item S/MIME, que no se abre. |
| Cuerpo | Del `.emlx`: las partes `text/html` convertidas a texto cuando existen y, si no, las `text/plain` (RF-53). | `HTMLBody` convertido a texto cuando `BodyFormat` es HTML y, si no o si `BodyFormat` o `HTMLBody` no se pueden leer, el texto plano (RF-53). |
| `body.partial` / `source.partial` | `true` si el mensaje es un `.partial.emlx` (completo salvo los adjuntos externalizados). | Siempre `false`. |
| Adjuntos | Lista con `index`, `name` y `cached_path` (RF-41); los bytes se leen del store local solo con `attachment`. | Solo adjuntos no ocultos (los ocultos no cuentan ni se listan); lista con `index`, `name` y `cached_path` (RF-41); los bytes se materializan en staging solo con `attachment` (§4). |
| `source.location` | Ruta absoluta del `.emlx`. | `null`. |

Todas las fechas del JSON (incluido `generated_at`) son ISO 8601 con el offset local del sistema en ambas plataformas. En Outlook, `--since` incluye y `--until` excluye al segundo. A igual fecha, el orden lo fija el orden total de abajo (RNF-04).

**Plugins externos y semántica multi-driver:**

- **`account.label`:** sin cambios respecto a la tabla anterior para los plugins estándar (`iCloud (you@icloud.com)`, `PST (Archivo 2025)`, …). Para cualquier otro plugin, `label` es un string opaco estable definido por el plugin; `uuid` es un identificador opaco estable (no se exige forma de UUID a los plugins).
- **Orden total:** en `search` es `(date_received DESC, driver ASC, native_order_key DESC)`; en `new`, `(date_received ASC, driver ASC, native_order_key ASC)`; un mensaje sin fecha cuenta como fecha 0. `native_order_key` lo define el driver: Apple Mail entero, Outlook el `EntryID` como texto hexadecimal en mayúsculas (no el id corto), plugins según `native_order`. No hay deduplicación cross-driver: si dos drivers ven el mismo correo, aparecen dos resultados con `duplicate_count` calculado dentro de cada driver. El avance del cursor y del anillo usan este mismo orden total, no la comparación lexicográfica del uid.
- **Composición JSON multi-driver:** `mailboxes` concatena drivers en el orden de aparición de sus bloques en la config; dentro de cada driver, `accounts[]` sigue el orden de RF-77 y las `mailboxes[]` de cada cuenta, el orden del driver; `mailboxes` no tiene relación de stores excluidos y un plugin que excluye stores lo reporta con su warning de sesión `W_STORE_EXCLUDED` (RF-117). En `search`/`new`, `--limit` se aplica tras el merge, `scan.candidates` suma por driver, y `truncated`/`hint` siguen el §12.5. `duplicate_count` es por driver; no hay dedupe cross-driver. Un plugin declarado que falla en `search`, `new` o `mailboxes` se omite con `W_PLUGIN_UNAVAILABLE` y el resto continúa (RF-114).

### 11.4 Caché de ids nativos: `~/.mailquery/db/cache.db`

Base SQLite de la librería de ids cortos (RF-80). La escriben solo los drivers que usan la librería; de los plugins estándar, solo `outlook`.

**Tabla: Estructura de la tabla `cache_native_ids`**

| Columna | Tipo | Nulo | Contenido |
|---|---|---|---|
| `driver` | texto | no | Driver dueño de la fila |
| `short_id` | texto | no | Id corto del `native_id`, sin sufijo |
| `seq` | entero ≥ 1 | no | Se calcula al asignar, con la regla de RF-80 |
| `native_id` | texto | no | Id del mensaje en su driver; en `outlook`, el `EntryID` |

- **Clave primaria:** `driver`, `short_id` y `seq`: no hay dos filas con los mismos tres valores.
- **Única:** `driver` y `native_id`: un `native_id` tiene como mucho una fila por driver.
- **Versión de formato:** la base guarda una versión de formato; la de esta estructura es la 1.

Reglas del archivo:

- **Ubicación:** el archivo está en la carpeta `~/.mailquery/db/`.
- **No es efímera:** no es la caché de adjuntos de RF-51: no es best-effort y ninguna limpieza externa debe borrarla.
- **Qué comandos la abren:** el driver `outlook` la abre en `search`, `new`, `show` y `attachment`, al asignar el uid de las primeras filas que lee de una carpeta o al resolver un uid; una ejecución que no lee ninguna fila ni resuelve ningún uid (sin cuentas declaradas, o con una ventana sin mensajes) no la abre. `mailboxes`, `doctor` y `--version` no la abren ni la crean.
- **Creación:** al abrir la base, la librería comprueba la carpeta y la crea si no existe; si no encuentra el archivo, lo crea siempre, con su tabla y una versión de formato, aunque el comando no llegue a registrar nada; también `search --count`, que no registra filas. Con solo el driver `apple_mail`, nadie usa la librería y el archivo no se crea.
- Un archivo recién creado no tiene filas: ningún uid se resuelve hasta que `search` o `new` vuelven a imprimir el mensaje.
- Un archivo vacío se inicializa como uno nuevo. Uno con otra versión de formato no es una base válida de la librería.
- Las filas de mensajes solo se insertan y se borran; el `seq` de un par es el siguiente al mayor de sus filas y al mayor ya asignado en la ejecución.
- Si el archivo se borra, los uids ya impresos dejan de resolverse hasta que `search` o `new` vuelven a imprimir el mensaje, con el mismo id corto. `new` y su estado no dependen de este archivo, salvo cuando se borra con dos mensajes que comparten id corto (§23).
- Si el archivo no se puede abrir, leer o escribir, o no es una base válida, el comando que lo necesita falla con el error de RF-80.
- En macOS la carpeta tiene permisos 0700, y el archivo y los archivos auxiliares de la base, 0600 (RNF-05).

---
