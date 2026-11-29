# Outlook: ejecución y adjuntos

#### UT-OL-ATT-01 — Metadatos, índice y disponibilidad

Requisitos: AC-07/AC-15 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `show` y `attachment` comparten `index` 1..N y `name` original; adjuntos ocultos no se listan. |
| .02 | P | Un adjunto local devuelve tamaño esperado estable y se extrae. |
| .03 | N | Un adjunto no descargado (solo propiedades locales) ⇒ `E_ATTACHMENT_UNAVAILABLE` (`not_downloaded`), sin llamada de descarga y sin red. |
| .04 | N | S/MIME ⇒ `E_ATTACHMENT_UNREADABLE` (`smime`) y `show` devuelve `[]`. |
| .05 | N | Corrupto/ilegible ⇒ `E_ATTACHMENT_UNREADABLE` (`corrupt`/`unreadable`); tipo no soportado ⇒ `E_ATTACHMENT_UNAVAILABLE` (`unsupported`). |
| .06 | N | El `CallLog` no registra miembros de descarga ni de red durante los metadatos. |
| .07 | N | `show` de un item header-only con `has_attachments` ⇒ `attachments: []` y `W_ATTACHMENTS_UNAVAILABLE` (cuerpo ilegible), sin nombres del índice y sin `E_USAGE`; usa `outlook/show_header_only.json`. |
| .08 | B | El `Size` de Outlook, que incluye la sobrecarga de MAPI, nunca invalida la caché. |

#### UT-OL-ATT-02 — Materialización COM

Requisitos: AC-10/AC-12 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de UT-OL-ATT-02**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Un adjunto local se materializa con `SaveAsFile` en el staging `0700`; el archivo es regular, no symlink, `0600`/ACL del perfil; el núcleo lo lee y lo publica con la validación del motor. |
| .02 | N | La materialización se rechaza si el archivo temporal no está dentro de `tmp/staging` o es un symlink ⇒ `E_ATTACHMENT_UNAVAILABLE` (`unsupported`) antes de publicar, sin código interno. |
| .03 | N | Un adjunto con contenido ejecutable en el archivo materializado ⇒ mensaje bloqueado, archivo temporal borrado, nada publicado. |
| .04 | P | El archivo temporal se borra también cuando la extracción falla o el timeout vence. |
| .05 | N | La lista blanca del proxy solo añade la operación de materialización `SaveAsFile` (`GetTemporaryFilePath` no se autoriza); cualquier otra operación sigue dando `E_INTERNAL` (OL-01). |
| .06 | N | `object_model_guard` no bloquea la operación de materialización (decisión interna, sin señal observable); el caso solo afirma timeout/permiso y lista blanca, y el riesgo queda documentado. |

#### UT-OL-ATT-03 — Errores, timeout y motivos

Requisitos: AC-15/AC-17 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `E_ACCESSDENIED` en la materialización ⇒ `E_PERMISSION` (3). |
| .02 | N | Rechazo transitorio persistente ⇒ `E_CLIENT_BUSY` (5); el doble registra la secuencia de reintentos. |
| .03 | N | Una llamada COM de materialización que supera 30 s ⇒ `E_CLIENT_TIMEOUT` (3), staging limpio. |
| .04 | N | El tope configurado de extracción vence aunque cada llamada COM esté por debajo de 30 s ⇒ `E_CLIENT_TIMEOUT`. |
| .05 | N | Un fallo de materialización en `--all` no produce resultados parciales. |
| .06 | P | Un adjunto de 0 bytes se materializa y publica con `size_bytes: 0`. |

#### UT-OL-ATT-04 — Solo lectura y log

Requisitos: AC-19, RNF-13 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | 0 mutaciones del buzón y 0 asignaciones durante todas las extracciones; el `CallLog` muestra solo miembros de la lista blanca. |
| .02 | P | Ninguna escritura fuera de `~/.mailquery`: store, mensajes y flags intactos. |
| .03 | N | El log no registra uids, `EntryID`, `StoreID`, nombres, rutas ni cuentas. |
| .04 | P | `event=end` de `attachment` conserva `count`, `cached`, `bytes`, `duration_ms`. |

#### OL-01 — Proxy de solo lectura

Requisitos: RNF-01 · Archivo: `tests/test_outlook.py`

Cada caso negativo produce `E_INTERNAL` con hint no vacío, sin tocar el fake.

