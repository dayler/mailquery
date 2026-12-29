# Outlook: datos y comandos

#### OL-06 — Stores candidatos

Requisitos: RF-27 · Archivo: `tests/test_outlook.py`

Cada caso declara la cuenta y ejecuta `search` y `show`.

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Exchange en caché ⇒ `Exchange (<smtp>)`. |
| .02 | P | IMAP ⇒ `IMAP (<smtp>)`. |
| .03 | P | POP3 sobre PST ⇒ `POP3 (<smtp>)`, no `PST (…)`. |
| .04 | P | EAS ⇒ `EAS (<smtp>)`. |
| .05 | P | PST local ⇒ `PST (<nombre>)`, `email: null`. |
| .06 | P | PST en disco extraíble ⇒ candidato. |

#### OL-07 — Stores excluidos

Requisitos: RF-32 · Archivo: `tests/test_outlook.py`

Cada caso en `mailboxes.excluded_stores` con `label`, `path` y `reason`.

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Compartido ⇒ `shared_mailbox`, `path: null`. |
| .02 | N | Carpetas públicas ⇒ `public_folders`. |
| .03 | N | Exchange en modo Online ⇒ `online_mode`. |
| .04 | N | Otro store de Exchange sin copia local ⇒ `online_mode`. |
| .05 | N | PST en UNC ⇒ `network_path` con la ruta. |
| .06 | N | PST en unidad mapeada ⇒ `network_path`. |
| .07 | N | Cuenta de otro tipo ⇒ `unsupported_account_type`. |
| .08 | N | Store ilegible con nombre ⇒ `unavailable` con su nombre. |
| .09 | N | Store ilegible sin nombre ⇒ `unavailable`, etiqueta `unknown`, `path: null`. |
| .10 | P | Un store `unavailable` no impide leer los demás. |
| .11 | N | El `CallLog` no registra carpetas ni items de stores excluidos. |

#### OL-08 — `account.uuid`

Requisitos: RF-77, RF-78, PRD §11.3 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Los 16 bytes del `PR_RECORD_KEY` con formato UUID en mayúsculas. |

#### OL-09 — Cuentas declaradas excluidas

Requisitos: RF-32 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Declarada y excluida con `path` ⇒ `W_STORE_EXCLUDED: <etiqueta> at <ruta> is excluded: <reason>` en `search`. |
| .02 | N | Sin `path` ⇒ el mismo texto sin ` at <ruta>`. |
| .03 | N | El mismo warning en `show` y `mailboxes`. |
| .04 | B | Todas excluidas ⇒ `count: 0` con `W_STORE_EXCLUDED` y `W_NO_ACCOUNTS`. |

#### OL-10 — INBOX

Requisitos: RF-07, PRD §11.3 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Bandeja en español ⇒ `INBOX`. |
| .02 | P | Subcarpeta de la bandeja ⇒ `INBOX/Facturas`. |
| .03 | P | PST sin bandeja ⇒ solo `mailbox_list`, sin error. |

#### OL-11 — `path`, `name` y `url`

Requisitos: RF-77, RF-78, PRD §11.3 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Separador `/`. |
| .02 | P | `%` y `/` dentro de un nombre ⇒ `%25` y `%2F`. |
| .03 | P | `name` = último segmento codificado. |
| .04 | P | `url` = `outlook://<uuid>/<path>` con los segmentos decodificados y percent-encoded según RFC 3986, también con caracteres no ASCII. |

#### OL-12 — Carpetas listadas y contadores

Requisitos: RF-77, RF-78, PRD §11.3 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Carpetas de sincronización y sus subcarpetas ⇒ ocultas, también con nombres en otro idioma. |
| .02 | N | Calendario, contactos, tareas y carpetas de búsqueda ⇒ no se listan. |
| .03 | P | `total`/`unread` = items buscables: la convocatoria cuenta; acuse, tarea y borrado IMAP no. |

#### OL-13 — Referencias a la bandeja

Requisitos: RF-07, RF-13 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `INBOX` y `INBOX/…` en cualquier idioma. |

