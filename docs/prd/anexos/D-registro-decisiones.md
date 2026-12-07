---
aliases: ["Anexo D", "Registro de decisiones"]
tags: [prd]
---

### Anexo D — Registro de decisiones

**Tabla: Registro de decisiones**

| Pregunta original | Decisión |
|-------------------|----------|
| ¿Nombres visibles de cuenta? | Etiqueta legible resuelta en solo lectura; UUID como fallback (§15.2). |
| ¿Búsqueda de contenido sin filtros? | No (§22.1). |
| ¿Salida markdown? | No: solo JSON (ADR-04). |
| ¿Retención de logs? | Rotación por tamaño en lugar de diaria (§14; 2026-11-03). |
| ¿Frecuencia de tareas? | La decide el harness (ADR-05). |
| ¿Adjuntos? | Solo nombres y `has_attachments`, sin tamaño ni MIME (RF-03). |
| ¿Múltiples `V*` (macOS)? | La versión que usa Mail, sin override (§15.6). |
| ¿Base de datos propia? | No (ADR-02). |
| ¿Cómo se instala? | Con `pipx` en ambas plataformas (ADR-08). |
| ¿Encabezado `[scope]` explícito? | No hace falta (§15.1). |
| ¿Cómo se "observa" una cuenta? | Solo si está declarada (ADR-06, §15). |
| ¿Qué pasa si no hay cuentas declaradas? | No se observa ninguna (§15.3). |
| ¿Config ampliada? | Secciones `[logging]`, `[search]` y `[new]` (§15.1). |
| **¿Un PRD nuevo para Windows?** (2026-11-03) | No: un único PRD para ambas plataformas (ADR-10). |
| **¿Anexos por backend?** (2026-11-04) | No: un solo documento; los anexos (§24) son material de apoyo. |
| **¿Cómo se identifica un mensaje de Outlook?** (2026-11-03) | `uid` string (ADR-12). |
| **¿Qué pasa si Outlook está cerrado?** (2026-11-03) | Error con exit 6, sin lanzarlo (ADR-13). |
| **¿Qué dependencia COM?** (2026-11-03) | `pywin32` (ADR-14). |
| **¿Qué stores de Outlook?** (2026-11-03) | Locales de las cuentas del perfil + PST (ADR-15). |
| **¿Nuevo Outlook (`olk`)?** (2026-11-03) | Fuera de alcance (§3.3). |
| **¿Cómo se consulta la versión?** (2026-11-03) | Opción global `-v`/`--version` (RF-29, §12.9). |
| **Revisión de la v1.0: datos y búsqueda** (2026-11-03) | Mensaje sin identificador global, acotamiento de `--to`/`--cc` en Windows, S/MIME, `W_BODY_UNREADABLE` y UTF-8 (RF-06, RF-15, RF-04, §12.10, RF-30). |
| **Revisión de la v1.0: `show` y `new`** (2026-11-03) | `show` solo en cuentas declaradas; primera corrida y lookback de `new`; re-emisiones aceptadas (§12.4, §12.3, §18). |
| **Revisión de la v1.0: Outlook** (2026-11-03) | Timeout, alcance y exclusión de stores, `INBOX`, carpetas ocultas, contadores, detección del cliente, caché de `pywin32`, `home` y `object_model_guard` (RF-31, §15.7, §11.3, §12.6, §9.3, §12.8). |
| **Revisión del implementador** (2026-11-03) | Timeout dentro de `doctor`, `show` de un store excluido y cambios de macOS completos (§12.8, §12.4, §11.3, §22.2). |
| **Tercera revisión independiente** (2026-11-03) | Propiedades de nivel store y `unavailable`, `[scope]` en `show`, warnings en el log, LF, resolución de carpetas y fechas futuras en `new` (§4, §15.7, §12.4, §14, RF-30, §15.3, §12.3). |
| **Revisión final** (2026-11-03) | Direcciones, marcado, adjuntos ocultos y `account.uuid` en Outlook (§11.3). |
| **¿Plugins de backend y recuperación local de adjuntos?** (2026-11-11) | Sí, en `3.0.0`: entry points `mailquery.backends` con API 1, `[scope."<driver>:<cuenta>"]`, `uid` `"<driver>:<native_id>"`, comando `attachment` con caché fija y bloqueo del mensaje completo (ADR-17…ADR-27). |
| **¿Código para fallos de E/S de caché y staging?** (2026-11-11, DP-01) | `E_IO` (exit 3); `E_PERMISSION` queda para permisos (§12.6). |
| **¿Qué drivers lista `--version`?** (2026-11-11, DP-02) | Solo los disponibles en la plataforma: en macOS no `outlook`, en Windows no `apple_mail`; los plugins externos siempre (§12.9). |
| **¿Qué pasa al desinstalar un plugin?** (2026-11-11, DP-03) | Sus bloques `[scope]` dan `E_DRIVER_UNKNOWN`, su cursor `E_STATE_CORRUPT`, el anillo se poda y la caché se conserva (§11.2, §13.3). |
| **¿Versión en `develop`?** (2026-11-11, CR-02) | Pre-release `3.0.0a1` (`3.0.0-alpha.1` normalizada por PEP 440) hasta el release `3.0.0` (§22.3). |
| **¿Cómo se valida un acierto de caché?** (2026-11-12, CR-01) | Con un manifiesto SHA-256 por mensaje; se elimina la comparación con el tamaño esperado del driver, que en Outlook nunca coincidía (§10.3.4). |
| **¿Código cuando falla la re-extracción de un archivo borrado durante la ejecución?** (2026-11-12) | El código de ese fallo, como en cualquier extracción (§10.4). |
| **¿`attachment` con drivers `attachments: "remote"`?** (2026-11-12, corregido en F2 el 2026-11-12) | Sí: con el mismo motor que un driver `"local"` y sin red en el núcleo; solo `"none"` se rechaza (RF-48, ADR-39; BUG-01 cerrado en `KNOWN-DEFECTS.md`). |
| **¿Endurecimiento del contenido no confiable?** (2026-11-10 a 2026-11-13, F1) | Sí: saneado A2, cuerpo desde el HTML sin el contenido oculto con `css-inline`, URLs neutralizadas por defecto con `keep`, `strip` y `--strip-links`, avisos de enlaces, dominios no ASCII, remitente y contenido activo en adjuntos, y `content_notice`; sin cuarentena ni detección de inyección (RF-52–RF-66, ADR-29–ADR-38). |
| **¿Tope de extracción de adjuntos?** (2026-11-12, F2) | `[attachments].timeout_seconds`, 60 s por defecto (10–600), con corte duro en los plugins externos; los 30 s de metadatos y de cada llamada COM no cambian (RF-49, ADR-40). |
| **¿Salida a medida?** (2026-11-13, F3) | Fila mínima en `search` y `new`, `--fields`, `--group-by`, `--count`, `doctor --failures` y sección de plugins, diagnóstico sin *preflight* con `hint` de cero resultados y `mailboxes` agrupado por cuenta; se mantienen `new` y `search --unread` (RF-67–RF-79, ADR-41–ADR-49). |
| **¿Cómo se acorta el `uid` de Outlook?** (2026-11-22) | Con un id corto de 10 caracteres derivado del `EntryID`, a cargo del driver, sin cambiar el formato del `uid` ni el contrato JSON; Apple Mail no cambia (ADR-50, RF-81). |
| **¿Quién ofrece las herramientas del id corto?** (2026-11-22) | Una librería del núcleo, con el cálculo (recibe la cantidad de caracteres), la conexión y las operaciones de la tabla; cada driver decide si la usa (RF-80). |
| **¿Qué guarda la caché de ids nativos?** (2026-11-22) | `driver`, `short_id`, `seq` y `native_id` en la tabla `cache_native_ids`, y nada más; ninguna salida JSON tiene una propiedad `short_id` (RF-80). |
| **¿Qué pasa si dos mensajes tienen el mismo id corto?** (2026-11-22) | `seq` los distingue y va en el `uid` a partir de 2; cada `uid` apunta a un solo mensaje y no hay warning nuevo (RF-80). |
| **¿Qué mensajes se registran en la caché de ids nativos?** (2026-11-22) | Solo los que el comando imprime: el núcleo avisa de ellos a cada driver antes de imprimir (RF-82). |
| **¿Qué pasa si el `native_id` de una fila ya no existe?** (2026-11-22) | La fila se borra solo con la ausencia confirmada; con Outlook cerrado, sin conexión o con un PST desmontado no se borra nada; no se actualiza la fila ni se busca el mensaje en otras carpetas (RF-81). |
| **¿Hay transición desde el `state.json` y la caché de adjuntos anteriores?** (2026-11-22) | No: sin migración, compatibilidad ni validación; se asume que el producto siempre funcionó con ids cortos. El dueño borra a mano el `state.json` antiguo, que `new` vuelve a crear, y los directorios de adjuntos residuales de Outlook. |
| **¿Cómo se llaman el archivo y el módulo, y cambia `plugin_api`?** (2026-11-22) | `~/.mailquery/db/cache.db` y `native_ids.py`. Los dos ganchos nuevos, `printed_messages` y `display_native_id`, son opcionales y `plugin_api` sigue en 1 (RF-80, RF-82, RF-83). |
| **¿Qué errores da la caché de ids nativos?** (2026-11-22) | Los del PRD, sin código nuevo y sin cambiar RF-50. Con un driver interno: base ocupada por otro proceso más de 5 s ⇒ `E_LOCKED`; sin permiso ⇒ `E_PERMISSION`; otro fallo, base no válida o registro que falla ⇒ `E_IO`. Dentro de un plugin, por el protocolo de RF-50: `busy`, `permission` o `E_PLUGIN_FAILED` (RF-80). |
| **¿Qué pasa si dos mensajes nuevos con el mismo id corto aparecen en la misma ejecución?** (2026-11-22) | La asignación vale para toda la ejecución: un `native_id` conserva la primera parte del `uid` que recibió, aunque se lea en varias consultas, y los nuevos de un mismo id corto reciben `seq` siguientes en el orden de su `native_id` (RF-80). |
| **¿Hay una tabla aparte para el mayor `seq`?** (2026-11-23) | No: el `seq` siguiente sale del mayor `seq` de las filas del par, así que al borrar la última fila con ese sufijo el número queda libre. Una tabla que recordara el mayor `seq` solo evitaba ese caso, improbable, y obligaba a escribirla en cada registro (RF-80, §23). |
| **¿Se reutiliza el `seq` de una fila borrada?** (2026-11-22) | Sí: el `seq` siguiente es el mayor de las filas que quedan del par, así que al borrar la última fila con ese sufijo el número queda libre para otro mensaje con el mismo id corto (RF-80, §23). |
| **¿Cuándo está un mensaje ausente confirmado?** (2026-11-22) | Solo cuando su store está montado y Outlook, al abrir su `EntryID` en ese store, responde que no existe o que no es válido; cualquier otro resultado conserva la fila (RF-81). |
| **¿Dónde está la base y quién la crea?** (2026-11-22) | En la carpeta `~/.mailquery/db/`. Al abrir la base, la librería crea la carpeta si no existe y crea siempre el archivo si no lo encuentra; un archivo vacío se inicializa (RF-80, §11.4). |
| **¿Qué versión anuncia `develop`?** (2026-11-22) | La pre-release `3.0.0a2`, en lugar de `3.0.0a1` (§22.3). Sustituye a la decisión del 2026-11-11 que fijaba `3.0.0a1` hasta el release. |
| **¿Quién convierte los errores de la librería dentro de un plugin?** (2026-11-22) | La propia librería: el acceso que el núcleo da a un plugin entrega sus fallos con el protocolo de RF-50, aunque el plugin no los capture (RF-80). |
| **¿Qué hint lleva un uid que la caché no resuelve?** (2026-11-22) | El de repetir la búsqueda, tanto si el uid no está en la caché como si su mensaje está ausente confirmado; los demás casos de "no encontrado" conservan el hint actual (RF-81). |
| **¿Cómo se acepta el id corto en la entrada?** (2026-11-22) | Solo tal como se emite: minúsculas y sufijo sin ceros a la izquierda; si no, `invalid uid part '<id>': expected a short id` (RF-81). |
| **¿`new --peek` registra los mensajes que imprime?** (2026-11-22) | Sí: escribe en la caché de ids nativos y no en el estado; sin registro, sus uids no se podrían abrir (RF-82). |
| **¿Cambian `doctor` o los presupuestos de rendimiento?** (2026-11-22) | No: `doctor` no tiene chequeo nuevo y los presupuestos no cambian. |
| **¿Se puede ver el id nativo en la salida?** (2026-11-22) | Sí, solo para depurar: con `--show-native-id` en `show` y en ningún otro comando; es solo de presentación y el id nativo no se acepta como entrada (RF-83). |
| **¿Se expone `doctor` como herramienta MCP?** (2026-11-23) | Sí, siempre con `--json`; `failures` y `log_level` son sus parámetros (RF-85). |
| **¿Qué opciones de los comandos son parámetros de las herramientas MCP?** (2026-11-23) | Todas salvo `--help` y `--show-native-id`; `--log-level` sí se expone. `--show-native-id` no se expone porque es una opción de depuración sin utilidad para el harness (RF-85). |
| **¿Las herramientas MCP llevan prefijo en su nombre?** (2026-11-23) | No: se llaman como el comando (`search`); el harness ya las agrupa por servidor (RF-85). |
| **¿El servidor MCP atiende las llamadas en serie o en paralelo?** (2026-11-23) | En serie, en orden de llegada (RF-86). |
| **¿Se expone `--version` como herramienta MCP?** (2026-11-23) | No: su salida es texto y no JSON; la versión de la app llega en `serverInfo.version` y la de los drivers, en `doctor` (RF-85). |
| **¿Qué versión anuncia `develop`?** (2026-11-23) | La pre-release `3.0.0a3`, en lugar de `3.0.0a2` (§22.3). Sustituye a la decisión del 2026-11-22 que fijaba `3.0.0a2`. |
| **¿El log puede escribirse en JSON?** (2026-11-23) | Sí, con una clave de `[logging]` en `config.toml`, apagada por defecto; apagada, el log es el de texto de siempre (RF-88). |
| **¿El formato del log se puede elegir en la línea de comandos?** (2026-11-23) | No: solo en `config.toml`. |
| **¿El log JSON va al mismo archivo que el de texto?** (2026-11-23) | No: va a `mailquery.jsonl`, con su propia rotación; cada ejecución escribe solo en el archivo del formato activo (RF-88). |
| **¿Qué hace un comando cuando el lock de ejecución está ocupado?** (2026-11-24) | Lo reintenta con pausas crecientes; si el lock sigue ocupado al agotar los reintentos, falla con `E_LOCKED` como antes (RF-89). |
| **¿Qué se configura del reintento del lock?** (2026-11-24) | El número de reintentos, la primera pausa y el factor de crecimiento; no la espera total, que resulta de ellos, ni el tope por pausa, que es fijo. |
| **¿Dónde se configura el reintento del lock?** (2026-11-24) | Solo en `config.toml`, sin opción de la CLI ni parámetro de las herramientas MCP. Ninguna clave hace falta: lo que no se declara vale su valor por defecto. |
| **¿Dónde se documentan los valores por defecto del reintento del lock?** (2026-11-24) | En la ayuda que corresponda, en los README y en la documentación pertinente. |
| **¿La espera del lock va con el proceso hijo persistente del servidor MCP?** (2026-11-24) | No: es un cambio independiente. |
| **¿Dónde se declara la versión del paquete?** (2026-11-25) | Solo en `mailquery.__version__`; `pyproject.toml` la toma como versión dinámica, y el PRD y los documentos no repiten el número de la pre-release. Subir la pre-release de una versión sin publicar cambia solo ese archivo. |
| **¿Dónde se documentan los campos válidos de `--fields` para un harness que usa el servidor MCP?** (2026-11-26) | En la línea de ayuda de `--fields` de cada comando, que el servidor usa como descripción del parámetro `fields`, y en la skill y los README. `body` y `body_text` no se renombran: la diferencia se documenta. |
| **¿Qué superficie cubre la agrupación por conversación?** (2026-11-27) | Campo `conversation_id` en `search`, `new` y `show` (solo con `--fields` o `all`, fuera de la fila mínima) y clave `thread` en `search --group-by`, sin añadir filtro `--thread` nuevo (RF-67, RF-68, RF-69, RF-70). |
| **¿Qué formato tiene `conversation_id` y qué valor sale cuando falta?** (2026-11-27) | `"<driver>:<id>"` (prefijado con el driver para evitar colisiones multi-driver, sin caché en disco) y `null` cuando falta; en Outlook es el hex en mayúsculas de `PR_CONVERSATION_ID` (`0x30130102`) y en Apple Mail el entero decimal de `messages.conversation_id` (RF-68, RF-69). |
| **¿Cómo trata `--group-by thread` los mensajes con `conversation_id: null`?** (2026-11-27) | En un único grupo `"thread": null` al final de `groups[]`, siguiendo la regla uniforme de RF-70. |
| **¿Qué forma tiene el grupo `thread` y qué ocurre con `conversation_id` en sus filas?** (2026-11-27) | Clave escalar `"thread": "<driver>:<id>" \| null` (sin objeto anidado) y se omite `conversation_id` de las filas de `groups[].messages[]`, manteniendo el orden y los límites de RF-70. |
| **¿Cómo obtiene Outlook `conversation_id`?** (2026-11-27) | Solo `PR_CONVERSATION_ID` (`0x30130102`), sin fallback a `PR_CONVERSATION_INDEX`, confirmado en una captura real de solo lectura (569/569 ítems en dos cuentas Exchange). |
| **¿Cómo lee Apple Mail `messages.conversation_id`?** (2026-11-27) | Por detección de columna (sin añadirla a las columnas obligatorias del `Envelope Index`), tratando `NULL`, `0` y `-1` como `null` y conservando cualquier otro entero (positivo o negativo). |
| **¿Qué cambia en el contrato de plugins API 1?** (2026-11-27) | `conversation_id` es una clave opcional de `MessageRow`; `plugin_api = 1` y las capacidades no cambian. |
| **¿Qué valores de `conversation_id` acepta el núcleo?** (2026-11-27) | Solo los que cumplen el formato del `<native_id>` de RF-38, vengan de un backend interno o de un plugin; cualquier otro se emite como `null`, sin error ni warning. |
| **¿Cómo se completa en Outlook la dirección de un remitente o destinatario de Exchange que el item no trae?** (2026-11-27) | Solo cuando su EntryID es el del usuario de una cuenta Exchange del perfil, comparado con `NameSpace.CompareEntryIDs`, y con la dirección de esa cuenta; no se busca a nadie en la libreta de direcciones y no se guarda ninguna caché en disco (§11.3). |
| **¿Qué dirección sale cuando el item trae una dirección del usuario distinta de la de la cuenta?** (2026-11-27) | La del item: la dirección que trae el item siempre manda sobre la de la cuenta (§11.3). |
| **¿Qué forma tiene la salida de `show` con un solo uid?** (2026-11-29) | La misma que con varios: siempre `messages[]`, `failed[]` y `not_delivered[]`; el objeto `message` desaparece (RF-90, §12.4). |
| **¿Qué topes tiene una llamada de `show`?** (2026-11-29) | 50 uids por llamada, contados antes de quitar duplicados, y 60.000 caracteres de cuerpo por respuesta, fijos; cada cuerpo sigue truncado a 20.000 (§15.6, RF-90). |
| **¿Qué hace `--fields` en `show` con la fila mínima?** (2026-11-29) | Sigue eligiendo campos; sin `--fields` sale la fila mínima `uid`, `subject`, `from`, `date_received`, `body_text`, `body_truncated` y `attachments` (RF-69, ADR-42); desde la 2.13 la fila incluye además `quoted_chars` (RF-91). |
| **¿Cómo se indica el truncado del cuerpo en `show`?** (2026-11-29) | Con `body_truncated`, que acompaña siempre a `body_text`; el warning de truncado desaparece (RF-69, RF-72, §15.6). |
| **¿Cómo se sabe de qué mensaje es un warning cuando una respuesta tiene varios?** (2026-11-29) | `warnings[]` sigue en el primer nivel y todo warning de un mensaje nombra el uid completo del mensaje, el mismo valor de su campo `uid`, en `search`, `new` y `show` (§12.10, RF-72). |
| **¿Se quita el texto citado por defecto?** (2026-11-26) | Sí, en `show`, `search` y `new`; `--keep-quoted` entrega el cuerpo completo (RF-91). |
| **¿El `snippet` de `search` y `new` también se calcula sin el texto citado?** (2026-11-26) | Sí, con el mismo `--keep-quoted` en los dos comandos (RF-91). |
| **¿Hay una clave de configuración para el texto citado?** (2026-11-26) | No; `[content].quoted_display` queda descartada (RF-91). |
| **¿Qué formatos de cita se reconocen?** (2026-11-26) | Las marcas envolventes y los separadores de Apple Mail, Thunderbird, Roundcube, Gmail, Yahoo Mail, Proton Mail y Outlook, los bloques de cabeceras y las líneas de atribución en inglés, español, francés, alemán, italiano y portugués; `<blockquote>` sin atributos no es una marca (RF-91). |
| **¿Cómo se representa el campo `mailbox` y existe `--compact-mailbox`?** (2026-11-27) | `mailbox` es siempre una cadena `"<etiqueta de cuenta>/<path>"`, en filas y en `--group-by mailbox`; no existe `--compact-mailbox` ni se conserva el objeto de seis claves (RF-92). |
| **¿Qué valor emite `mailbox` en los casos borde y cambia el comando `mailboxes`?** (2026-11-27) | Solo se unen con `/` las partes no vacías (`"<path>"` sin cuenta, `"<etiqueta>"` sin `path`, `""` sin ambos; `uuid` si faltan etiquetas) y `mailboxes` no cambia: sigue devolviendo `accounts[].mailboxes[]` (RF-92). |
| **¿Cómo se controla el JSON sin sangría entre la CLI y el servidor MCP?** (2026-11-27) | Flag global `--compact` en la CLI, aplicable a toda salida JSON, y activado automáticamente y oculto en `tools/list` en el servidor MCP (RF-93). |
| **¿Dónde va `--compact` y cómo actúa en las salidas no JSON?** (2026-11-27) | Antes del subcomando, como `--log-level`, en cualquier orden con él; aplica a éxitos, errores y `doctor --json`, y se ignora sin error en `--help`, `--version`, `doctor` sin `--json` y `mcp serve` (RF-93). |
| **¿Existe una clave en `config.toml` para el JSON compacto?** (2026-11-27) | No: la misma invocación de la CLI produce siempre la misma salida, sin depender de la configuración local (RF-93). |
| **¿Qué comandos aceptan `--max-bytes`?** (2026-11-28) | `search`, `new` y `show`; con `search --count` da `E_USAGE` y queda fuera de `mailboxes`, `attachment` y `doctor`. |
| **¿Tiene `--max-bytes` valor por defecto o clave en `config.toml`?** (2026-11-28) | No: es solo un parámetro por llamada (`--max-bytes` en la CLI y `max_bytes` en el servidor MCP), sin tope cuando se omite. |
| **¿Qué ocurre si ya el primer elemento supera `--max-bytes`?** (2026-11-28) | Se entrega siempre al menos 1 elemento para evitar bloqueos y se marca truncado si quedan más. |
| **¿Cómo convive `--max-bytes` con el tope de 60.000 caracteres de `show`?** (2026-11-28) | Valen los dos topes: corta el primero que se alcance y los uids restantes van a `not_delivered[]`. |
| **¿Cómo evita `search` perder o repetir filas del mismo segundo con `--until`?** (2026-11-28) | El corte retrocede para no partir un mismo segundo (solo con `date_received` no nulo) y el `hint` da `--until <date_received>` de la última fila entregada; si el corte cae dentro del bloque del primer segundo de la página, se entrega ese primer segundo entero aunque pase el tope. |
| **¿Cómo corta `--max-bytes` con `search --group-by`?** (2026-11-28) | Por grupo completo, marcando `truncated` y con un `hint` para bajar `--limit`, reducir `--fields`, subir `--max-bytes` o acotar filtros, sin `--until`. |
| **¿Qué rango válido tiene `--max-bytes` y cuándo se valida?** (2026-11-28) | Entero de 4096 a 10.000.000 bytes; fuera de rango es `E_USAGE` en la validación previa. |
| **¿Qué warning emite el corte por bytes?** (2026-11-28) | `search` y `new` reutilizan `W_RESULTS_TRUNCATED` con el detalle del corte por bytes; `show` usa solo `not_delivered[]`, sin warning nuevo. |
| **¿Cómo interactúa `--max-bytes` con `new` y la primera corrida?** (2026-11-28) | Igual que `--limit`: en corridas normales entrega los más antiguos que quepan y avanza el cursor solo hasta el último entregado; en la primera corrida entrega los más recientes de la ventana que quepan, en orden ascendente. |
| **¿Qué comandos aceptan las exclusiones?** (2026-11-28) | Solo `search`: en `new` el cursor saltaría los mensajes excluidos. |
| **¿Qué exclusiones se añaden?** (2026-11-28) | `--not-from` y `--not-subject`; `--not-to`, `--not-cc` y `--not-text` quedan fuera. |
| **¿Dónde se aplican las exclusiones?** (2026-11-28) | Con los filtros de metadatos, antes de `--limit`, `--group-by`, `--count` y `--max-bytes`, y antes de contar candidatos o leer contenido (RF-95). |
| **¿Cómo debe comportarse el límite de antigüedad en `search` y cuál es su valor por defecto?** (2026-12-01) | `[search].max_age` es un tope duro en `config.toml` con valor por defecto `"1y"` (y `"none"` para desactivarlo), sin flag de anulación en CLI ni MCP; la recomendación de no superar `3mo` antes de preguntar al usuario va en la documentación, no como límite estricto (RF-96). |
| **¿Qué comandos quedan sujetos al límite y cómo interactúa con `--since`?** (2026-12-01) | Aplica solo a `search` (incluidos `--count` y `--group-by`). `--since` pasa a ser siempre obligatorio en `search` (incluso con `max_age = "none"`), y `[search].max_age` actúa únicamente como garantía de que `--since`/y `--until` no sobrepasen el límite; si lo sobrepasan, falla con `E_TIME_OUT_OF_RANGE` (exit 4) (RF-96). |
| **¿Qué ocurre con `E_UNBOUNDED_SCAN` en RF-15 al ser `--since` obligatorio?** (2026-12-01) | Se retira `E_UNBOUNDED_SCAN` de RF-15; toda consulta con `--text` (y `--to`/`--cc` en Windows) queda acotada por `--since` y protegida por `[search].max_age` y `[search].max_scan` (`E_SCAN_TOO_LARGE`) (RF-15, RF-96). |
| **¿Cómo pedir el contexto de coincidencia en `search` (`--fields match`, `--snippet`, `--matches` o `--context`)?** (2026-12-01) | Se adopta la bandera booleana `--matches` exclusiva de `search` (clave JSON `matches`), evitando colisiones con `--fields snippet`, con `new` y con `--fields all`, y fallando con `E_USAGE` si se usa sin `--text` o con `--count` (RF-98). |
| **¿Cómo clasificar `in: "quoted"` en mensajes reenviados (`FW:`)?** (2026-12-01) | Alineado con el corte de texto citado de RF-91: `"quoted"` solo cuando el tramo sería omitido sin `--keep-quoted`; en mensajes reenviados que se conservan íntegros se clasifica como `"body"` (RF-98). |
| **¿Redactar secretos con `[redacted]` dentro de `matches[].text`?** (2026-12-01) | Omitido en esta versión para mantener la consistencia con `snippet`, `body` y `show` y evitar falsos positivos y negativos de heurísticas parciales (RF-98). |
| **¿Cambiar `warnings[]` de `list[str]` a objetos `{"code", "message", "hint"}`?** (2026-12-01) | Se mantiene `list[str]`: gasta menos tokens (~24 vs ~44 por aviso) y evita migrar todos los emisores sin ganancia para el LLM. |
| **¿Cómo agrupar warnings repetidos de forma homogénea en toda la aplicación sin perder detalle en `show`, `attachment` y `mailboxes`?** (2026-12-01) | Un único punto de agrupación en toda respuesta JSON de éxito colapsa cualquier código `W_*` con `N >= 2` ocurrencias en una sola cadena `W_CODE (<N>): <item_1>, <item_2>, ...` sin tope fijo de ítems, conservando el identificador y el dato clave de cada elemento (RF-100). |
| **¿Incluir `W_SUBSET_OF_PREVIOUS`, cooldown en disco o configuración `[search.hints]`?** (2026-12-01) | Descartados: `W_COSTLY_SCAN` usa constantes fijas (150 lecturas y 3000 ms), es independiente del estado (sin cooldown ni datos personales en disco) y aplica a todos los modos de `search` (plano, `--group-by` y `--count`) (RF-99). |
| **¿Depender de otras búsquedas de cuerpo para el texto del hint de `W_COSTLY_SCAN`?** (2026-12-01) | No: el aviso es independiente y su texto orienta a filtrar los resultados locales o a usar `show UID` en lugar de repetir el escaneo (RF-99). |
| **¿Cómo deben instalar el servidor MCP y la skill los comandos `mailquery mcp install` y `mailquery skill install`?** (2026-12-06) | Ambos son de solo lectura y nunca editan archivos de configuración de terceros; por defecto imprimen un prompt conciso listo para copiar y pegar en cualquier harness, con `--json` devuelven la especificación estructurada y `skill install --print` imprime el `SKILL.md` íntegro (ADR-54, RF-102, RF-103). |
| **¿Qué canales de distribución y scripts cubre esta evolución?** (2026-12-06) | PyPI (`pipx` / `uv`) es el único canal cubierto (su publicación no forma parte del alcance); los scripts `scripts/install.*` y `skills/install.*` se mantienen actualizados en el repositorio pero deprecados (RF-101). |
| **¿Cómo debe gestionar carpetas `mailquery init`?** (2026-12-06) | `init` nunca lista carpetas (una cuenta puede tener cientos); solo selecciona cuentas y las declara con `INBOX` por defecto, mostrando al final el hint para descubrir carpetas con `mailquery mailboxes --text --account` y añadirlas con `mailquery config add`. |
| **¿Qué queda dentro y fuera del alcance entre `config`, `completion` y dependencias TUI?** (2026-12-06) | `mailquery config` entra en el alcance; `mailquery completion` queda fuera; `mailquery init` se implementa con la biblioteca estándar de Python sin nuevas dependencias de runtime. |
| **¿Cómo interactúan `init` y `config` con plugins externos?** (2026-12-06) | Sin cambios en `PLUGIN_API = 1`; usan `accounts()`, `mailboxes()` y `resolve_mailbox()` de `MailBackend`, toleran fallos de plugins en `init` mostrando su `hint` y nunca leen ni escriben `~/.mailquery/<driver>.toml`. |
