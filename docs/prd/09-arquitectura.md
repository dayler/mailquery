---
aliases: ["Sección 9", "Arquitectura"]
tags: [prd]
---

## 9. Arquitectura

### 9.1 Vista de componentes

**Figura: Vista de componentes**

```mermaid
flowchart LR
    H[Harness de agentes] -->|argv / JSON| CLI[cli.py]
    H -->|JSON-RPC por stdio| CLI
    CLI -->|mcp serve| MCP[mcp_server.py<br/>protocolo, esquemas desde el parser, argumentos]
    MCP -->|proceso hijo por llamada| CHILD[mailquery comando<br/>la misma CLI]
    CLI --> CFG[config.py]
    CLI --> LOG[logging_setup.py]
    CLI --> SR[search.py]
    CLI --> OUT[output.py]
    CLI --> STT[state.py<br/>cursor por driver]
    CLI --> UID[uid.py<br/>uid driver:native_id]
    CLI --> REG[backends/registry.py<br/>solo entry points mailquery.backends]
    CLI --> PLAT[mailquery._platform<br/>primitivas puras de runtime]
    CLI -->|init| INIT[init_wizard.py<br/>única detección de SO y clientes]
    CLI --> ATT[attachments/<br/>bloqueo del mensaje, sanitización, staging, límites, caché y manifiesto]
    SR --> API[[mailquery.plugins<br/>plugin_api = 1 y PluginContext]]
    CFG --> API
    ATT -->|bytes decodificados| API
    REG -->|carga diferida si está declarado| API
    API -->|servicios del núcleo| SRV[short_id, cache.db, warnings, log, timeout]
    ATT -->|staging y publicación atómica 0600| CACHE[(~/.mailquery/attachments/DRIVER/NATIVE_ID/)]
    CRON[cron externo<br/>limpieza de la caché] -.->|borra fuera de la app| CACHE
    API -.->|entry point| AM[mailquery_plugins.apple_mail]
    API -.->|entry point| OL[mailquery_plugins.outlook]
    API -.->|entry point| PLG[Plugin externo cualquiera]
    AM --> AST[store / emlx / accounts]
    AST -->|solo lectura| EI[(Envelope Index)]
    AST -->|solo lectura| EM[.emlx]
    AST -->|solo lectura| ADS[(Accounts4.sqlite)]
    OL --> COM[com_proxy.py<br/>proxy de solo lectura con lista blanca]
    OL --> NID[native_ids.py<br/>ids cortos y caché de ids nativos]
    NID -->|SQLite| NDB[(~/.mailquery/db/cache.db)]
    COM -->|sin lanzar Outlook| OUTW[(Outlook clásico en ejecución)]
    STT -->|atómico| STATE[(~/.mailquery/state.json)]
    LOG -->|texto o JSON Lines, rotación por tamaño| LOGF[(~/.mailquery/logs/<br/>mailquery.log o mailquery.jsonl)]
    MCP -->|event=call| LOG
```

### 9.2 Responsabilidades de módulos

**Tabla: Responsabilidades de cada módulo**