#### OL-14 — uid y orden

Requisitos: RF-25, RNF-04 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-14**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | el uid es el id corto de 10 caracteres del `EntryID` permanente; `native_order_key` es el `EntryID` permanente en mayúsculas, no el id de la tabla. |
| .02 | B | Misma fecha ⇒ desempata por `uid` como string. |

#### OL-15 — Fechas

Requisitos: PRD §11.3 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Hora de entrega y de envío en UTC ⇒ ISO 8601 con el offset local, con una zona inyectada distinta de UTC. |
| .02 | B | Cambio de horario. |

#### OL-16 — Direcciones

Requisitos: RF-10, PRD §11.3 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-16**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Dirección SMTP del item. |
| .02 | N | DN interno de Exchange ⇒ no se usa. |
| .03 | N | Sin dirección SMTP y con un EntryID que no es el del usuario de ninguna cuenta ⇒ `address: ""` y se conserva `name`. |
| .04 | P | Item de Enviados con remitente `EX`, sin `PR_SENDER_SMTP_ADDRESS` y con `PR_SENDER_ENTRYID` del usuario de la cuenta A ⇒ dirección de A con el `name` del item. |
| .05 | P | El mismo item en otra carpeta de A, en un PST local y en el store de otra cuenta B ⇒ dirección de A. |
| .06 | P | Item con `PR_SENDER_SMTP_ADDRESS` distinta de la de la cuenta A y `PR_SENDER_ENTRYID` del usuario de A ⇒ conserva la dirección del item sin leer ninguna identidad; el mismo remitente y EntryID sin dirección SMTP recibe la de la cuenta. |
| .07 | P/N | Destinatario `to`/`cc` de tipo `EX` sin `PR_SMTP_ADDRESS` con `EntryID` del usuario de una cuenta ⇒ dirección de esa cuenta; sin coincidencia ⇒ `""` conservando `name`. |
| .08 | N | Cuenta cuyo `CurrentUser` falla ⇒ no completa direcciones, la otra cuenta sigue funcionando y no hay error ni warning. |
| .09 | B | Sin necesidad de la regla 2 no se lee ninguna identidad; cada EntryID distinto se compara como mucho una vez con cada identidad por comando. |
| .10 | P | `search`, `new` y `show` por CLI dan `from.address` y las direcciones de `to`/`cc` completadas por la regla 2, con exit 0 y sin warnings nuevos. |
| .11 | P | `search --from <dirección de A>` devuelve el item completado y `search --group-by domain` lo cuenta en el dominio de A. |
| .12 | P/N/B | Cuenta Exchange con `SmtpAddress` vacía ⇒ no completa la dirección y no lee `CurrentUser`; con dos identidades, cada EntryID se compara con ambas y el resultado se recuerda; `--to`, `--cc` y `--group-by from` usan la dirección completada. |

#### OL-17 — Dedupe

Requisitos: RF-06 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Mismo Message-ID en dos carpetas ⇒ canónico INBOX, `duplicate_count: 2`. |
| .02 | N | Sin Message-ID o vacío ⇒ único. |

#### OL-18 — Items buscables

Requisitos: PRD §11.3 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Acuse y tarea ⇒ ignorados en `search`, `new` y `show`. |
| .02 | N | Borrado IMAP ⇒ ídem. |
| .03 | P | Convocatoria y S/MIME ⇒ incluidos. |

#### OL-19 — Marcas y adjuntos

Requisitos: RF-12 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Marcado no completado ⇒ `is_flagged=true`. |
| .02 | N | Marcado completado ⇒ `is_flagged=false`. |
| .03 | P | Adjunto visible ⇒ cuenta en `has_attachments` y se lista. |
| .04 | N | Adjunto oculto ⇒ no cuenta ni se lista. |

#### OL-20 — Cuerpo