**Tabla: Casos de OL-01**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Invocar `Delete`, `Move`, `Copy`, `Save`, `SaveAs`, `Send`, `Display`, `Close`, `Items.Remove`, `Folders.Add`, `AddressEntry`, `GetExchangeUser` o cualquier miembro fuera de la lista blanca, cada uno. |
| .02 | N | Asignar `UnRead` o cualquier otra propiedad. |
| .03 | N | Nombres dunder y privados. |
| .04 | P | Todo objeto devuelto está envuelto, también en colecciones. |
| .05 | P/N | El proxy acepta `Account.CurrentUser`, `Recipient.EntryID` y `NameSpace.CompareEntryIDs` y sigue rechazando con `E_INTERNAL` `AddressEntry`, `GetExchangeUser`, `GetExchangeDistributionList` y `Address` sobre el `Recipient` de `CurrentUser`. |

#### OL-02 — Detección del cliente

Requisitos: RF-26 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `pywin32` no importable, también con Outlook sin registrar ⇒ `E_DEPENDENCY_MISSING`, exit 3, hint `pipx reinstall mailquery`. |
| .02 | N | Outlook no registrado ⇒ `E_CLIENT_UNSUPPORTED` con su hint. |
| .03 | N | `CurVer` 15.0 ⇒ `E_CLIENT_UNSUPPORTED`. |
| .04 | B | `CurVer` 16.0 ⇒ continúa. |
| .05 | N | Sin instancia ⇒ `E_OUTLOOK_NOT_RUNNING`, exit 6, con su hint. |
| .06 | P | Instancia en ejecución ⇒ conecta con `GetActiveObject`. |
| .07 | N | El `CallLog` nunca registra `Dispatch`, `DispatchEx` ni `EnsureDispatch`. |

#### OL-03 — Errores COM

Requisitos: RF-22, PRD §17 · Archivo: `tests/test_outlook.py`

Fallo inyectado en la primera llamada COM.

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `E_ACCESSDENIED` ⇒ `E_PERMISSION`, exit 3, hint no vacío. |
| .02 | B | Rechazo transitorio una vez ⇒ éxito tras 100 ms. |
| .03 | N | Rechazo transitorio dos veces ⇒ `E_CLIENT_BUSY`, exit 5, hint no vacío. |
| .04 | N | HRESULT desconocido ⇒ `E_INTERNAL`, hint no vacío. |

#### OL-04 — Timeout

Requisitos: RF-31 · Archivo: `tests/test_outlook.py`

Plazo de 0,2 s, en subprocess con `run_cli.py`.

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `search` colgado en la primera llamada COM ⇒ `E_CLIENT_TIMEOUT`, exit 3, hint que remite a `doctor`, JSON completo en `stdout`. |
| .02 | N | `new` colgado ⇒ ídem y el estado no se escribe. |
| .03 | N | `doctor` colgado en `outlook` ⇒ `outlook` `ok=false` con `timeout after 30 s: Outlook did not respond (possible security prompt)` literal; `stores`, `readonly_strategy` y la resolución de `config` `not evaluated`; el resto evaluado; exit 0; el JSON lleva `plugins: []` (o la sección de los plugins declarados). |
| .04 | N | `doctor` colgado en `stores` ⇒ `stores` con ese texto; resolución de `config` `not evaluated`; el resto evaluado; exit 0; el JSON lleva `plugins: []`. |
| .05 | B | Trabajo de Python entre llamadas más largo que el plazo, sin llamada COM en curso ⇒ sin timeout. |
| .06 | P | El error queda en el log. |

#### OL-05 — Caché de `pywin32`

Requisitos: RNF-01, PRD §9.3 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `win32com.__gen_path__` = `<home>/tmp/gen_py` antes de importar `win32com.client`. |
| .02 | N | En Windows real: ningún archivo de caché fuera de `<home>/tmp/gen_py`. |

#### OL-27 — `object_model_guard`

Requisitos: RF-23 · Archivo: `tests/test_outlook.py`

Con `registry` y `security_center` inyectados.

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Directiva que pregunta siempre o que deniega ⇒ falla. |
| .02 | P | Directiva que permite ⇒ pasa. |
| .03 | P | Sin directiva y antivirus activo ⇒ pasa. |
| .04 | N | Sin directiva y sin antivirus ⇒ falla. |
| .05 | N | Sin directiva y estado del antivirus no consultable ⇒ `ok=false`, `not evaluated: SecurityCenter2 unavailable`. |
| .06 | N | Con directiva ⇒ el antivirus no se consulta. |

#### OL-29 — Log

