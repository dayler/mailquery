---
aliases: ["Glosario", "Anexo F"]
tags: [prd, glosario]
---

# Glosario

Términos del PRD. Dentro de cada grupo, en orden alfabético.

## Términos generales

### Alcance

Cuentas declaradas en config y carpetas que se leen (INBOX siempre dentro de cada cuenta declarada); si no hay cuentas declaradas, el alcance está vacío.

### Backend nativo / driver interno (eliminado)

Concepto retirado: todos los backends son plugins equivalentes en el núcleo, sin privilegios ni nombres reservados (ADR-59, §6.5).

### Caché de ids nativos (`cache.db`)

Base SQLite de `~/.mailquery` que relaciona cada id corto impreso con su `native_id`.

### Conversación

Conjunto de mensajes que el cliente de correo reúne en un mismo hilo. En la salida, los mensajes con el mismo `conversation_id`: `"<driver>:<id>"`, o `null` cuando el mensaje no tiene conversación. `search --group-by thread` agrupa por ella.

### Corte por ancla (`same_second` / `seen`)

Mecanismo de paginación que recorta la partición del mismo segundo `d` después de la última aparición de cualquiera de los últimos `MAX_SEEN = 5` `uid`s entregados, sin comparar identificadores nativos.

### Cursor

Marca de agua `(fecha de recepción, uid)` por driver (`cursors["<driver>"]` en `state.json` `schema: 3`) que da a `new` su semántica de procesamiento único.

### Cursor opaco (`next_cursor` / `--cursor`)

Token stateless `mqc1_<base64url>` emitido por `search` cuando `truncated: true` que codifica la frontera de paginación (`v`, `d`, `seen`, `q`, `s`) para continuar en una llamada posterior sin mantener estado en disco.

### Filtro de exclusión

Opción de `search` que descarta los mensajes que coinciden con su patrón (`--not-from`, `--not-subject`). Repetirla descarta los mensajes que coinciden con cualquiera de sus valores (RF-95).

### Filtro positivo

Filtro de `search` que deja solo los mensajes que coinciden con él (`--subject`, `--text`, `--from`, `--to`, `--cc`). Repetirlo es AND.

### Herramienta MCP

Cada comando que el servidor MCP expone (`search`, `new`, `show`, `attachment`, `mailboxes`, `doctor`), con un parámetro por opción del comando (RF-85).

### Id corto

Alias de un `native_id` largo: el principio de la codificación en base32 de su `SHA-256`, sin sufijo. En Outlook tiene 10 caracteres. Con el sufijo `-<seq>`, que llevan desde el segundo `native_id` del mismo driver con el mismo id corto, forma la parte del `uid` posterior al prefijo (RF-80, RF-81).

### Manifiesto (`.manifest.json`)

Registro SHA-256 por mensaje que valida los aciertos de la caché de adjuntos (§10.3.4).

### Marca de cita

Elemento HTML o línea de texto plano de «Formatos de cita» de RF-91 que delimita texto citado. Una marca envolvente delimita la cita con su contenido; un separador marca el principio de una cita que llega hasta el final del cuerpo.

### Plugin de backend (driver)

Paquete independiente registrado en `mailquery.backends` que implementa `plugin_api = 1`, declara sus capacidades e implementa `check_compatibility()`, y se carga solo si está declarado en `config.toml`. Incluye `apple_mail`, `outlook` y los externos, sin distinción ni privilegios en el núcleo (RF-33, RF-36, RF-113).

### Precepto/receta

Regla que el usuario define para una tarea del harness; vive en `docs/recipes/`, no en la app.

### Prueba de respuesta

Dato del mensaje que dice que es una respuesta: las cabeceras `In-Reply-To` o `References`, sus equivalentes de Outlook (`PR_IN_REPLY_TO_ID`, `PR_INTERNET_REFERENCES` o un `PR_CONVERSATION_INDEX` de más de 22 bytes) o un prefijo de respuesta en el asunto (RF-91).

### Reintento del lock

Nuevo intento de tomar el lock de ejecución que un comando de datos hace, tras una pausa creciente, cuando lo encuentra ocupado; el número de reintentos y las pausas se configuran en `[runtime.lock]` (RF-89).

### `sanitized_name`

Nombre seguro, determinista e idempotente de un adjunto en la caché, con el prefijo `<index:02d>_` (§10.3.3).

### Servidor MCP

Proceso `mailquery mcp serve` que lanza el harness para usar los comandos de `mailquery` como herramientas MCP por stdin y stdout; ejecuta cada llamada como una invocación de la CLI (RF-84, RF-86).

### Snippet

Extracto de 200 caracteres del cuerpo que `search` y `new` incluyen con `--fields snippet` (RF-68).

### Texto citado

Parte del cuerpo de un mensaje que repite mensajes anteriores del hilo y que una marca de cita delimita. `show`, `search` y `new` la sustituyen por `[quoted text omitted: N chars]` salvo con `--keep-quoted`, en un reenvío, cuando un separador o unas líneas citadas no tienen prueba de respuesta y cuando el cuerpo se quedaría sin texto propio (RF-91).

### uid

Identificador opaco de un mensaje devuelto por `search`/`new` y aceptado por `show`/`attachment`; string `"<driver>:<native_id>"` en todas las plataformas.

## Términos de los backends

### `.emlx` / `.partial.emlx`

Archivo por mensaje de Apple Mail; `partial` indica adjuntos externalizados.

### EntryID / StoreID

Identificadores (en hex) de un item y de un store dentro del perfil de Outlook.

### Envelope Index

Base SQLite de metadatos de Apple Mail.

### Modo caché (Cached Exchange Mode)

Outlook mantiene una copia local del buzón y lee de ella sin ir al servidor.

### Object Model Guard

Protección de Outlook que avisa cuando un programa externo accede a datos sensibles por COM.

### OST / PST

Archivos de datos de Outlook; OST = caché local de una cuenta de servidor, PST = archivo de datos local.

### TCC / Full Disk Access (FDA)

Control de privacidad de macOS que protege `~/Library/Mail`.