| Módulo | Responsabilidad | No debe |
|--------|-----------------|---------|
| `__init__.py` | Versión del paquete (`__version__`), única declaración de su número. | Importar plugins. |
| `__main__.py` | Entrada `python -m mailquery` hacia `cli.main`. | — |
| `cli.py` | Parsear argumentos (incl. `-h`), resolver los plugins declarados (cargándolos solo si están declarados en `config.toml`) y despachar comandos (incluido `attachment`), mapear errores a códigos de salida. Opción `--strip-links` en `search`, `new` y `show`; textos de error saneados. Rechazar en `attachment` solo los drivers `attachments: "none"` (RF-48) y pasar al motor de adjuntos el tope de `[commands.attachments].timeout_seconds` (RF-49). Opción `--keep-quoted` en `search`, `new` y `show` (RF-91) con su texto de ayuda y la de `--fields` de `show` actualizada; opciones `--fields` (`search`, `new`, `show` y `mailboxes`), `--group-by` y `--count` (`search`) y su validación (RF-68–RF-71, RF-78); `doctor --failures` (RF-74); línea de `doctor` en la ayuda general (RF-75); sección `plugins` de `doctor`: llamar a `doctor_checks()` de cada plugin declarado, resolver sus bloques `[scope]` y emitir `W_PLUGIN_UNAVAILABLE` por cada plugin fallido o incompatible, también con `--failures` (RF-79, RF-74, RF-114, RF-117). Degradación parcial en `search`, `new` y `mailboxes` con `W_PLUGIN_UNAVAILABLE` (RF-114) y error directo en `show`/`attachment` dirigido (RF-114). Opción de depuración `--show-native-id` en `show` (RF-83). Opción global `--compact` antes del subcomando, que propaga el formato compacto a toda salida JSON, incluidos los errores previos al despacho (RF-93). Despachar `mcp serve` hacia `mcp_server.py` con solo `[runtime.logging]` y `commands.mcp.max_bytes` de la configuración y registrar sus eventos `start` y `end` (RF-84). | Contener SQL, COM ni parseo MIME; aceptar `--strip-links` en otros comandos; abrir red; validar el SO por cliente fuera de `init`. |
| `config.py` | Cargar y validar `~/.mailquery/config.toml`; exigir el prefijo `<driver>:` en `[scope."<driver>:<cuenta>"]` (RF-115) y resolver cuentas y carpetas permitidas contra la API de plugin, dentro del driver de cada bloque `[scope]`; validar `[commands.attachments]` (incluido `timeout_seconds`, RF-49) y `[commands]` (`url_display`, RF-63). | Leer el store ni crear configuración. |
| `search.py` | Lógica común: filtros, comodines, acotamiento, dedupe dentro de cada driver, merge multi-driver con orden total, paginación, cursores de `new` por driver (RF-115), armado de mensajes en el modelo común. Aplicar A2 a ambos lados de la comparación de los filtros de texto; armar los mensajes de `search`/`new`/`show` con el mismo constructor de metadatos y de cuerpo, con los campos de contenido saneados, el modo de URL de RF-54, el cuerpo procesado según §12.12, el corte del texto citado y el cálculo de `quoted_chars` sobre los segmentos de cita del plugin o sobre su `body_text` (RF-91, ADR-52) y los warnings de contenido por mensaje (RF-55–RF-61). Armar la fila por defecto y la de `--fields`, los grupos y el recuento, y los warnings según RF-72, sin pedir al backend lo que no se entrega (RNF-22); el `hint` de RF-76 con el alcance ya resuelto; `mailboxes` agrupado por cuenta con los campos de `--fields`, pidiendo los contadores al backend solo si se piden (RF-77, RF-78) y sin la relación de stores excluidos (RF-117). Avisar a cada driver de los mensajes impresos (RF-82). | Acceder al store directamente; renderizar; cambiar el bloqueo, la caché o los adjuntos; excluir un mensaje por su contenido. |
| `state.py` | Cursores por driver (`cursors["<driver>"]`) con anillo de uids prefijados en `schema: 3`, sin migración de esquemas anteriores (RF-115); lock de ejecución con reintentos y pausas crecientes (POSIX y Windows; RF-89), escritura atómica. | Guardar contenido de correos. |
| `output.py` | Serializar JSON estable (formateado con 2 espacios o, con `--compact`, en una sola línea sin sangría, RF-93), snippets y truncados. Saneado del texto (A2); paso a línea de las hojas `<style>` con `css-inline` y conversión HTML → texto con omisión y conteo de elementos ocultos (A3) y con marcas de cita y de reenvío en segmentos (RF-91, ADR-52); corte del texto citado con sus marcadores, A2 por segmento y truncado que no parte un marcador; detección de URLs y de sus dominios, modos de visualización con punycode (A4) y conteos (A5); texto fijo de `content_notice` (RF-66). | Escribir logs; cargar hojas enlazadas, remotas o locales; resolver ni abrir URLs. |
| `logging_setup.py` | Logger en texto (`mailquery.log`, formato log4j) o en JSON Lines (`mailquery.jsonl`, RF-88), con rotación por tamaño y redacción; eventos con sus campos `clave=valor` para los dos formatos. | Escribir en `stdout`; tocar el archivo del otro formato. |
| `telemetry.py`, `telemetry_hooks.py` | Telemetría local de desarrollo (RF-119, RF-120, RNF-24): `telemetry_hooks.py` evalúa `config.telemetry.enabled` en los callers del CLI y `doctor` sin importar `telemetry` ni medir nada cuando está deshabilitada; con `enabled = true`, `telemetry.py` construye el registro de 11 claves a partir de la salida ya serializada (`output.write_json()` o el texto renderizado), extrae `result` con errores y warnings estructurados y escribe/rota `~/.mailquery/logs/queries.jsonl` o `queries.csv` (`0600`, 5 respaldos) de forma best-effort. No interactúa con `mailquery.plugins` ni `PluginContext` ni consulta el SO directamente. | Depender de la API de plugins, serializar dos veces la salida o modificar `exit_code`, `stdout` o `stderr`. |
| `errors.py` | Errores del producto con `code`, código de salida y `hint` (§12.6). | — |
| `uid.py` | Formato `"<driver>:<native_id>"` (RF-38): validación con prefijo `<driver>:` obligatorio en entrada y salida (RF-115), driver desconocido e identificador estable de 32 hex para rutas largas. | Abrir el store ni leer la configuración. |
| `native_ids.py` | Librería de ids cortos y caché de ids nativos (RF-80): cálculo del id corto, conexión a `~/.mailquery/db/cache.db` y operaciones de asignar, registrar, resolver y descartar. La usan los drivers que lo deciden. | Ser llamada por los comandos del núcleo; guardar contenido de correos. |
| `plugins/api.py` | API pública de plugin `plugin_api = 1`: capacidades (incluidas `execution` y `accepts_uuid_prefix`), enum de `reason`, `PluginError` (con `plugin_code`), `PluginContext` (con `short_id`, `native_ids`, `emit_warning`, `log_event`, `abort_on_timeout`), timeouts, `@classmethod check_compatibility()` y la envoltura de cada llamada a un driver que mapea `reason` a `code`/`exit` (RF-36, RF-50, RF-116, RF-118, RNF-21); el corte duro de RNF-21 solo para `Capabilities.execution = "worker_thread"`, también en la entrega de los bloques de un adjunto y en `doctor_checks()` (RF-79). Las llamadas a los dos ganchos opcionales del driver (RF-82, RF-83) y a `load_headers()` (RF-118) siguen las reglas de las demás llamadas a un plugin; el contexto de plugin da el acceso a la base de la caché de ids nativos de su driver, que se abre en su primera operación (RF-80). | Depender de un plugin concreto; ignorar `Capabilities.execution`. |
| `plugins/__init__.py` | Superficie pública que importa un plugin: reexporta la API 1 completa de `plugins/api.py` (`MailBackend`, filas del modelo, `BodySource`, `Uid`, `MessageNotFound`, `Capabilities`, `DriverMetadata`, `PluginContext`, `PluginError`, `Reason`) y `short_id`/`SHORT_ID_ALPHABET` (RF-80, RF-118). La base de la caché de ids nativos no se importa: el plugin la recibe en su contexto. | Importar plugins ni el store. |
| `plugins/runtime.py` | Envoltorio de llamadas a plugins: hilos de trabajo o ejecución directa según `Capabilities.execution`, reporte de `E_CLIENT_TIMEOUT`, servicios de contexto y entrega de bytes de adjuntos. | Depender de un plugin concreto. |
| `backends/registry.py` | Descubrir plugins por `mailquery.backends`, validar `driver` (sin nombres reservados), `plugin_api` y capacidades, detectar duplicados, invocar `check_compatibility()` antes de instanciar, importar solo los declarados y dar la metadata de versión de `--version` (RF-33, RF-114). | Importar drivers no declarados; importar plugins en `--version`. |
| `backends/base.py` | Interfaz de backend y tipos base del modelo común (§11.1). | Depender de un cliente concreto. |
| `_platform.py` | Primitivas puras de portabilidad del runtime de Python sin conocimiento de clientes ni plugins: bloqueos `fcntl`/`msvcrt`, permisos `0600`/`0700`, límites de ruta (`PATH_MAX`/240 B), consola ANSI y flags de `subprocess` (RF-112). | Consultar clientes de correo ni validar SO ligado a plugins. |
| `init_wizard.py` | Asistente `mailquery init` (RF-106): único comando autorizado a inspeccionar el SO para detectar clientes instalados y ofrecer guías de permisos; selección de cuentas sin listar carpetas. | Validar SO para cargar plugins ni abrir stores fuera de su propósito. |
| `mailquery_plugins/apple_mail/` | Plugin independiente `apple_mail` (RF-113): `backend.py` sobre `store.py`, `emlx.py` y `accounts.py`; consultas de búsqueda de Apple Mail, cuerpo según RF-53, cabeceras de A6 con `load_headers(row)` y segmentos de cita; declara `readonly: "structural"` y `network: false`. | Importar módulos de `mailquery` fuera de `mailquery.plugins`; cambiar el contrato de macOS (RNF-11). |
| `mailquery_plugins/apple_mail/store.py`, `emlx.py`, `accounts.py` | Acceso read-only al store de Apple Mail (§9.3). `emlx.py` elige el cuerpo según RF-53, entrega la primera `Authentication-Results` y `Reply-To` (RF-60, RF-61) y, con los segmentos de cita y la prueba de respuesta del mensaje, los datos de RF-91, y lee el cuerpo solo cuando se entrega o lo pide `--text` (RNF-22); `store.py` lista las carpetas sin recontar sus mensajes cuando `mailboxes` no pide contadores (RF-78). | Ser importados por el plugin Outlook; recurrir al texto plano cuando el HTML no da texto; recontar las carpetas sin `total` ni `unread`. |
| `mailquery_plugins/outlook/backend.py` | Plugin independiente `outlook` (RF-113): traducción Outlook → modelo común (§11.3), alcance de stores (§15.7), chequeos de `doctor` (§12.8). Elegir el cuerpo según RF-53, con `BodyFormat` en la lista blanca COM; entregar la primera `Authentication-Results` y `Reply-To` de las cabeceras de transporte con `load_headers(row)` (RF-60, RF-61, RF-118); entregar, en la misma lectura del cuerpo, los segmentos de cita y las pruebas de respuesta de RF-91 (`PR_IN_REPLY_TO_ID`, `PR_INTERNET_REFERENCES` y la longitud de `PR_CONVERSATION_INDEX`, leídas con `PropertyAccessor.GetProperty`); no leer el cuerpo, los destinatarios ni los adjuntos si no se piden (RNF-22), ni los contadores de las carpetas en `mailboxes` si no se piden (RF-78). Emitir el id corto de cada mensaje y resolverlo en la caché de ids nativos (RF-81); registrar en el aviso los mensajes impresos (RF-82); declarar `execution = "direct"`, `readonly: "structural"` y `network: false`. | Usar objetos COM sin el proxy; abrir más items para elegir el cuerpo o leer cabeceras; importar módulos de `mailquery` fuera de `mailquery.plugins`. |
| `mailquery_plugins/outlook/com_proxy.py` | Único módulo que importa `win32com`; conexión sin lanzamiento, proxy de solo lectura con lista blanca (§9.3), reintento ante rechazo transitorio. | Exponer el objeto COM crudo. |
| `attachments/` | Motor de adjuntos: `catalog.py` (catálogo de extensiones y nombres reservados), `blocking.py` (reglas de nombre y *magic bytes*), `screening.py` (bloqueo del mensaje completo), `sanitize.py` (`sanitized_name`), `paths.py` (rutas de caché e identificador estable), `cache.py` (aciertos, manifiesto, staging y publicación atómica), `engine.py` (orden, límites, extracción, tope por adjunto de RF-49 y errores) y `active_content.py` (marcadores de contenido activo de RF-62); `__init__.py` define la plantilla de `W_ATTACHMENT_ACTIVE_CONTENT` (§10.3, §10.4). | Escribir fuera de `~/.mailquery/attachments/` y `~/.mailquery/tmp/`; recibir bytes de un plugin sin validarlos; descomprimir, abrir o bloquear por los marcadores de RF-62; contar A7 o un acierto de caché dentro del tope. |
| `mcp_server.py` | Servidor MCP por stdio (RF-84–RF-86): leer y escribir mensajes JSON-RPC, responder a `initialize`, `ping`, `tools/list` y `tools/call`, generar los esquemas de las herramientas desde el parser de la CLI, validar y traducir los argumentos, lanzar el proceso hijo `<intérprete> -P -m mailquery --compact` de cada llamada, armar el resultado sin re-serializarlo y serializar sus propios errores en formato compacto (RF-93) y registrar `event=call`. Interfaz: `serve(stdin, stdout, *, runner)`, `tool_definitions(parser)`, `build_argv(tool, arguments)`, el protocolo `ToolRunner` (`run(argv) -> ToolOutcome`) y `ToolOutcome` (`stdout`, `exit_code`, `duration_ms`). | Cargar plugins, instanciar drivers ni abrir un store; leer la configuración salvo `[runtime.logging]` y `commands.mcp.max_bytes`, el estado o el correo; abrir red; mantener abierto el log entre eventos; escribir en `stdout` fuera del protocolo; importar módulos fuera de la biblioteca estándar y de `mailquery`. |