Requisitos: RNF-07 · Archivo: `tests/test_outlook.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `backend=outlook`. |
| .02 | P | Estrategia `com_readonly` y versión de Outlook. |
| .03 | N | Sin uids, `EntryID` ni `StoreID`. |

#### OL-30 — Gate de solo lectura de Outlook

Requisitos: RNF-01 · Archivo: `tests/test_outlook.py`

Barrido de los comandos con todos sus flags —incluido `--strip-links` en cada `search`, `new` y `show`, `show --show-native-id`, `search --group-by from,month`, `search --count`, `mailboxes`, `mailboxes --fields total,unread` y `mailboxes --fields name,url`, y `doctor`, `doctor --json`, `doctor --failures` y `doctor --json --failures`— sobre el fake de Outlook; bloqueante.

**Tabla: Casos de OL-30**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Miembros invocados ⊆ lista blanca; el barrido incluye `show --show-native-id` y un escenario con un item de Enviados del usuario y destinatarios con `EntryID`, que alcanza `Account.CurrentUser`, `Recipient.EntryID` y `NameSpace.CompareEntryIDs`. |
| .02 | N | 0 asignaciones. |
| .03 | N | 0 mutaciones. |
| .04 | N | Nunca aparecen errores ni warnings que no aplican al backend de Outlook, ni `E_INTERNAL`. |
| .05 | N | Las corridas de `attachment` escriben solo bajo `<home>` y dejan vacío el staging. |

#### OL-31 — uid corto de Outlook

Requisitos: RF-81, RF-80, AC-63, AC-67, AC-69 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-31**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Todo uid de `search`, `new` y `show`, y `cursor.current.last_uid`, es `outlook:` más 10 caracteres del alfabeto (18 en total), o con sufijo `-<n>`. |
| .02 | P | El mismo mensaje da el mismo uid en corridas sucesivas y también después de borrar `cache.db` cuando ningún otro mensaje con su id corto se registró. |
| .03 | P | `show` y `attachment` resuelven el uid impreso por `search` y por `new`. |
| .04 | P | El id corto es `short_id(<EntryID en mayúsculas>, 10)`; `native_order_key` sigue siendo el `EntryID` y el orden con la misma fecha no cambia. |
| .05 | P | Las claves de las respuestas de `search`, `new`, `show`, `attachment`, `mailboxes` y `doctor` en Windows son las mismas que en macOS con solo `apple_mail`, y ninguna salida tiene una clave `short_id` ni `seq` a ningún nivel. |
| .06 | P | `search`, `new`, `show` y `attachment` crean `~/.mailquery/db/cache.db` en un home nuevo, también `search --count`, que no registra filas; `mailboxes`, `doctor` y `--version` no lo crean. |

#### OL-32 — Validación y resolución del uid en Windows

Requisitos: RF-81, RF-25, RF-38, AC-63, AC-69 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-32**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Un `EntryID` como uid, con prefijo o sin él, en `show` y en `attachment` ⇒ `E_USAGE` con `invalid uid part '<id>': expected a short id` y un hint que remite a `mailquery search`, sin crear el home ni la caché. |
| .02 | N | Id corto en mayúsculas, sufijos `-1`, `-02` y `-0`, 9 u 11 caracteres o un carácter fuera del alfabeto (`i`, `l`, `o`, `u`) ⇒ el mismo `E_USAGE`, sin crear la caché. |
| .03 | P | El uid legado sin prefijo (id corto) se resuelve con el driver nativo y `show` devuelve el uid prefijado; la forma con sufijo `-2` es válida. |
| .04 | N | Una forma válida que no está en la caché ⇒ `E_USAGE` con `message uid … was not found` y el hint de repetir la búsqueda, en `show` y en `attachment`. |
| .05 | N | `show` y `attachment` sin `~/.mailquery/db/` ni `cache.db` ⇒ crean los dos, con la base vacía, y responden `message uid … was not found` con el hint de repetir la búsqueda. |
| .06 | N | Con el driver `outlook`, en `search`, `show` y `attachment`: base bloqueada (tope acortado) ⇒ `E_LOCKED` (exit 5); sin permiso ⇒ `E_PERMISSION` (exit 3); archivo que no es una base válida ⇒ `E_IO` (exit 3) con el hint de RF-80. |
| .07 | B | Con el driver `outlook`, un `cache.db` vacío (0 bytes) se inicializa y `search` responde con exit 0 y registra los impresos. |

#### OL-33 — Registro de impresos en Outlook

Requisitos: RF-82, RF-80, AC-65 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-33**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --limit 2` con 5 candidatos registra exactamente los 2 impresos. |
| .02 | P | `search --group-by from` registra exactamente los mensajes de los grupos impresos. |
| .03 | P | `new` registra los impresos; `new --peek` también y no escribe `state.json`. |
| .04 | N | `search --count` no registra filas (el archivo existe y su tabla está vacía); una respuesta sin mensajes no registra nada. |
| .05 | N | Si el registro falla (conflicto inyectado), `search` y `new` fallan con `E_IO`, la salida no tiene mensajes y `new` no escribe `state.json`. |
| .06 | N | Un mensaje leído pero descartado por un filtro (`--from`) no se registra. |

