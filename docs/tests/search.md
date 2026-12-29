# Búsqueda y lectura sobre Apple Mail

#### UT-SR-01 — Comodines y acentos

Requisitos: RF-08, RF-09, RF-10 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Subcadena sin comodines. |
| .02 | P | `*factura*`. |
| .03 | P | `factura*` ⇒ coincide en cualquier posición del texto (patrón sin ancla). |
| .04 | P | `?actura`. |
| .05 | P | `FACTURA` ⇒ coincide (sin mayúsculas). |
| .06 | P | `fáctura` ⇒ coincide con `factura` (sin acentos). |
| .07 | P | `[`, `.` y `(` se tratan como literales. |

#### UT-SR-02 — Términos de filtro

Requisitos: RF-08, RF-09, RF-10 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `--subject "*a* *b*"` ⇒ a AND b. |
| .02 | N | `--text "reserva confirmada"` con "confirmada … reserva" ⇒ no coincide. |
| .03 | N | `--from`, `--to` y `--cc` `"Perez Juan"` con "Juan Perez" ⇒ no coincide. |

#### UT-SR-03 — Acotamiento de `--text` en macOS

Requisitos: RF-15, RF-96 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .04 | P | `--text x --to y --since 3y` ⇒ ejecuta; `scan.candidates` cuenta los mensajes tras `--to`. |
| .05 | B | Candidatos == `max_scan` ⇒ ejecuta. |
| .06 | B | Con varios drivers, `max_scan` se compara con la suma de los candidatos de todos ellos. |

#### UT-SR-04 — `--include-mailbox`

Requisitos: RF-13 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Carpeta inexistente ⇒ `E_MAILBOX_NOT_FOUND`, hint con las carpetas de todas las cuentas declaradas. |
| .02 | P | `--include-mailbox` resuelve la carpeta dentro de su propio driver. |

#### UT-SR-05 — `body` en `search`/`new`

Requisitos: RF-04, RF-05 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `.emlx` que no se puede abrir (`PermissionError` simulado) ⇒ `false/false/false` + `W_BODY_UNREADABLE`. |
| .02 | N | Ruta no resoluble ⇒ ídem. |
| .03 | N | Mensaje sin carpeta ⇒ ídem. |
| .04 | N | Corrupto recuperable ⇒ `true/true/false` + `W_EMLX_CORRUPT`. |
| .05 | N | S/MIME cifrado ⇒ `true/false/false` + `W_BODY_UNREADABLE: S/MIME encrypted content is not supported`, sin `W_EMLX_CORRUPT`. |
| .06 | N | S/MIME firmado ⇒ ídem con `signed`. |
| .07 | B | Cuerpo de 200 y de 201 caracteres ⇒ `body.truncated` `false` y `true`. |
| .08 | N | HTML sin texto ⇒ `available=true`, `readable=true`, `snippet: ""` y `W_HTML_NO_TEXT`. |

#### UT-SR-06 — Etiquetas no disponibles