La reorganización detallada de firmas se documenta en `docs/INTERFACES.md`; este PRD manda sobre él.

### 9.3 Garantía de solo lectura de cada plugin

- **`apple_mail`:** lee el `Envelope Index` (metadatos), los `.emlx` (cuerpos) y `Accounts4.sqlite` (etiquetas de cuenta), todos en solo lectura impuesta por el sistema. Si existe el `-shm` del `Envelope Index` (Mail abierto), lee la base viva (estrategia `live_ro`); si no existe, lee una copia en `~/.mailquery/tmp/` (estrategia `copy_ro`), para no crear archivos dentro del store. Declara `readonly: "structural"` y `network: false` como plugin estándar.
- **`outlook`:** el Outlook Object Model es de lectura y escritura, así que la garantía se impone en capas: se conecta solo a un Outlook ya abierto (ADR-13); todo objeto de Outlook pasa por un proxy de solo lectura con lista blanca que rechaza cualquier otra operación con `E_INTERNAL` antes de que llegue a Outlook, y el resto del código nunca ve el objeto sin el proxy; solo se leen carpetas e items de stores locales (§15.7); la caché de `pywin32` queda en `~/.mailquery/tmp/gen_py`; y toda llamada tiene el timeout de RF-31. Excepción para adjuntos: el proxy autoriza solo `Attachment.SaveAsFile` (nunca `GetTemporaryFilePath`) para materializar un adjunto ya descargado en el staging `~/.mailquery/tmp/staging/` (§4); el backend comprueba que el archivo materializado sea regular y esté dentro de su sesión antes de leerlo y lo borra siempre (RNF-13). Estrategia `com_readonly`; declara `readonly: "structural"`, `network: false` y `execution: "direct"`.

