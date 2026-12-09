# Agrupación y recuento

#### UT-GRP-01 — `--group-by from`

Requisitos: AC-46, AC-49 · Archivo: `tests/test_group_count.py`

**Tabla: Casos de UT-GRP-01**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Un grupo por remitente (dirección en minúsculas) con su `count` y sus 5 mensajes más recientes, de más reciente a más antiguo, sin `from` en las filas. |
| .02 | P | Los grupos van ordenados por su mensaje más reciente. |
| .03 | B | `--limit 0` → `messages: []` en cada grupo y `count` correcto. |
| .04 | P | `--fields snippet` añade `snippet` a las filas de los grupos. |
| .05 | P | La deduplicación se aplica antes de agrupar (el duplicado Gmail/INBOX del store sintético cuenta una vez). |
| .06 | P | Con `[search].default_limit = 20` en la configuración, `--group-by from` sin `--limit` da 5 mensajes por grupo (RF-70: `default_limit` no aplica). |

#### UT-GRP-02 — Dos claves y fechas

Requisitos: AC-46, AC-50 · Archivo: `tests/test_group_count.py`

**Tabla: Casos de UT-GRP-02**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `--group-by domain,month` y `--group-by domain --group-by month` dan el mismo resultado: un grupo plano por combinación con mensajes, con `domain` y `month` en ese orden (ejemplo del PRD sección 12.5). |
| .02 | P | `day`, `week`, `month` usan la zona local (`output.LOCAL_ZONE` inyectada): un mensaje a las 02:00 UTC cae en el día anterior con UTC−4. |
| .03 | B | Semana ISO en el cambio de año: 2026-12-31 y 2027-01-01 → `2026-W53`; 2027-01-04 → `2027-W01`. |
| .04 | B | Mensajes sin fecha (nula, 0 o no representable) forman el grupo `null` de `day`/`week`/`month` y van al final; mensajes sin dirección del remitente, el grupo `null` de `from`/`domain`. |
| .05 | P | `mailbox` da la cadena `"<etiqueta>/<path>"` sin `mailbox` en las filas; `account` da la etiqueta (o el `uuid` sin etiqueta). |
| .06 | B | A igualdad de mensaje más reciente, los grupos se ordenan por sus claves ascendentes; un grupo sin fechas va después de los que tienen. |
| .07 | B | Remitente con una dirección sin `@`: `from` = la dirección en minúsculas y `domain` = `null`. |
| .08 | B | `--group-by domain,month` con dos grupos del mismo dominio, uno con `month: null`: el grupo con `null` va después de los grupos sin claves `null`, ordenado por claves ascendentes con `null` al final. |

#### UT-GRP-03 — Errores de `--group-by` y `--limit`

Requisitos: AC-50 · Archivo: `tests/test_group_count.py`

**Tabla: Casos de UT-GRP-03**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Tres claves, una repetida, una desconocida: `E_USAGE`, exit 2, con los mensajes y el hint literales (`valid keys: from, domain, mailbox, account, day, week, month, thread; at most two`). |
| .02 | N | `--limit 51` y `--limit -1` con `--group-by`: `E_USAGE` con el mensaje y el hint literales. |
| .03 | B | Los errores ocurren antes de crear el home y sin abrir el store. |
| .04 | B | `--limit 50` con `--group-by` es válido (hasta 50 mensajes por grupo). |
| .05 | N | D-24: `--group-by ""` y `--group-by from,` ⇒ `unknown key '' in --group-by`; `--group-by FROM` ⇒ `unknown key 'FROM' in --group-by`; `--group-by "from, month"` equivale a `--group-by from,month`. |

#### UT-GRP-04 — Más de 50 grupos

Requisitos: AC-51 · Archivo: `tests/test_group_count.py`

**Tabla: Casos de UT-GRP-04**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Con 53 remitentes: 50 grupos, `truncated: true`, hint `3 more group(s); refine the filters`, warning `W_RESULTS_TRUNCATED: 3 more group(s); refine the filters`; `count` es el total de mensajes de los 53 grupos. |
| .02 | B | Exactamente 50 remitentes: 50 grupos, `truncated: false`, sin `W_RESULTS_TRUNCATED`. |
| .03 | B | 51 remitentes: 50 grupos, `truncated: true`, `1 more group(s); refine the filters`. |

#### UT-GRP-05 — `--count`

Requisitos: AC-52, AC-58 · Archivo: `tests/test_group_count.py`