Requisitos: PRD §15.2 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search` ⇒ `W_ACCOUNT_LABELS_UNAVAILABLE` con el detalle del plugin (comprobado por código). |
| .02 | P | `show` ⇒ ídem con el detalle del plugin. |
| .03 | P | Primera corrida de `new` ⇒ `W_ACCOUNT_LABELS_UNAVAILABLE` y `W_FIRST_RUN` al final. |

#### UT-SR-07 — Primera corrida de `new`

Requisitos: RF-01, RF-02 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | B | Mensaje exactamente en `D − lookback` ⇒ incluido. |
| .02 | B | Mensaje un segundo antes ⇒ excluido. |
| .03 | B | Alcance con un solo mensaje ⇒ lo emite. |
| .04 | B | `--limit` menor que la ventana ⇒ los `--limit` más recientes, en orden ascendente. |
| .05 | N | `--peek` ⇒ emite y no escribe estado. |
| .06 | P | Sin `--peek` ⇒ `cursors[driver].current` en el último emitido y `emitted_uids` en el anillo del driver; sin `last_uid` en la salida. |
| .07 | B | Cuentas declaradas sin mensajes ⇒ `count: 0`, `W_FIRST_RUN`, sin estado. |
| .08 | B | Sin cuentas declaradas ⇒ solo `W_NO_ACCOUNTS` (sin `W_FIRST_RUN`), sin estado. |
| .09 | P | `lookback = "1h"` ⇒ `W_FIRST_RUN` con `1h`. |

#### UT-SR-08 — Lookback

Requisitos: RF-01 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Cada corrida usa `[commands.new].lookback` de la config actual, aunque el estado guarde otro, y lo guarda en `cursors[driver].lookback_seconds`. |

#### UT-SR-09 — Fechas inválidas

Requisitos: RF-01, RNF-08 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Fecha nula en la primera corrida ⇒ no entra. |
| .02 | B | Fecha 0 ⇒ no entra. |
| .03 | N | Fecha 1e20 ⇒ no entra. |
| .04 | N | En corridas siguientes ⇒ no entran ni mueven el cursor. |
| .05 | P | `search` las muestra con `date_received: null` y no aborta. |

#### UT-SR-10 — Fechas futuras en `new`

Requisitos: RF-01 · Archivo: `tests/test_search.py`

Reloj inyectado.

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Primera corrida ⇒ no entra ni cuenta como "el más reciente". |
| .02 | N | Corrida siguiente ⇒ no entra ni mueve el cursor. |
| .03 | P | Cuando deja de ser futura ⇒ entra en esa corrida. |
| .04 | B | Fecha igual al momento de la corrida ⇒ entra. |
| .05 | P | `search` y `show` la muestran con su fecha. |

#### UT-SR-11 — `show` y alcance

Requisitos: RF-03 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | uid de una cuenta declarada en una carpeta de `mailbox_list` ⇒ éxito, con la fila mínima en su orden; con `--fields all`, los campos de §12.4 en el suyo (con `conversation_id` tras `message_id`). |
| .02 | P | uid de una cuenta declarada fuera de `mailbox_list` ⇒ éxito. |
| .03 | N | Sin cuentas declaradas ⇒ `E_ACCOUNT_NOT_IN_SCOPE`. |
| .04 | N | uid inexistente ⇒ `E_USAGE` `message uid … was not found`. |
| .05 | N | uid de un mensaje borrado ⇒ ídem. |
| .06 | N | `[scope]` con una cuenta desconocida ⇒ el mismo error que `search`, aunque el mensaje no esté en esa cuenta. |
| .07 | N | `mailbox_list` con una carpeta inexistente ⇒ `E_MAILBOX_NOT_FOUND`. |
| .08 | B | Cuerpo de 20.000 y de 20.001 caracteres ⇒ `body_truncated` `false` y `true`, sin `W_BODY_TRUNCATED`. |

#### UT-SR-12 — `show`: adjuntos con cuerpo ilegible

Requisitos: RF-03, RF-04 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `.emlx` ausente con adjuntos en el `Envelope Index` ⇒ nombres del índice + `W_ATTACHMENTS_UNAVAILABLE`. |
| .02 | N | S/MIME firmado sin fila en `attachments` ⇒ `attachments: []`, sin los adjuntos del MIME ni `W_ATTACHMENTS_UNAVAILABLE`. |

#### UT-SR-13 — Consultas con la base bloqueada

Requisitos: PRD §17 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | B | Consulta de `search.py` bloqueada una vez ⇒ éxito tras un reintento a los 100 ms. |
| .02 | N | Bloqueo persistente ⇒ `E_CLIENT_BUSY`, exit 5, hint no vacío. |
| .03 | N | Catálogo de carpetas bloqueado (`store.py:572-580`) ⇒ `E_CLIENT_BUSY`. |

#### UT-SR-14 — INBOX

Requisitos: RF-07 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `inbox` de primer nivel en minúsculas ⇒ INBOX. |
| .02 | N | `Proyectos/Inbox` ⇒ no es INBOX, ni en `is_inbox` ni en el alcance. |

#### UT-SR-15 — Dedupe

Requisitos: RF-06 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Duplicado en una carpeta normal y un buzón agregado ⇒ canónico la carpeta normal. |
| .02 | B | `global_message_id` 0 ⇒ único, `duplicate_count: 1`. |

#### UT-SR-16 — Referencias de carpeta entre cuentas

Requisitos: RF-13, PRD §15.3 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Con `Proyectos/Inbox` en la cuenta, `INBOX` ⇒ la bandeja de la cuenta. |
| .02 | P | `--include-mailbox` se resuelve en el orden de los bloques: `INBOX` con dos cuentas declaradas ⇒ la de la primera. |
| .03 | P | Path o URL exactos que coinciden con el nombre de otra carpeta ⇒ gana el path o la URL, cada uno. |
| .04 | P | Dos carpetas con el mismo nombre en paths distintos ⇒ la primera de `mailboxes`. |

#### UT-SR-17 — Orden canónico de campos

Requisitos: RF-28, PRD §12.5 · Archivo: `tests/test_search.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Las claves de cada fila de `search` sobre el store sintético son exactamente `SEARCH_ROW_FIELDS`, en ese orden. |
| .02 | P | Con `--fields all`, las claves del mensaje de `show` son exactamente `SHOW_FIELDS`, en ese orden, sobre el store sintético y sobre el doble de Outlook. |

#### UT-SR-18 — Uid completo en los warnings de Apple Mail

Requisitos: AC-91 · Archivo: `tests/test_search.py`