#### OL-34 — Colisiones de id corto en Outlook

Requisitos: RF-80, RF-81, AC-64 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-34**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Dos mensajes con el mismo id corto en un mismo `search` reciben `outlook:<id>` y `outlook:<id>-2`, en el orden de su `EntryID`, y `show` de cada uno devuelve su mensaje. |
| .02 | P | `attachment` de cada uno extrae en `attachments/outlook/<id>/` y `attachments/outlook/<id>-2/` y nunca sirve los archivos del otro. |
| .03 | P | Un mensaje que el driver lee en dos consultas de una misma ejecución (primera corrida de `new`) conserva su uid. |
| .04 | P | Con la fila del `-2` borrada por ausencia confirmada, un tercer mensaje con ese id corto recibe `outlook:<id>-2`, y `show` de ese uid devuelve el tercer mensaje. |

#### OL-35 — Ausente confirmado e indeterminado

Requisitos: RF-81, AC-66, AC-69 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-35**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Store montado y `GetItemFromID` con `MAPI_E_NOT_FOUND` o `MAPI_E_INVALID_ENTRYID` ⇒ `message uid … was not found` con el hint de repetir la búsqueda y la fila desaparece, en `show` y en `attachment`; el directorio `attachments/outlook/<parte del uid>/` que existiera sigue en disco. |
| .02 | N | Outlook cerrado ⇒ el error actual de Outlook no abierto; la fila sigue. |
| .03 | N | Outlook que no responde (rechazo repetido) ⇒ `E_CLIENT_BUSY`; la fila sigue. |
| .04 | N | Sin conexión (`MAPI_E_NETWORK_ERROR`) ⇒ su error actual; la fila sigue. |
| .05 | N | Store del `EntryID` no montado (fuera del perfil) ⇒ `message uid … was not found` con el hint actual; la fila sigue. |
| .06 | N | Store ilegible ⇒ el comportamiento actual; la fila sigue. |
| .07 | N | Item que existe pero no se puede abrir (`E_FAIL`) ⇒ como hoy: `show` responde con la fila de las tablas de su carpeta y `attachment` con `E_ATTACHMENT_UNREADABLE`; la fila sigue. |
| .08 | N | Item que no es un correo ⇒ "no encontrado" con el hint actual; la fila sigue. |
| .09 | N | Item en una carpeta oculta ⇒ "no encontrado" con el hint actual; la fila sigue. |
| .10 | N | Item marcado para borrar ⇒ "no encontrado" con el hint actual; la fila sigue. |
| .11 | N | Otro error COM (`E_UNEXPECTED`) ⇒ su error actual; la fila sigue. |
| .12 | N | Timeout de COM (subproceso con `--hang`) ⇒ `E_CLIENT_TIMEOUT`; la fila sigue. |
| .13 | N | Store excluido ⇒ `E_ACCOUNT_NOT_IN_SCOPE`; la fila sigue. |
| .14 | N | Tras todos los casos anteriores, ninguna fila de `cache_native_ids` cambió de `native_id`. |
| .15 | N | Mensaje movido de carpeta (su `EntryID` cambia en el doble): su uid anterior ⇒ ausente confirmado, "no encontrado" con el hint de repetir la búsqueda y fila borrada; un `search` nuevo le da otro uid; ninguna fila cambió de `native_id`. |

#### OL-36 — `--show-native-id` en Outlook

Requisitos: RF-83, AC-68 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-36**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `show <uid> --show-native-id` ⇒ `messages[].uid` es `outlook:<EntryID>`; las demás claves y valores, `cache.db` y `cached_path` son los mismos que sin la opción. |
| .02 | N | Ese `outlook:<EntryID>`, o el `EntryID` sin prefijo, como entrada de `show` o de `attachment` ⇒ `E_USAGE`. |
| .03 | P | Los textos de warnings y errores siguen llevando el uid corto. |

#### OL-39 — Uid completo en los warnings de Outlook