**Tabla: Casos de UT-GRP-05**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Respuesta con exactamente `ok`, `command`, `generated_at`, `content_notice`, `count`, `hint`, `warnings`, `scan`, en ese orden; `hint: null` con resultados. |
| .02 | P | Con 250 mensajes (plugin falso) el `count` es 250, sin el límite de 200 ni de `--limit`, y después de deduplicar. |
| .03 | P | Cero resultados → `count: 0`, hint de RF-76, exit 0. |
| .04 | N | `--count` con `--fields`, con `--group-by`, con `--limit` y con `--max-bytes` ⇒ `E_USAGE` con el mensaje `--count cannot be combined with --fields, --group-by, --limit or --max-bytes` y el hint literales. |
| .05 | N | `--count --text x --since 1y` con más candidatos que `[search].max_scan` ⇒ `E_SCAN_TOO_LARGE`; sin `--since` (obligatorio) ⇒ `E_USAGE`. |

#### UT-GRP-06 — `new` sin agrupación ni recuento

Requisitos: AC-53 · Archivo: `tests/test_group_count.py`

**Tabla: Casos de UT-GRP-06**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `new --group-by from` y `new --count` ⇒ `E_USAGE`, exit 2, y `state.json` no cambia (ni se crea si no existía). |

#### UT-GRP-07 — Lecturas

Requisitos: AC-46 · Archivo: `tests/test_group_count.py`

**Tabla: Casos de UT-GRP-07**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `--group-by` sin `--text`: ninguna extracción de cuerpo; cabeceras leídas solo de los mensajes emitidos (con `--limit 1`, una por grupo; con `--limit 0`, ninguna). |
| .02 | P | `--count` sin `--text`: ni cuerpos ni cabeceras; `scan.messages_read: 0` (Apple Mail y doble de Outlook, sin `--to`/`--cc`; el doble no abre ningún item). |
| .03 | P | `--group-by from --text <patrón>`: los cuerpos se leen para filtrar, los grupos solo contienen mensajes que cumplen el patrón y las filas no llevan `snippet` sin `--fields snippet`. |

#### UT-GRP-08 — `hint` de `search` sin resultados

Requisitos: AC-58 · Archivo: `tests/test_group_count.py`

**Tabla: Casos de UT-GRP-08**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | macOS, Windows y plugin: dos cuentas declaradas con solo INBOX → `no messages matched in 2 folder(s) of 2 account(s); run "mailquery mailboxes" to see other folders, or add --include-mailbox`. |
| .02 | P | `<n>` cuenta INBOX, `mailbox_list` y `--include-mailbox`; también con `--group-by` y con `--count`; una cuenta declarada sin ninguna carpeta cuenta como leída con 0 carpetas. |
| .03 | B | Una cuenta declarada cuyo store está excluido (`W_STORE_EXCLUDED`) no cuenta en `<m>` ni sus carpetas en `<n>`. |
| .04 | N | Sin cuentas leídas (ninguna declarada o todas excluidas) → `hint: null` y `W_NO_ACCOUNTS`. |
| .05 | N | Con resultados, `hint` como antes; `new` sin correo nuevo → `hint: null`. |
| .06 | B | El hint no contiene nombres de carpetas ni de cuentas, y la secuencia de llamadas al driver es la misma que la de la misma búsqueda sin calcular el hint (comparación del `CallLog` del doble y de las llamadas del plugin falso). |
| .07 | B | D-23: una cuenta con INBOX también en `mailbox_list` y una carpeta en `mailbox_list` y en `--include-mailbox` cuenta cada carpeta una vez (`<n>` = carpetas únicas por cuenta). |

#### UT-GRP-09 — Warnings con `--count` y `--group-by`

Requisitos: AC-54 · Archivo: `tests/test_group_count.py`

**Tabla: Casos de UT-GRP-09**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Con `--count`, solo warnings de alcance (`W_NO_ACCOUNTS`, `W_STORE_EXCLUDED`, `W_ACCOUNT_LABELS_UNAVAILABLE`), aunque los mensajes tengan URLs o fallos de autenticación (Apple Mail y plugin falso). |
| .02 | P | Con `--group-by`, `W_SENDER_AUTH_FAILED` de un mensaje emitido aparece; el conteo de URLs del cuerpo solo con `--fields snippet`. |

#### UT-GRP-10 — `content_notice` con cualquier opción

Requisitos: AC-39 · Archivo: `tests/test_group_count.py`