**Tabla: Casos de UT-SR-18**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `show` de los mensajes S/MIME cifrado y firmado del fixture: `W_BODY_UNREADABLE: S/MIME encrypted content is not supported in apple_mail:<uid>` y `W_BODY_UNREADABLE: S/MIME signed content is not supported in apple_mail:<uid>`, literales. |
| .02 | P | `search --fields snippet` y `new --fields snippet` que entregan esos mensajes: los mismos textos. |
| .03 | P | Un mensaje cuyo HTML no da texto: `W_HTML_NO_TEXT: HTML body produced no plain text in apple_mail:<uid>` en `show`, `search --fields snippet` y `new --fields snippet`. |
| .04 | P | Un mensaje sin `.emlx`: `W_EMLX_MISSING: no .emlx file for uid apple_mail:<uid>` en `show`, `search --fields snippet` y `new --fields snippet`. |
| .05 | P | Un `.emlx` corrupto y uno que no se puede leer, en `show`, `search --fields snippet` y `new --fields snippet`: cada `W_EMLX_CORRUPT` y `W_BODY_UNREADABLE` nombra `apple_mail:<uid>` una sola vez y no contiene `uid <n>` con la parte nativa sola. |
| .06 | P | `show` de un mensaje con cuerpo ilegible y nombres de adjuntos en el `Envelope Index`: `W_ATTACHMENTS_UNAVAILABLE: attachment names come from the envelope index; the message body could not be read in apple_mail:<uid>`. |
| .07 | B | `show <n>` con el uid legado: los warnings nombran `apple_mail:<n>`. |
| .08 | B | Un warning de driver que nombra `uid 831430` en el mensaje `83143` no se reescribe como ese uid: conserva su texto y termina en ` in apple_mail:83143`. |
| .09 | N | Los warnings de la llamada (`W_ACCOUNT_LABELS_UNAVAILABLE` sin `Accounts4.sqlite`, `W_NO_ACCOUNTS`) no llevan uid; los de contenido (`W_EXTERNAL_LINKS … in apple_mail:<uid>`) no cambian. |
| .10 | P | `search --text <término> --fields snippet` cuyo escaneo lee un `.emlx` corrupto de una fila que no coincide: la fila no se entrega y no se emite `W_EMLX_CORRUPT`; los avisos de uid de filas entregadas se cubren en `UT-SR-30.11`. |

#### UT-SR-20 — Corte de citas en `show`, `search` y `new`

Requisitos: RF-91, AC-93, AC-96, AC-97, AC-99, AC-101, AC-102 · Archivo: `tests/test_search.py`

**Tabla: Casos de UT-SR-20**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `show` de una respuesta HTML con `divRplyFwdMsg` devuelve `Yes. [quoted text omitted: N chars]` y `quoted_chars: N`; con `--keep-quoted`, el cuerpo completo y `quoted_chars: 0`. |
| .02 | P | `search --fields snippet,body` y `new --fields snippet,body` calculan el `snippet` sobre el cuerpo cortado y entregan `body.quoted_chars`; con `--keep-quoted`, el cuerpo completo y `0`; el cursor de `new` (`cursors[driver]`) avanza igual. |
| .03 | P | Cuatro respuestas con 100 caracteres propios y 30.000 citados caben las cuatro en `show` con `body_truncated: false`; con `--keep-quoted` entrega tres con `body_truncated: true` y la cuarta va a `not_delivered[]`. |
| .04 | B | Un cuerpo no disponible o no legible da `quoted_chars: 0`, y un cuerpo que solo es cita sale completo con `quoted_chars: 0`. |
| .05 | B | Un cuerpo con 19.990 caracteres propios, una cita y más texto propio da un `body_text` que termina antes del marcador, `body_truncated: true` y `quoted_chars` igual a la longitud de la cita. |
| .06 | P | `show` corta en un `<hr>` con bloque de cabeceras cuando hay prueba de respuesta y no corta sin ella, y deja completo un reenvío por prefijo de asunto o por marca de reenvío con `quoted_chars: 0`. |

#### UT-SR-21 — Tope de bytes en `search` y `new`

Requisitos: RF-94, RF-14, RF-72, RF-82, RF-108, AC-110, AC-111, AC-113, AC-115, AC-166, AC-167 · Archivo: `tests/test_search.py`