Requisitos: RF-04, RF-05 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Item con `BodyFormat` HTML y el mismo texto en `Body` y `HTMLBody` ⇒ cuerpo del HTML, con la forma de la fila de `search` y de `show` (con `conversation_id` tras `message_id`) y sus valores. |
| .02 | P | Texto vacío y HTML ⇒ HTML convertido; un item de reunión no tiene `BodyFormat` ni `HTMLBody` (`AttributeError`) ⇒ `Body`. |
| .03 | N | HTML sin texto ⇒ `available=true`, `readable=true`, `snippet: ""` y `W_HTML_NO_TEXT`. |
| .04 | N | Solo cabeceras ⇒ `false/false/false` + `W_BODY_NOT_LOCAL`, sin miembros de descarga. |
| .05 | N | S/MIME cifrado ⇒ `true/false/false` + `W_BODY_UNREADABLE` con su texto; el `CallLog` no registra miembros de cuerpo ni de adjuntos. |
| .06 | N | S/MIME firmado ⇒ ídem con `signed`. |
| .07 | N | Item que no se puede abrir ⇒ `false/false/false` + `W_BODY_UNREADABLE`. |

#### OL-21 — `show`: adjuntos con el item ilegible

Requisitos: RF-03, RF-04 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Con `has_attachments` ⇒ `attachments: []` + `W_ATTACHMENTS_UNAVAILABLE`. |
| .02 | N | Sin adjuntos ⇒ `attachments: []` sin el warning. |

#### OL-22 — `show`: cabeceras

Requisitos: RF-03, PRD §11.3 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Cabeceras de transporte. |
| .02 | P | Correo interno sin cabeceras ⇒ From/To/Cc/Subject/Date/Message-ID sintetizadas. |

#### OL-23 — `show`: resolución del uid

Requisitos: RF-03, RF-25 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-23**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | un `EntryID` sin prefijo ⇒ `E_USAGE` con el prefijo obligatorio `expected '<driver>:<native_id>'` antes de conectar; un id corto en mayúsculas prefijado (`outlook:<id>`) ⇒ `E_USAGE` con `invalid uid part '<id>': expected a short id` y hint no vacío. |
| .02 | N | uid inválido con `pywin32` ausente ⇒ `E_USAGE` antes de conectar. |
| .03 | N | un uid cuyo `EntryID` resuelto no coincide con ningún store ⇒ `message uid … was not found` con el hint que remite a `excluded_stores`. |
| .04 | N | Item que no es correo ⇒ not found. |
| .05 | N | Item en una carpeta oculta ⇒ not found. |
| .06 | N | Store excluido identificado por `PR_RECORD_KEY` ⇒ `E_ACCOUNT_NOT_IN_SCOPE` con el motivo, sin abrir items del store. |
| .07 | P | Cuenta declarada, carpeta fuera de `mailbox_list` ⇒ éxito. |

#### OL-24 — `--text`, `--to` y `--cc` en Windows

Requisitos: RF-15 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .03 | N | `--text x --to y --since 1y` ⇒ `--to` no acota; una sola validación y un solo error `E_SCAN_TOO_LARGE` nombrando `--text` y `--to`. |
| .04 | N | `--to x --since 1y` con más candidatos que `[commands.search].max_scan` ⇒ `E_SCAN_TOO_LARGE`. |
| .05 | P | `--to x --since 1d` ⇒ ejecuta; `scan.mode = metadata`; `scan.candidates` = mensajes antes de aplicar `--to`; `scan.messages_read` = items abiertos; solo el mensaje devuelto con cuerpo legible lee sus cabeceras de transporte (1 lectura de `PR_TRANSPORT_MESSAGE_HEADERS`). |
| .06 | P | `--text` acotado ⇒ coincidencias en el cuerpo; `scan.mode = text`; cada candidato cuyo cuerpo se lee lee también sus cabeceras de transporte (3 lecturas, una por candidato legible). |
| .07 | P | `--text x --to y --since 1d` ⇒ `scan.candidates` = mensajes antes de aplicar `--to`; el filtro de destinatarios abre todos los items pero solo el que coincide lee su cuerpo y sus cabeceras de transporte (1 lectura). |