**Tabla: Casos de UT-GRP-10**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --count` y `search --group-by from` de éxito llevan `content_notice` tras `generated_at`. |

#### UT-GRP-11 — Agrupar por conversación (`--group-by thread`)

Requisitos: RF-70, AC-83 · Archivo: `tests/test_group_count.py`

**Tabla: Casos de UT-GRP-11**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --group-by thread` agrupa los mensajes por `conversation_id` (escalar `"apple_mail:<n>"`), ordena los grupos por su mensaje más reciente descendente y respeta `--limit` (5 por defecto, 0 a 50). |
| .02 | P | La combinación de dos claves (`--group-by account,thread` y `--group-by mailbox,thread`) funciona y conserva el orden de las claves. |
| .03 | B | Todos los mensajes con `conversation_id: null` forman un único grupo `"thread": null` al final de `groups[]`. |
| .04 | P | Con `--group-by thread --fields conversation_id` y `--group-by thread --fields all`, `conversation_id` se omite de las filas de `groups[].messages[]`. |
| .05 | P | Deduplicación antes de agrupar: un mensaje duplicado en dos carpetas se cuenta una sola vez en su grupo `thread`. |
| .06 | B | Más de 50 conversaciones trunca a 50 grupos con `truncated: true`, `W_RESULTS_TRUNCATED` y el `hint` de RF-70. |
| .07 | P | Mensajes recibidos (`INBOX`) y enviados (`Sent`, con `--include-mailbox`) que comparten `conversation_id` quedan reunidos en el mismo grupo `thread`. |

#### UT-GRP-12 — Agrupación `--group-by mailbox` como cadena

Requisitos: RF-70, RF-92, AC-107 · Archivo: `tests/test_group_count.py`

**Tabla: Casos de UT-GRP-12**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `groups[].mailbox` es la cadena `"<etiqueta>/<path>"`; a igualdad de fecha del mensaje más reciente, los grupos se ordenan ascendentemente por esa cadena. |
| .02 | P | `groups[].messages[]` omite `mailbox` incluso con `--fields mailbox` o `--fields all`; `mailboxes` sigue devolviendo `accounts[].mailboxes[]` sin cambios. |
| .03 | N | Con caracteres invisibles o de control y URLs en la etiqueta de la cuenta y en `name`/`path`/`url` de la carpeta, ni `groups[].mailbox` ni `accounts[].mailboxes.{name, path, url}` pasan por A2 ni por A4. |

#### UT-GRP-13 — Tope de bytes con `--group-by`

Requisitos: RF-94, RF-70, AC-112, AC-115 · Archivo: `tests/test_group_count.py`

**Tabla: Casos de UT-GRP-13**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --group-by from --max-bytes N` corta por grupo completo dentro de `≤ N` bytes UTF-8 con el LF final, mantiene `count` igual al total de mensajes coincidentes, devuelve `truncated: true`, `W_RESULTS_TRUNCATED: <n> more group(s) omitted by --max-bytes` y el `hint` literal sin `--until`, y omite los warnings y `printed_messages` de los grupos descartados. |
| .02 | B | Con más de 50 grupos y `--max-bytes N` que recorta a menos de 50, `<n>` cuenta todos los grupos no entregados, incluidos los que superaban 50. |
| .03 | B | `search --group-by from --max-bytes N` sin omitir ningún grupo de los ya armados mantiene `truncated`, `warnings[]` y `hint` de RF-70. |
| .04 | B | Primer grupo mayor que `N`: se entrega completo y los restantes quedan omitidos. |

#### UT-GRP-14 — Tope de `100` grupos en `--group-by`

Requisitos: RF-109, AC-174 · Archivo: `tests/test_search_limits.py`

**Tabla: Casos de UT-GRP-14**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | B | [pendiente] 100 grupos distintos en `--group-by from` ⇒ todos entregados y `truncated: false`. |
| .02 | B | [pendiente] 101 grupos distintos ⇒ entrega 100, `truncated: true` y `W_RESULTS_TRUNCATED: 1 more group(s); refine the filters`. |
| .03 | B | [pendiente] `--group-by from --limit 50` (máximo por grupo) OK; `--limit 51` ⇒ `E_USAGE` (sin cambio). |
| .04 | B | [pendiente] 101 grupos con un `--max-bytes` pequeño cuentan todos los grupos omitidos en `W_RESULTS_TRUNCATED`. |