### 9.4 Flujo de `show` y `attachment`

**Figura: Flujo de `show` y `attachment`**

```mermaid
sequenceDiagram
    autonumber
    participant H as Harness / Agente
    participant Core as Núcleo
    participant REG as Registro
    participant BK as Driver del prefijo
    participant ST as Staging en tmp/
    participant FS as Caché de adjuntos

    Note over H,FS: Parte 1: show, solo lectura del correo
    H->>Core: mailquery show apple_mail:83143
    Core->>Core: Valida uid y separa driver y native_id
    Core->>REG: Carga diferida del driver apple_mail
    REG-->>Core: Driver con API 1, capacidades y orden nativo
    Core->>BK: find_message 83143 más load_body
    BK-->>Core: Mensaje con 3 adjuntos: factura.pdf, Factura Octubre 2026.pdf y recibo.pdf
    loop Para cada adjunto
        Core->>Core: Si el nombre es seguro, calcula sanitized_name
        Core->>FS: ¿Existe sanitized_name como archivo regular?
        FS-->>Core: Si existe, cached_path; si no, null
    end
    Core-->>H: JSON con uid apple_mail:83143 y attachments con index, name y cached_path

    Note over H,FS: Parte 2: attachment, bloqueo del mensaje y staging
    H->>Core: mailquery attachment apple_mail:83143 --index 2
    Core->>Core: Valida args, uid, config, enabled, driver y capacidades
    Core->>BK: attachments 83143, metadatos ordenados
    Core->>Core: Bloqueo de nombres de todos los adjuntos del mensaje
    alt Cualquier nombre bloqueado
        Core-->>H: E_ATTACHMENT_BLOCKED (exit 4), nada escrito
    end
    Core->>Core: Límites con tamaño conocido
    alt Excede límites
        Core-->>H: E_ATTACHMENT_TOO_LARGE (exit 4), nada escrito
    end
    Core->>BK: attachment_stream 83143, index
    BK-->>Core: bytes decodificados en stream
    Core->>Core: ¿Primer bloque con magic bytes ejecutable? Antes de escribir
    alt Contenido bloqueado
        Core-->>H: E_ATTACHMENT_BLOCKED (exit 4), nada escrito
    end
    Core->>ST: Escribe en staging 0600 validando tamaño en streaming
    alt Fallo de lectura, timeout o límite excedido
        Core->>ST: Limpia staging
        Core-->>H: E_ATTACHMENT_UNAVAILABLE, E_ATTACHMENT_UNREADABLE, E_ATTACHMENT_TOO_LARGE o E_CLIENT_TIMEOUT
    end
    Core->>FS: publica staging en la caché de forma atómica al validar el mensaje completo
    Core->>Core: A7: marcadores de contenido activo en los bytes de cada adjunto devuelto
    Core-->>H: JSON con uid, output_dir, count, attachments y warnings
```