#### OL-25 — `new` en Windows

Requisitos: RF-01, RF-32 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | el estado guarda los uids cortos `outlook:<parte del uid>`. |
| .02 | N | Segunda corrida ⇒ no reemite. |
| .03 | P | Mensaje movido dentro de la ventana ⇒ `new` termina con exit 0 y lo emite con su nuevo uid. |
| .04 | N | Cuenta declarada excluida ⇒ `W_STORE_EXCLUDED` antes de `W_FIRST_RUN`. |

#### OL-26 — `doctor` en Windows

Requisitos: RF-23, RF-32 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `pywin32` falla ⇒ `outlook` `not evaluated: pywin32 failed`, `stores` y `readonly_strategy` `not evaluated: outlook failed`, y el `config` del plugin `ok=false` con `E_DEPENDENCY_MISSING`; exit 0. |
| .02 | N | Outlook cerrado ⇒ `outlook` `ok=false`, exit 0. |
| .03 | P | Sin bloques y `stores` fallido ⇒ `config` `ok=true` con `no config.toml (optional); 0 account block(s) declared (commands return W_NO_ACCOUNTS)`, `plugins: []` y sin contactar Outlook. |
| .04 | N | Cuenta declarada excluida ⇒ `W_STORE_EXCLUDED` en `warnings`; el `config` del plugin sigue `ok=true` y una cuenta solo excluida deja `0 account block(s) declared` en su detalle. |

#### OL-28 — Campos neutros

Requisitos: RF-28 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `is_aggregate` siempre `false`. |
| .02 | P | Las etiquetas de cuenta salen del perfil; la propiedad retirada de disponibilidad de etiquetas no existe. |

#### OL-37 — `PR_CONVERSATION_ID` en Outlook

Requisitos: RF-68, AC-82, AC-84 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-37**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `query()` lee `PR_CONVERSATION_ID` (16 bytes, incluido `memoryview`) desde `Folder.GetTable` y devuelve 32 caracteres hexadecimales en mayúsculas en `row["conversation_id"]`, sin abrir ningún ítem (`GetItemFromID` con 0 llamadas). |
| .02 | P | `find_message()` lee `PR_CONVERSATION_ID` con `PropertyAccessor.GetProperty` y devuelve el mismo hexadecimal en mayúsculas que `query()`. |
| .03 | B | Ítem sin `PR_CONVERSATION_ID` (`None` o `MAPI_E_NOT_FOUND`) o con binario vacío (`b""`) devuelve `conversation_id: None` en `query()` y `find_message()`. |
| .04 | N | Ningún miembro nuevo se añade a `outlook_com.py` y el doble no registra mutaciones ni llamadas prohibidas al leer `PR_CONVERSATION_ID`. |

#### OL-43 — Tope de bytes en `search` sobre Outlook

Requisitos: RF-94, RF-108, AC-110, AC-166, AC-167 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-43**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --max-bytes N` sobre el doble de Outlook con acentos y emojis, sin `--compact` y con `--compact`: JSON válido, bytes UTF-8 en `stdout` con el LF final `≤ N`, `truncated: true`, `next_cursor` presente, `W_RESULTS_TRUNCATED` y `hint` literal de `--max-bytes`; `--compact` entrega al menos tantas filas como la salida indentada. |
| .02 | P | Paginación en Outlook encadenando `--cursor` con el `next_cursor` entrega todas las páginas sin duplicados ni omisiones. |

#### OL-44 — Filtros de exclusión en `search` sobre Outlook

Requisitos: RF-95, AC-117, AC-118, AC-120 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-44**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --not-from` en Outlook: subcadena, comodín, sin mayúsculas ni acentos, repetición OR y combinación con `--from`. |
| .02 | P | `search --not-subject` en Outlook: términos separados por espacios en AND y repetición OR. |
| .03 | P | `search --since 2w --to ana --not-from jira` no abre los items de `jira`, y `scan.candidates` y `scan.messages_read` no los cuentan. |