Requisitos: AC-91 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-39**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | S/MIME cifrado y firmado en `show`, `search --fields snippet` y `new --fields snippet`: `… content is not supported in outlook:<id corto>`. |
| .02 | P | Item con solo cabeceras, en `show`, `search --fields snippet` y `new --fields snippet`: `W_BODY_NOT_LOCAL: only the headers of uid outlook:<id corto> are stored locally; the body is never downloaded`. |
| .03 | P | Item que no se encuentra o no se puede abrir al leer el cuerpo, en `show`, `search --fields snippet` y `new --fields snippet`: `W_BODY_UNREADABLE: the Outlook item for uid outlook:<id corto> was not found` y `… cannot be opened`. |
| .04 | P | HTML sin texto, en `show`, `search --fields snippet` y `new --fields snippet`: `W_HTML_NO_TEXT: HTML body produced no plain text in outlook:<id corto>`. |
| .05 | P | `show` de un item ilegible con `has_attachments`: `W_ATTACHMENTS_UNAVAILABLE: the message has attachments, but their names cannot be read because the item could not be read in outlook:<id corto>`. |
| .06 | B | Un id corto con sufijo (`<id>-2`): el uid nombrado es el completo, con el sufijo. |
| .07 | P | `show --show-native-id`: los warnings de cuerpo y de contenido nombran `outlook:<EntryID>`; sin la opción, `outlook:<id corto>`. |

#### OL-40 — Varios uids en Outlook

Requisitos: RF-90, AC-85, AC-68 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-40**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `show A B C A` sobre el doble, con `C` un id corto que no está en la caché de ids nativos: exit 0, `messages[]` con `A` y `B` una vez cada uno, `failed[]` con el `code`, `message` y `hint` de `show C`, `not_delivered: []` y `content_notice`; el número de raíces de store leídas no crece con los uids de la llamada. |
| .02 | P | El id corto legado y `outlook:<id corto>` del mismo mensaje: un solo elemento en `messages[]`. |
| .03 | P | `--show-native-id` con dos uids: cada `messages[].uid` es `outlook:<EntryID>` de su mensaje y sus warnings lo nombran. |
| .04 | N | Un uid de un store excluido: en `failed[]` con `E_ACCOUNT_NOT_IN_SCOPE` y el motivo de la exclusión; los demás se entregan. |
| .05 | N | Un fallo de COM al leer el segundo uid ⇒ `E_INTERNAL` y la llamada entera falla, sin `messages` ni `warnings`. |

#### OL-38 — `conversation_id` y `--group-by thread` en Outlook punta a punta

Requisitos: RF-68, RF-69, RF-70, AC-82, AC-83, AC-84 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-38**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --group-by thread` sobre el doble reúne los mensajes con el mismo `PR_CONVERSATION_ID` (incluidos `INBOX` y `Sent` con `--include-mailbox`), emite `"outlook:<HEX>"`, coloca los ítems sin `PR_CONVERSATION_ID` en `"thread": null` al final y omite `conversation_id` en las filas. |
| .02 | P | `search --group-by thread --limit 0` sobre el doble lee `PR_CONVERSATION_ID` desde `GetTable` con `scan.messages_read == 0`, 0 llamadas a `GetItemFromID` y sin mutaciones COM. |
| .03 | P | `show <uid> --fields conversation_id` sobre el doble devuelve solo `uid` y `conversation_id` sin leer el cuerpo ni consultar adjuntos. |
| .04 | P | `search` y `new` sobre el doble sin `--fields` mantienen la fila por defecto de seis campos sin `conversation_id`; con `--fields conversation_id` o `--fields all` incluyen `conversation_id` tras `message_id` con `"outlook:<HEX>"` o `null` sin leer cuerpos. |

#### OL-41 — Segmentos de cita y pruebas de respuesta en Outlook

Requisitos: RF-91, ADR-52, AC-93, AC-96 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-41**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Un ítem HTML con `divRplyFwdMsg` y un ítem de texto plano con líneas `>` entregan `quote_segments` que concatenan igual a `body_text`. |
| .02 | P | `reply_evidence` es `True` con `PR_IN_REPLY_TO_ID`, con `PR_INTERNET_REFERENCES` y con un `PR_CONVERSATION_INDEX` de 27 bytes. |
| .03 | B | Un `PR_CONVERSATION_INDEX` de 22 bytes sin las otras dos propiedades da `reply_evidence` `False`, y un ítem sin ninguna de las tres también. |
| .04 | P | `show` sobre el doble de una respuesta HTML con `divRplyFwdMsg` devuelve `Yes. [quoted text omitted: 42 chars]` y `quoted_chars: 42`; con `--keep-quoted`, el cuerpo completo y `quoted_chars: 0`. |