**Tabla: Casos de UT-SR-21**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --max-bytes N` con acentos y emojis, sin `--compact` y con `--compact`: JSON válido, bytes UTF-8 en `stdout` con el LF final `≤ N`, filas completas, `truncated: true`, `count` igual a las filas entregadas, `W_RESULTS_TRUNCATED: <n> more message(s) omitted by --max-bytes` y `hint` literal `pass --cursor with next_cursor to continue, or narrow the filters / raise --max-bytes`; con el mismo `N`, `--compact` entrega al menos tantas filas como la salida indentada. |
| .02 | P | Repetir `search` con el `next_cursor` del `hint` entrega la página siguiente sin duplicados ni omisiones hasta agotar las coincidencias; la última página no incluye `next_cursor`. |
| .03 | P | `W_RESULTS_TRUNCATED` va tras los warnings de alcance y antes de los de mensaje; las filas omitidas no emiten warnings de mensaje y `printed_messages` recibe solo las filas entregadas. |
| .04 | B | Cuando `--max-bytes` no omite ninguna fila de la página de `--limit`, se mantienen `truncated`, `warnings[]` y `hint` de RF-14, tanto si `--limit` truncó como si no. |
| .05 | B | Varios mensajes con el mismo `date_received`: el corte por `--max-bytes` es fila a fila, sin retroceder al segundo anterior, y la página pedida con `--cursor` entrega las filas restantes sin omisiones ni duplicados. |
| .06 | B | Corte dentro de un segundo con varias filas: la página entrega solo las filas que caben en `N` (prefijo del orden total) y no el bloque completo del segundo. |
| .07 | B | Corte sobre filas con `date_received: null`: corta fila a fila (al menos 1) y el `hint` es el literal de `--max-bytes` de RF-108. |
| .08 | P | `new --max-bytes N` con cursor guardado: entrega los más antiguos que quepan en `≤ N` bytes UTF-8 con el LF final, avanza cursor y anillo solo hasta el último entregado (sin `--peek`), `printed_messages` recibe solo las filas entregadas, las omitidas no emiten warnings de mensaje y la corrida siguiente entrega los restantes sin omisiones ni duplicados. |
| .09 | P | `new --max-bytes N` en primera corrida sin cursor: entrega los más recientes de la ventana que quepan en `≤ N` bytes en orden ascendente, con `W_RESULTS_TRUNCATED` antes de `W_FIRST_RUN` y el `hint` literal de RF-94. |
| .10 | B | `new --max-bytes N --limit L` con `len(merged) > L` y `--max-bytes` recortando aún más: `<n>` cuenta todos los mensajes nuevos no entregados, incluidos los que excedían `--limit`. |
| .11 | B | `new --max-bytes N` grande que no omite mensajes de la página de `--limit`: mantiene `truncated`, `warnings[]` y `hint` de RF-14. |
| .12 | B | Primera fila de `search` mayor que `N` (y primera corrida de `new`): se entrega completa y las restantes quedan omitidas con `truncated: true`. |
| .13 | B | Primera corrida de `new --max-bytes 4096` cuyo mensaje más reciente supera `N`: se entrega completo y en último lugar, `count` es 1 y `W_RESULTS_TRUNCATED: <n> more message(s) omitted by --max-bytes` cuenta los omitidos. |

#### UT-SR-22 — Tope de bytes en `show`

Requisitos: RF-94, RF-90, RF-72, AC-114, AC-115 · Archivo: `tests/test_search.py`

**Tabla: Casos de UT-SR-22**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `show` con varios uids y `--max-bytes N`, con y sin `--compact`: entrega los mensajes iniciales con tamaño UTF-8 en `stdout` (con el LF final) `≤ N`, pone el uid que desborda y todos los posteriores en `not_delivered[]`, no emite ningún warning nuevo por el corte y no emite los warnings de mensaje del uid que desbordó. |
| .02 | P | Los uids posteriores al que desbordó no se leen del backend (contadas las llamadas a `find_message` y `load_body`). |
| .03 | P | Convivencia con el tope de 60.000 caracteres: con `--max-bytes` grande y cuerpos de más de 60.000 caracteres corta el tope de 60.000; con `--max-bytes` pequeño y cuerpos cortos corta `--max-bytes`. |
| .04 | P | `show --fields headers --max-bytes N`, sin `body_text` en la salida: corta `--max-bytes` y pasa el resto a `not_delivered[]`. |
| .05 | B | Con al menos un mensaje ya en `messages[]`, un uid fallido siguiente cuya entrada en `failed[]` haría superar `N` pasa a `not_delivered[]` en lugar de `failed[]` y todos los uids posteriores pasan a `not_delivered[]` sin leerse. |
| .06 | B | Primer mensaje legible mayor que `N`, incluso tras un fallo previo en `failed[]`, se entrega completo en `messages[]` y los uids posteriores van a `not_delivered[]`. |
| .07 | B | Un warning de llamada que solo aparece con un mensaje candidato (no estaba en los anteriores) cuenta en la medición: si hace superar `N`, ese uid y los posteriores pasan a `not_delivered[]` y la respuesta escrita no supera `N`. |

#### UT-SR-23 — Filtros de exclusión en el núcleo de `search` y en el fixture nativo de Apple Mail

Requisitos: RF-95, RF-15, AC-117, AC-118, AC-119, AC-120, AC-121 · Archivo: `tests/test_search.py`

**Tabla: Casos de UT-SR-23**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `--not-from` descarta por subcadena y comodines, sin distinguir mayúsculas ni acentos, sobre el nombre visible y la dirección del remitente. |
| .02 | P | `--not-from a --not-from b` descarta ambos (OR) y `--not-from "Salazar, Ariel"` es un solo patrón. |
| .03 | P | `--from example --not-from jira` devuelve solo los de `example` no excluidos; `--from jira --not-from jira` devuelve 0. |
| .04 | P | `--not-subject "weekly report"` descarta los asuntos con ambos términos y mantiene los que solo tienen uno. |
| .05 | P | `--not-subject "jira*" --not-subject statuspage` descarta cualquiera de los dos (OR) y `--not-subject "weekly report" --not-subject statuspage` no se aplana en AND. |
| .06 | P | Un asunto con un carácter invisible (U+200B) dentro de `statuspage` se descarta (A2). |
| .07 | P | Con 10 mensajes y 4 excluidos: `--limit 3` devuelve 3 no excluidos, sin límite devuelve 6 con `count: 6` y `--count` devuelve `count: 6`. |
| .08 | P | `--group-by from` sin grupos de remitentes excluidos, suma de `count` igual a 6 y, con `--limit` menor, `W_RESULTS_TRUNCATED` cuenta solo los no excluidos que faltan. |
| .09 | P | Con `--max-bytes`, el corte se hace sobre las filas no excluidas. |
| .10 | B | Cuando todas las filas quedan excluidas: `count: 0`, `hint` de RF-76 y exit 0. |
| .12 | P | `search --text factura --since 2w --not-from jira` no lee el cuerpo de los excluidos y `scan.candidates` y `scan.messages_read` no los cuentan. |
| .13 | B | Con `[commands.search].max_scan` menor que los candidatos sin la exclusión y no menor que los que quedan con ella, no da `E_SCAN_TOO_LARGE`. |
| .14 | B | `--not-from ""`, `--not-subject "   "` y `--not-from "\u200b"` devuelven los mismos mensajes que sin esas opciones, con exit 0. |
| .15 | P | Sobre el fixture nativo de Apple Mail: `--not-from` descarta por dirección y por nombre visible, `--not-subject` descarta por los términos en AND y la combinación con `--from` conserva el AND; las demás filas se mantienen. |

#### UT-SR-24 — Tope `[commands.search].max_age` en el núcleo de `search`

Requisitos: RF-96, RF-15, AC-124, AC-125, AC-128 · Archivo: `tests/test_search.py`

**Tabla: Casos de UT-SR-24**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Default `"1y"` sin `config.toml`: `--since 3mo` y `--since 1y` pasan. |
| .02 | N | Default `"1y"`: `--since 366d`, `--since 2y` y `--since 2020-01-01` ⇒ `E_TIME_OUT_OF_RANGE` (exit 4) nombrando `--since` y `[commands.search].max_age`. |
| .03 | N | `--since 1mo --until 2020-01-01` (o `--until 2y`) ⇒ `E_TIME_OUT_OF_RANGE` (exit 4) nombrando `--until` y `[commands.search].max_age`. |
| .04 | N | Con `E_TIME_OUT_OF_RANGE`, el driver y el store nunca se abren. |
| .05 | B | Con `[commands.search].max_age = "3mo"`: `--since 90d` y `--since 3mo` pasan; `--since 91d` y `--since 4mo` ⇒ `E_TIME_OUT_OF_RANGE`. |
| .06 | P | Con `[commands.search].max_age = "none"` o `"NONE"`: `--since 10y` y `--since 2000-01-01` pasan. |
| .07 | N | `--since foo` sigue dando `E_BAD_TIME` (exit 2) antes de leer `config.toml`. |
| .08 | P | `search --text factura --since 2w` sin otro filtro no da `E_UNBOUNDED_SCAN` y sigue dando `E_SCAN_TOO_LARGE` (exit 4) si supera `[commands.search].max_scan`. |

#### UT-SR-25 — Filtro disyuntivo de cuerpo `text_any` en el núcleo de `search`

Requisitos: RF-97, RF-09, RF-15, AC-129, AC-130, AC-131, AC-132 · Archivo: `tests/test_search_text_any.py`

**Tabla: Casos de UT-SR-25**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `text_any=("password", "contrase")` devuelve mensajes con uno, otro o ambos en una sola pasada (`scan.mode == "text"`, cada candidato leído como mucho una vez). |
| .02 | P | Subcadena, comodines `*`/`?`, sin anclar, insensible a mayúsculas y acentos (NFKD), A2 (invisibles) y HTML visible, con paridad exacta con `--text`; A3 por la misma ruta de cuerpo que `--text` (el texto citado lo cubre la suite de `--text`), sin A4. |
| .03 | P | Comportamiento idéntico sobre el doble de Outlook (Windows) en una sola pasada. |
| .04 | P | Comportamiento idéntico con un driver de plugin externo en una sola pasada. |
| .05 | P | `text=("admin.webcasts.com",)` + `text_any=("password", "contrase", "login")` exige todos los de `text` y al menos uno de `text_any`; descarta los que solo cumplen uno de los dos grupos. |
| .06 | P | Coherencia con `--count`, `--group-by` y deduplicación (se aplica antes de deduplicar, agrupar y contar). |
| .07 | P | Coherencia con `--limit` y `--max-bytes` (corte sobre los ya filtrados, con `cached_bodies=True` evitando relectura al renderizar `snippet`/`body`). |
| .08 | B | `text_any=("",)` / `("   ",)` / `("\u200b",)` se ignoran sin leer cuerpos (`scan.mode == "metadata"`, `scan.messages_read == 0`). |
| .09 | B | `text_any=("", "login")` filtra por `"login"` (`scan.mode == "text"`). |
| .10 | N | Mensaje con cuerpo `available=False` o `readable=False` no coincide con `text_any`. |
| .11 | N | Candidatos > `[commands.search].max_scan` con solo `text_any` ⇒ `E_SCAN_TOO_LARGE` (exit 4) nombrando `--text-any` y sin leer cuerpos (`opens_recipients` falso y verdadero). |
| .12 | N | Candidatos > `[commands.search].max_scan` combinando `text` + `text_any` (y `--to`/`--cc` cuando abren ítems) ⇒ `E_SCAN_TOO_LARGE` nombrando todas las banderas activas sin leer cuerpos. |
| .13 | B | Mensajes descartados por `--not-from` o `--not-subject` no cuentan contra `max_scan` ni se leen sus cuerpos. |

#### UT-SR-26 — Motor de contexto de coincidencia (`matches.py`) y rangos de cita

Requisitos: RF-98, AC-135, AC-136, AC-137 · Archivo: `tests/test_matches_engine.py`

**Tabla: Casos de UT-SR-26**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Coincidencia simple; orden exacto de claves `("pattern", "in", "text", "hits")`; `pattern` saneado con A2. |
| .02 | P | Comodines envolventes (`*admin.webcasts.com*`) centran la ventana en la coincidencia real sin absorber la línea. |
| .03 | P | Comodines internos (`portal*webcasts`, `?`) no codiciosos (`*?`) y `hits` exactos no solapados. |
| .04 | B | Mapeo de índices con acentos, combinantes y expansiones NFKD/`casefold` (`ß`, `ﬁ`) ubica la ventana en el original saneado y cuenta `hits` exactos. |
| .05 | B | Ventana ~80 antes / ~120 después, una línea, espacios colapsados, límites de palabra sin recortar la coincidencia, `…` solo en extremos omitidos. |
| .06 | P | Múltiples patrones preservan orden, cada uno con su ventana y `hits`. |
| .07 | B | Patrón solo de comodines (`*`, `**`) termina determinista con `hits: 1` sin bucle infinito. |
| .08 | B | Caracteres invisibles (A2) en texto y patrón no impiden localizar la coincidencia. |
| .09 | P | `in: "quoted"` cuando la primera coincidencia cae en un tramo omitido por `strip_quoted_text`. |
| .10 | P | `in: "body"` en texto propio aunque también aparezca en cita posterior. |
| .11 | P | `in: "body"` en reenviado (`FW:`/`Fwd:`) o con marca de reenvío que `strip_quoted_text` conserva íntegro. |
| .12 | P | `in: "body"`/`"quoted"` en texto plano de driver externo (`internal=False`). |
| .13 | P | Modos de URL `neutralize`/`keep`/`strip` en `matches[].text` y textos crudos previos a A4 para señales A5. |
| .14 | B | URL que cruza el borde izquierdo o derecho de la ventana no se parte. |
| .15 | P | Regresión de `output.strip_quoted_text`, `make_snippet` y `truncate_body` tras la extracción preservando comportamiento. |

#### UT-SR-27 — `--matches` en `search` extremo a extremo (macOS, Windows, plugin)

Requisitos: RF-98, AC-134, AC-135, AC-136 · Archivo: `tests/test_search_matches.py`

**Tabla: Casos de UT-SR-27**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Apple Mail: `search --text ... --matches` devuelve `matches` al final de cada fila con `pattern`, `in`, `text`, `hits`. |
| .02 | P | Outlook (doble): mismo contrato y formato de `matches[]`. |
| .03 | P | Plugin externo (doble): mismo contrato sin cambios en el protocolo de drivers. |
| .04 | P | Múltiples `--text` preservan orden; valores vacíos o invisibles se ignoran y `matches[]` solo contiene patrones efectivos. |
| .05 | P | `scan.messages_read` idéntico con y sin `--matches`; no calcula ventanas sobre filas excluidas por `--limit`. |
| .06 | N | Sin `--matches`, la clave `matches` no aparece en las filas. |
| .07 | P | Comodines (`*...*`, `a*b`) y NFKD/`casefold` (`ß`, `ﬁ`, acentos) extremo a extremo. |
| .08 | P | Coincidencia solo en cita ⇒ `in: "quoted"`; texto propio o reenviado `FW:` ⇒ `in: "body"`; idéntico con y sin `--keep-quoted`. |

#### UT-SR-28 — URLs, seguridad y combinación de `--matches` en `search`

Requisitos: RF-98, AC-137, AC-139 · Archivo: `tests/test_search_matches.py`

**Tabla: Casos de UT-SR-28**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | URLs en `matches[].text` respetan `neutralize` (defecto), `keep`, `strip`/`--strip-links`, sin partir URLs en los bordes. |
| .02 | P | HTML con contenido oculto + `--matches` emite `W_HIDDEN_CONTENT` aunque no se pida `snippet`/`body`. |
| .03 | P | URL en texto citado dentro de `matches[].text` dispara las señales de enlaces (A5) sin `--keep-quoted`. |
| .04 | P | `--matches` preserva el orden de resultados y no altera qué mensajes coinciden. |
| .05 | P | `--group-by` + `--matches` añade `matches` a cada fila de `groups[].messages[]`. |
| .06 | B | `--max-bytes` contabiliza el tamaño UTF-8 de `matches[]` y recorta filas completas antes de exceder el presupuesto. |

#### UT-SR-29 — Validación previa de `--matches` (`E_USAGE`)

Requisitos: RF-98, AC-138 · Archivo: `tests/test_search_matches.py`

**Tabla: Casos de UT-SR-29**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `search --since 1w --matches` sin `--text` ⇒ `E_USAGE` (exit 2) sin abrir store ni crear home. |
| .02 | N | `--text ""` o `--text "\\u200b"` con `--matches` ⇒ `E_USAGE` (exit 2) sin abrir store. |
| .03 | N | `--text foo --matches --count` ⇒ `E_USAGE` (exit 2) sin abrir store. |
| .04 | N | `--matches` en `new`, `show`, `attachment`, `mailboxes` y `doctor` ⇒ `E_USAGE` (exit 2). |
| .05 | N | `--fields match` y `--fields matches` ⇒ `E_USAGE` (exit 2). |
| .06 | N | `search --fields all` (con `--text` sin `--matches`) no incluye la clave `matches`. |
| .07 | P | `search --help` incluye `--matches` con el texto literal del contrato. |

#### UT-SR-30 — Aviso `W_COSTLY_SCAN` en las variantes de `search`

Requisitos: RF-99, RF-100, AC-140, AC-141, AC-142, AC-144 · Archivo: `tests/test_warnings_search.py`

**Tabla: Casos de UT-SR-30**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | B | `search --text` plano con 150 cuerpos leídos emite `W_COSTLY_SCAN` con el texto exacto; con 149 lecturas y menos de 3000 ms no lo emite. |
| .02 | B | `duration_ms >= 3000` emite el aviso con los segundos redondeados a un decimal; con 2999 ms no lo emite. |
| .03 | P | `--group-by` y `--count` emiten el aviso al superar cualquiera de los dos umbrales. |
| .04 | B | Orden `scope_warnings` → `W_RESULTS_TRUNCATED` → `W_COSTLY_SCAN` → warnings de cuerpo, también con `--fields snippet` y `--max-bytes`. |
| .05 | N | `scan.mode == "metadata"` con duración sobre el umbral no emite el aviso. |
| .06 | N | `new`, `show`, `attachment`, `mailboxes` y `doctor` no emiten el aviso. |
| .07 | P | Paridad con Outlook en `search --text` sobre el umbral. |
| .08 | P | Paridad con un plugin externo en `search --text` sobre el umbral. |
| .09 | P | Dos invocaciones consecutivas emiten el aviso en ambas y no crean ni modifican estado ni historial en `~/.mailquery/`. |
| .10 | N | Añadir `[search.hints]` a `config.toml` falla con `E_CONFIG_INVALID` (exit 2). |
| .11 | P | Con `--text ... --fields body --limit 1`, solo la fila entregada aporta body-warnings; las omitidas no aparecen. |
| .12 | P | Con `--max-bytes`, solo las filas entregadas aportan body-warnings. |
| .13 | P | Con `--group-by` y `--max-bytes`, los grupos/filas omitidos no aportan body-warnings. |
| .14 | P | Una página completa conserva los body-warnings de todas las filas entregadas, sin suprimir ninguno. |

#### UT-SR-31 — Límites de `--limit` en `search` (`500`/`200`)

Requisitos: RF-109, AC-173 · Archivo: `tests/test_search_limits.py`

**Tabla: Casos de UT-SR-31**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | B | `search` solo de metadatos con `--limit 500` ⇒ exit `0` y devuelve hasta 500 filas. |
| .02 | B | `search` solo de metadatos con `--limit 501` ⇒ `E_USAGE` (exit `2`) en la validación previa, sin crear `~/.mailquery` ni abrir el store, nombrando `500` en `message` (`(max 500)`) y en `hint` (`1..500`). |
| .03 | B | `--text foo --limit 200` y `--text foo --limit 201` ⇒ 200 OK; 201 `E_USAGE` nombrando `200` en `message` (`(max 200)`) y en `hint` (`1..200`). |
| .04 | B | `--text-any a,b --limit 201` ⇒ `E_USAGE` nombrando `200` en `message` y en `hint`. |
| .05 | B | `--fields snippet`, `--fields body` y `--fields all` con `--limit 200` ⇒ exit `0`; con `--limit 201` ⇒ `E_USAGE` nombrando `200` en `message` y en `hint`. |
| .06 | B | `--text ""`, `--text-any "   "` o `--text "\u200b"` (sin términos efectivos) con `--limit 500` ⇒ permitido (`500`). |
| .07 | N | `commands.search.default_limit = 201` en `config.toml` sigue rechazándose con `E_CONFIG_INVALID` (`1..200`). |

#### UT-SR-32 — Cursor stateless en `search` (`--cursor` / `next_cursor`)

Requisitos: RF-108, RF-110, AC-166, AC-167, AC-168, AC-169, AC-170, AC-171, AC-172 · Archivo: `tests/test_search_cursor.py`

**Tabla: Casos de UT-SR-32**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --limit` truncado: `next_cursor` (`mqc1_` + base64url sin `=`) entre `truncated` y `hint`, `hint` literal de `--limit` sin duplicar el token; última página sin `next_cursor` y `hint: null`; página 1 con `count: 0` también omite `next_cursor`. |
| .02 | P | Página posterior con `--cursor` que devuelve `count: 0`: `truncated: false`, sin `next_cursor` y `hint: null`. |
| .03 | P | `--count` y `--group-by` (truncado a más de 100 grupos y no truncado) nunca incluyen `next_cursor`; combinarlos con `--cursor` o `--raw-cursor` devuelve `E_USAGE` (exit 2) en la validación previa. |
| .04 | P | `--max-bytes` corta fila a fila con `hint` literal de bytes; una primera fila mayor que `N` se entrega completa; una página que cabe entera no se trunca. |
| .05 | P | 12 mensajes en el mismo segundo con `--limit 3`: 4 páginas, `len(seen) <= 5` en todos los tokens, sin duplicados ni omisiones y sin `next_cursor` al final. |
| .06 | P | Pérdida parcial de ancla: sin `seen[-1]` pero con `seen[-2]` en `d`, la página siguiente recupera el corte desde `seen[-2]`. |
| .07 | P | `same_second` vacío: la página siguiente continúa limpiamente en `< d` sin error. |
| .08 | N | `same_second` no vacío sin ningún `uid` de `seen`: `E_USAGE` (exit 2). |
| .09 | P | Más de 5 filas con `date_received: null` paginan en varias páginas sin duplicados ni omisiones. |
| .10 | P | Empate multi-driver en el mismo segundo: el orden total `(date_received DESC, driver ASC, native_order_key DESC)` se conserva entre páginas. |
| .11 | P | `--max-bytes` + `--cursor` recorre varias páginas hasta agotar resultados sin duplicados ni omisiones. |
| .12 | N | Token mal formado, versión `2`, booleanos en `v`/`d`/`s`, `seen` vacío o con claves extra, JSON crudo sin `--raw-cursor` y `q` distinto ⇒ `E_USAGE` (exit 2); `q` es invariante ante `--fields`, `--limit`, `--max-bytes` y `--compact`. |
| .13 | P/N | `--since` relativo anclado por `s = int(since)` desde la página 1 aunque avance el reloj; `cursor.s` anterior a `now - max_age` ⇒ `E_TIME_OUT_OF_RANGE` (exit 4); `--raw-cursor` emite y acepta el JSON compacto. |
| .14 | P | `search --since 7d --cursor <token>` por la CLI con un `s` de hace unos dos años y `commands.search.max_age = "1y"` ⇒ exit `4` y `E_TIME_OUT_OF_RANGE`. |
| .15 | P | `_max_bytes_length` sobre una página de varios cientos de filas que no cabe entera: el número de veces que se construye el payload candidato no supera `ceil(log2(n - 1)) + 2` y la longitud entregada queda entre `1` y `n - 1` (búsqueda binaria, no escaneo lineal). |

[partición pendiente] Este archivo supera 300 líneas; se recomienda separar los grupos de filtros y coincidencias en un área propia.