En `attachment`, después de extraer o servir desde la caché cada adjunto, se buscan los marcadores de RF-62 en sus bytes y se añade `W_ATTACHMENT_ACTIVE_CONTENT`.

En `attachment`, un driver `"remote"` sigue el mismo flujo que uno `"local"` (RF-48).

`show` no escribe en el correo, en el estado ni en la caché de adjuntos. Con un driver que usa la caché de ids nativos, puede crearla y borrar la fila de un mensaje *ausente confirmado* (RF-41, RF-81).

### 9.5 Flujo de un mensaje en `search`, `new` y `show`

**Figura: Flujo de un mensaje en `search`, `new` y `show`**

```mermaid
flowchart LR
    B[Cuerpo del backend<br/>HTML si existe] --> I[Hojas style en línea<br/>css-inline]
    I --> H[HTML → texto<br/>omite ocultos A3]
    H --> S[Saneado A2]
    S --> WH[W_HIDDEN_CONTENT]
    WH --> J
    N[Asunto y nombres] --> SN[Saneado A2]
    S --> M[Matching de --text]
    SN --> MS[Matching de --subject/--from/--to/--cc]
    S --> Q[Corte del texto citado<br/>y marcadores RF-91]
    Q --> C[Conteo de URLs A5]
    SN --> C
    C --> U[Modo de URL A4]
    U --> O[snippet o truncado de show]
    O --> J[JSON]
    SN --> UN[Modo de URL A4]
    UN --> J
    C --> W[W_EXTERNAL_LINKS<br/>W_SCRIPT_LINK, W_LONG_URL]
    W --> J
    C --> D[W_NON_ASCII_DOMAIN<br/>URLs y direcciones]
    D --> J
    A[Authentication-Results<br/>y Reply-To] --> R[W_SENDER_AUTH_FAILED<br/>W_REPLY_TO_MISMATCH]
    R --> J
```

