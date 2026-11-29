# Trazabilidad — agrupar-por-conversacion

**Tabla: AC → milestone → tests → estado**

| AC | Parte | Milestone | Tests | Estado |
|---|---|---|---|---|
| AC-82 | Apple Mail: `messages.conversation_id` (`NULL`/`0`/`-1` ⇒ `null`, enteros positivos y `< -1` en decimal) | M01 | UT-BE-05.01, UT-BE-05.02 | 🟢 |
| AC-82 | Outlook: `PR_CONVERSATION_ID` binario en hex mayúsculas y ausente/vacío ⇒ `null` en `query`, `find_message` y comandos CLI (`search`/`new`/`show`) | M02, M04 | OL-37.01, OL-37.02, OL-37.03, OL-38.03, OL-38.04 | 🟢 |
| AC-82 | Núcleo/CLI: fila por defecto sin `conversation_id`; `--fields conversation_id` y `--fields all` en `search`/`new` tras `message_id`; `show` sin `--fields` y `show --fields conversation_id` sin leer cuerpo ni adjuntos | M03 | UT-FLD-08.01…UT-FLD-08.05, UT-FLD-03.02, UT-FLD-04.04 | 🟢 |
| AC-82 | Plugins: clave omitida, `""`/`None` o valor fuera del formato de `<native_id>` (RF-38: espacios, saltos, `ESC`, `> 1024` chars, punto inicial, `..`) ⇒ `null` sin error ni warning | M04 | UT-MD-08.01, UT-MD-08.02 | 🟢 |
| AC-83 | Núcleo/Apple Mail: `search --group-by thread`, valor escalar, orden descendente por mensaje más reciente, `--limit` (0..50, defecto 5), tope 50 grupos, 2 claves (`account,thread`), grupo `"thread": null` al final, omisión de `conversation_id` en filas incluso con `--fields conversation_id`/`all`, deduplicación previa | M03 | UT-GRP-11.01…UT-GRP-11.07 | 🟢 |
| AC-83 | Outlook, plugins y multi-driver: `--group-by thread` con Outlook y plugins; dos drivers con el mismo id nativo no se mezclan por el prefijo de driver | M04 | OL-38.01, UT-MD-08.03, UT-MD-08.04 | 🟢 |
| AC-84 | Apple Mail: `Envelope Index` sin columna `messages.conversation_id` no da `E_SCHEMA_UNSUPPORTED` y emite `conversation_id: null` | M01 | UT-BE-05.03 | 🟢 |
| AC-84 | Outlook: `search --group-by thread --limit 0` lee `PR_CONVERSATION_ID` desde `GetTable` sin abrir ítems (`scan.messages_read: 0`) y sin añadir miembros a `outlook_com.py` | M02, M04 | OL-37.01, OL-37.04, OL-38.02 | 🟢 |
| Sin ID (hint) | `hint` literal de clave inválida de `--group-by`: `valid keys: from, domain, mailbox, account, day, week, month, thread; at most two` | M03 | UT-GRP-03.01 | 🟢 |
| Sin ID (ayuda y MCP) | `fields` de `search`/`new`/`show` en `--help`, `hint` de campo desconocido y `tools/list` incluyen `conversation_id` tras `message_id`; `group_by` en `--help` y `tools/list` incluye `thread` al final | M03, M05 | DOC-10.01, DOC-10.05, DOC-11.01, UT-FLD-03.04, UT-FLD-04.05, UT-MCP-14.01, UT-MCP-14.02 | 🟢 |
| Sin ID (docs) | `SKILL.md`, `README.md`, `README.es.md` y `docs/INTERFACES.md` documentan `conversation_id` y `--group-by thread` (con omisión en filas) | M03, M05 | DOC-10.06, DOC-10.07, DOC-10.08, DOC-11.02, DOC-11.03, DOC-20.01, DOC-20.02 | 🟢 |
| Sin ID (seguridad y caché) | `conversation_id` no pasa por A2/A4, no genera señales de enlaces y no escribe ni abre `~/.mailquery/db/cache.db` | M04 | UT-CW-14.01, UT-CW-14.02, TC-03 | 🟢 |
| Sin ID (macOS real) | Lectura de solo lectura de un `Envelope Index` real de macOS antes de `implementado` | Fase 3 | Comprobación manual (D-08, `evidence/FASE3.md`) | 🟢 |