En `search`, `new` y `show`, el núcleo decide antes de consultar al backend qué campos se entregan y solo pide lo que se entrega o necesita un filtro (RNF-22); filtros, deduplicación, agrupación y procesamiento de F1: §12.12, puntos 8 y 9.

### 9.6 Flujo de una llamada de `mcp serve`

El harness lanza `mailquery mcp serve` al abrir su sesión. El servidor atiende las peticiones en serie y ejecuta cada `tools/call` como un proceso hijo de la CLI con `--compact`, cuyo JSON compacto devuelve tal cual (RF-84, RF-86, RF-93, ADR-51).

**Figura: Secuencia de una llamada MCP**

```mermaid
sequenceDiagram
    autonumber
    participant H as Harness
    participant S as mailquery mcp serve
    participant C as mailquery search (hijo)
    H->>S: initialize
    S-->>H: serverInfo, capabilities.tools
    H->>S: notifications/initialized
    H->>S: tools/list
    S-->>H: search, new, show, attachment, mailboxes, doctor
    H->>S: tools/call search {since: "1w", unread: true}
    S->>S: Valida parámetros y arma argv
    S->>C: mailquery search --since=1w --unread
    C-->>S: stdout JSON, exit 0
    S-->>H: content text = JSON, isError false
    H->>S: cierra stdin
    S-->>H: termina con exit 0
```

Un parámetro inválido no lanza el proceso hijo y devuelve `E_USAGE`; un hijo que termina con un código distinto de 0 da `isError: true`; un hijo que no escribe un objeto JSON da `E_INTERNAL` y el servidor sigue sirviendo (RF-86).

---
