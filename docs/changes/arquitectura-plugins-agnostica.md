---
aliases: ["Arquitectura orientada a plugins y núcleo agnóstico del SO"]
tags: [cambio]
---

# Arquitectura orientada a plugins y núcleo agnóstico del SO

**Tipo:** cambio
**Base:** PRD 2.24
**Fecha:** 2026-12-27
**Aprobación:** Ariel Dayler Salazar Hinojosa, 2026-12-28
**Paquete:** 3.0.0 (mayor)

## Estado

implementado

## Contexto

Aunque `mailquery` incorporó plugins de backend en la versión 2.1 del PRD, la evolución histórica (macOS + Apple Mail en v0.x, Windows + Outlook en v1.0 y plugins añadidos encima en v2.1–v2.24) dejó una arquitectura híbrida en la que el núcleo conoce y privilegia a `apple_mail` y `outlook`:

- El núcleo contiene constantes, parámetros y ramas por cliente (`_INTERNAL_DRIVERS`, `_BUILTIN_DRIVERS`, `RESERVED_DRIVER_NAMES`, `backends/__init__.py`, `native_driver()`, `mail_root`/`accounts_db`/`_platform_override`, dependencias de `doctor` en `cli.py`, migración legacy de `state.json` `schema: 1`, `labels_available`, `excluded_stores()`, `ExcludedStoreError`, `source.emlx_path`, `global_message_id`, `E_OUTLOOK_NOT_RUNNING`, `E_DB_BUSY`, `E_ACCOUNT_LABELS_UNAVAILABLE`, `backend=` en `event=start` y códigos de warning de Apple Mail/Outlook en `warnings.py`).
- `apple_mail` y `outlook` importan módulos internos del núcleo (`store`, `emlx`, `accounts`, `output`, `errors`, `config`, `native_ids`, `logging_setup`, `cli`, `backends.base`) y usan ganchos privados (`load_headers`, segmentos HTML de citas, exclusión del corte duro en hilo aparte) que no están disponibles en la API pública `mailquery.plugins`.
- Un fallo de compatibilidad de SO o de disponibilidad en un driver declarado aborta todo el comando (ADR-25), impidiendo operar con los demás plugins configurados y sanos.
- Hoy un plugin no puede propagar su propio catálogo de errores ni extender el catálogo de warnings sin modificar el núcleo.
- Hoy no es posible extraer `apple_mail` u `outlook` como plugins independientes sin reescribir ambos y el núcleo.

El objetivo de esta unidad es consolidar una **arquitectura orientada a plugins pura y sin excepciones** antes de publicar `3.0.0` (incrementando la pre-release alpha vigente en `src/mailquery/__init__.py` de `3.0.0a8` a `3.0.0a9`):

- Núcleo 100 % agnóstico de clientes de correo y sin validaciones de SO ligadas a clientes ni plugins (salvo `mailquery init` para descubrir clientes instalados y un único módulo interno `_platform.py` dedicado exclusivamente a primitivas puras de portabilidad del runtime de Python).
- `apple_mail` y `outlook` convertidos en plugins completamente independientes, sin privilegios, empaquetados como paquetes hermanos instalados por defecto con `mailquery` (`src/mailquery_plugins/apple_mail/` y `src/mailquery_plugins/outlook/`), consumiendo exclusivamente `mailquery.plugins`.
- Carga dinámica únicamente de plugins declarados en `config.toml`, validación de compatibilidad de SO a cargo de cada plugin, degradación parcial con `W_PLUGIN_UNAVAILABLE` cuando quedan plugins sanos y cursor por driver en `state.json` (`schema: 3`) y en la salida JSON de `new` (`cursors`).
- Contrato de errores plano y uniforme (`ok`, `command`, `code`, `errors`, `hint`) para 1 o N fallos, con propagación del catálogo de errores propio de cada plugin (`plugin_code`) y catálogo extensible de warnings por plugin (`W_*`).
- Servicios del núcleo independientes del SO (`short_id`, `cache.db`, caché de adjuntos, logging y aborto por timeout ininterrumpible) disponibles para cualquier plugin a través de `mailquery.plugins` y `PluginContext`, los use o no.

**Alternativas descartadas:**

- Mantener `apple_mail` y `outlook` dentro de `src/mailquery/backends/` confiando solo en disciplina manual: no impide acoplamientos accidentales y dificulta su extracción a paquetes independientes.
- Subir a `plugin_api = 2`: innecesario porque `3.0.0` todavía no está publicada en PyPI; se amplía `plugin_api = 1` limpiamente.
- Mantener el prefijo `<driver>:` opcional en `config.toml`/`uid`/opciones CLI o una clave `[runtime].default_driver`: perpetúa ambigüedad o acoplamiento de entrada; exigir `<driver>:` siempre antes de publicar `3.0.0` deja el contrato uniforme y explícito.
- Mantener el objeto anidado `error: {...}` o un campo paralelo `failures` para fallos múltiples: duplica estructura y complica el consumo por el harness; el sobre plano con `code` + lista `errors[]` cubre 1 y N fallos con una sola gramática.
- Mantener cursor global único en `state.json` con degradación parcial: arriesga perder correos de un plugin temporalmente caído cuando otro plugin sano avanza el cursor global.
- Conservar `E_ACCOUNT_LABELS_UNAVAILABLE` y `E_DB_BUSY` en el núcleo: son detalles específicos de Apple Mail que se expresan limpiamente con `W_ACCOUNT_LABELS_UNAVAILABLE` + `E_CONFIG_ACCOUNT_UNKNOWN` y `E_CLIENT_BUSY` con `plugin_code`.

**Preguntas abiertas:** Ninguna (todas resueltas en la sección «Decisiones»).

## Requerimiento

### Resumen

1. El núcleo de `mailquery` deja de conocer la existencia de `apple_mail`, `outlook` o cualquier otro cliente de correo. Desaparece el concepto de «backend nativo» o «driver interno», incluido el campo `backend=` del log `event=start`.
2. Toda validación de SO ligada a clientes de correo o plugins queda prohibida en el núcleo. Las únicas excepciones explícitas son:
   - `mailquery init`, único sitio autorizado para inspeccionar el SO con el fin de detectar clientes de correo instalados y ofrecer guías de permisos del sistema.
   - `src/mailquery/_platform.py`, único módulo interno que encapsula primitivas puras de portabilidad del runtime de Python sin relación con clientes ni plugins (locks `fcntl`/`msvcrt`, permisos `0600`/`0700`, límites de ruta `PATH_MAX`/240 B, consola ANSI y flags de `subprocess`).
   - Impresión informativa de la plataforma en `--version`.
3. `apple_mail` y `outlook` se trasladan a paquetes hermanos bajo `src/mailquery_plugins/` (`mailquery_plugins.apple_mail` y `mailquery_plugins.outlook`), instalados por defecto con `mailquery` y registrados únicamente mediante entry points `mailquery.backends`. No tienen privilegios ni nombres reservados y solo importan de `mailquery.plugins` (y biblioteca estándar o sus propias dependencias de plataforma).
4. El prefijo `<driver>:` pasa a ser obligatorio siempre en `[scope."<driver>:<cuenta>"]`, en `uid` (`"<driver>:<native_id>"`) y en las opciones de cuenta de CLI (`mailboxes --account`, `config add`, `config remove`, `init --yes --account`). `state.json` pasa a `schema: 3` con `cursors["<driver>"]`, `mailquery new` emite `cursors: {"<driver>": {"previous", "current"}}` y se elimina la migración legacy `schema: 1 → 2`.
5. Todo plugin se descubre por entry points y se carga dinámicamente **solo si está declarado en `config.toml`** (sin configuración adicional). Al cargarse, valida su compatibilidad de SO/entorno mediante `@classmethod check_compatibility(cls)`. Un driver no instalado en `[scope]` sigue fallando con `E_DRIVER_UNKNOWN` (exit 2). Si un plugin instalado falla por incompatibilidad de SO o disponibilidad en `search`, `new` o `mailboxes`, el núcleo registra el fallo en el log, emite `W_PLUGIN_UNAVAILABLE` y continúa con los plugins sanos (`exit 0`); si todos fallan o en `show`/`attachment` dirigido a un `uid` de ese plugin, devuelve error (`exit != 0`). En `doctor`, cada plugin declarado fallido o incompatible también emite `W_PLUGIN_UNAVAILABLE`.
6. El contrato de errores JSON pasa a una estructura plana y uniforme (`ok`, `command`, `code`, `errors`, `hint`) para 1 o N fallos, generalizando `E_OUTLOOK_NOT_RUNNING` → `E_CLIENT_NOT_RUNNING` (`exit 6`), `E_DB_BUSY` → `E_CLIENT_BUSY` (`exit 5`), retirando `E_ACCOUNT_LABELS_UNAVAILABLE`, y permitiendo a cada plugin propagar su propio código de error (`plugin_code`) junto al código genérico del núcleo.
7. El catálogo de warnings adopta el mismo modelo extensible: el núcleo mantiene únicamente el catálogo genérico y cada plugin puede emitir sus propios códigos `W_*` tanto por mensaje (`BodyRow.warnings`) como por operación/sesión (`PluginContext.emit_warning(...)`), retirando propiedades específicas de cliente en `MailBackend` (`labels_available`, `excluded_stores()`, `ExcludedStoreError`) y el campo `excluded_stores` de `mailboxes` (JSON y `--text`), conservando en `AccountRow` únicamente un campo genérico opcional `excluded_reason: str | None`.
8. `doctor`, `--version` y `mailboxes` se unifican sin backend nativo; `source.emlx_path` se generaliza a `source.location`; `global_message_id` se generaliza a `dedupe_key`; y `__version__` sube de `3.0.0a8` a `3.0.0a9` con actualización completa de documentación, `SKILL.md`, `mcp_server.py`, textos `--help`, recetas, modelo de amenazas, ejemplos y scripts.

### Requerimientos

**RF-112. Núcleo agnóstico de clientes y de SO.** Prioridad M.

**Como** arquitecto y mantenedor de `mailquery`, **quiero** que el núcleo no contenga ninguna referencia a clientes de correo concretos ni validaciones de SO fuera de `init` y de las primitivas puras de portabilidad del runtime, **para** garantizar una arquitectura orientada a plugins sin excepciones ni privilegios ocultos.

Condiciones:

- **Sin referencias a clientes en el núcleo.** Ningún módulo de `src/mailquery/` (salvo ejemplos literales en textos de ayuda/mensajes o el asistente `init`) referencia `apple_mail` u `outlook`, ni importa módulos de `mailquery_plugins.*`.
- **Sin nombres reservados ni backend nativo.** Se eliminan `RESERVED_DRIVER_NAMES`, `_INTERNAL_DRIVERS`, `_BUILTIN_DRIVERS`, `backends/__init__.py` y `native_driver()`. Cualquier plugin puede declarar cualquier identificador válido `[a-z0-9_]{1,64}` siempre que no exista duplicado en el entorno.
- **Aislamiento de primitivas de runtime.** Las primitivas puras del sistema operativo necesarias para el runtime de Python (bloqueo de archivos, permisos de ficheros/directorios, límites de ruta, soporte ANSI en terminal y flags de `subprocess`) residen únicamente en `src/mailquery/_platform.py`; ningún otro módulo del núcleo consulta `sys.platform` ni `platform.system()`, con la única excepción de `init` (detección de clientes instalados) y `--version` (impresión informativa de la plataforma).
- **Sin parámetros de inyección específicos de cliente.** Se eliminan `mail_root`, `accounts_db` y `_platform_override` de `cli.py`, `config_cli.py` e `init_wizard.py`.
- **Log sin `backend=`.** El evento `event=start` de `logging_setup.py` elimina el campo `backend=<driver nativo>` y registra únicamente `command=<cmd> drivers=<lista>`.

Se comprueba con AC-179 y AC-180.

**RF-113. Plugins `apple_mail` y `outlook` independientes e instalados por defecto.** Prioridad M.

**Como** usuario y mantenedor de `mailquery`, **quiero** que `apple_mail` y `outlook` sean plugins completamente independientes instalados por defecto con `mailquery`, **para** poder extraerlos, sustituirlos o desarrollar nuevos plugins bajo exactamente el mismo contrato.

Condiciones:

- **Ubicación separada.** El código de `apple_mail` (incluidos sus módulos de acceso al store, `.emlx` y cuentas) vive en `src/mailquery_plugins/apple_mail/` y el de `outlook` (incluido su proxy COM) en `src/mailquery_plugins/outlook/`.
- **Instalación por defecto.** `pyproject.toml` empaqueta `mailquery` y `mailquery_plugins` en la distribución por defecto (incluyendo `src/mailquery_plugins` en `[tool.coverage.run]`) y registra `apple_mail` y `outlook` únicamente en `[project.entry-points."mailquery.backends"]`, sin respaldo estático especial en `BackendRegistry`.
- **Frontera de imports estricta.** Ningún módulo bajo `src/mailquery_plugins/` importa módulos internos de `mailquery` fuera de la superficie pública `mailquery.plugins`.
- **Contratos uniformes.** Ambos plugins reportan sus fallos a través de `PluginError(reason=..., plugin_code=..., hint=..., detail=..., log_message=...)` y sus warnings propios a través de `BodyRow.warnings` y `PluginContext.emit_warning(...)`.

Se comprueba con AC-180 y AC-181.

**RF-114. Carga dinámica, validación de SO por plugin y degradación parcial.** Prioridad M.

**Como** harness de agentes u operador multiplataforma, **quiero** que cada plugin se cargue solo si está declarado en `config.toml`, valide su propia compatibilidad de SO y, si falla, permita que `mailquery` siga operando con los plugins sanos registrando el aviso, **para** mantener la herramienta funcional aunque un `config.toml` compartido incluya plugins de otro sistema operativo o clientes no disponibles.

Condiciones:

- **Carga estrictamente bajo demanda.** Solo se importan e instancian los plugins con al menos un bloque `[scope."<driver>:<cuenta>"]` en `config.toml`, sin configuración adicional. Un plugin instalado y no declarado nunca se importa en comandos de datos ni en `doctor`.
- **Driver no instalado sigue siendo error de configuración.** Un `<driver>` declarado en `[scope]` que no está instalado en el entorno falla de inmediato con `E_DRIVER_UNKNOWN` (exit 2) y no degrada a `W_PLUGIN_UNAVAILABLE`.
- **Validación de compatibilidad previa a la instanciación.** Todo plugin implementa `@classmethod check_compatibility(cls) -> None` (parte de `plugin_api = 1`), invocado por el núcleo antes de instanciar `cls(context)`. Si el SO o el entorno base no son compatibles, lanza `PluginError(reason=Reason.OS_INCOMPATIBLE, plugin_code=..., ...)` (mapeado a `E_PLUGIN_INCOMPATIBLE`, exit 3).
- **Degradación parcial en `search`, `new` y `mailboxes`.** Si un plugin instalado y declarado falla al importarse, en `check_compatibility()` o al inicializarse/abrirse, el núcleo no aborta si queda al menos otro plugin declarado operativo: registra el error en el log, añade el warning `W_PLUGIN_UNAVAILABLE` con el formato `"W_PLUGIN_UNAVAILABLE: <driver> [<CODE>]: <message>"` o `"W_PLUGIN_UNAVAILABLE: <driver> [<CODE>|<PLUGIN_CODE>]: <message>"`, omite las cuentas de ese plugin y ejecuta el comando con los plugins sanos (`exit 0`).
- **Fallo total cuando no queda ningún plugin operativo.** Si todos los plugins declarados fallan en `search`, `new` o `mailboxes`, el comando falla con `ok: false` y `exit != 0`, incluyendo todas las líneas de fallo en `errors`.
- **Fallo directo en comandos por `uid`.** En `show` y `attachment`, si el `<driver>` de algún `uid` solicitado falla por incompatibilidad de SO o disponibilidad, el comando falla con `ok: false` y `exit != 0`, listando en `errors` todos los drivers fallidos.
- **Aviso en `doctor`.** En `doctor`, cada plugin declarado que falla por incompatibilidad de SO o disponibilidad aparece en `plugins[]` con su chequeo `plugin` en `ok: false` y además genera `W_PLUGIN_UNAVAILABLE` en `warnings` (y en la salida de texto).

Se comprueba con AC-182, AC-183, AC-184 y AC-189.

**RF-115. Prefijo `<driver>:` obligatorio y cursor por driver en `state.json` y `new`.** Prioridad M.

**Como** harness de agentes u operador, **quiero** que todo identificador de cuenta y todo `uid` lleven siempre el prefijo `<driver>:`, y que `new` mantenga un cursor independiente por driver en `state.json` y en su salida JSON, **para** eliminar toda inferencia por SO y evitar pérdidas de correo cuando un plugin falla temporalmente.

Condiciones:

- **Bloques `[scope]` y argumentos de cuenta siempre prefijados.** Todo bloque `[scope."<driver>:<cuenta>"]` y todo argumento de cuenta en `mailboxes --account`, `config add`, `config remove` e `init --yes --account` debe contener `<driver>:` válido (`[a-z0-9_]{1,64}`). Omitir `<driver>:` falla con `E_CONFIG_INVALID` (exit 2) en `config.toml` o `E_USAGE` (exit 2) en argumentos CLI, con un `hint` que muestra la forma `<driver>:<cuenta>`.
- **`uid` siempre prefijado.** Toda entrada de `uid` en `show`, `attachment` y `state.json` debe tener el formato `"<driver>:<native_id>"`. Un `uid` sin prefijo falla con `E_USAGE` (exit 2).
- **Cursor por driver en `state.json` (`schema: 3`).** `state.json` adopta `schema: 3` con `cursors: { "<driver>": { "last_date_received": ..., "last_uid": ..., "emitted_uids": [...], "lookback_seconds": ..., "updated_at": ... } }`, conservando el tope de anillo de 1.000 elementos en `emitted_uids` por driver. Cada plugin sano avanza únicamente su propio cursor; un plugin temporalmente no disponible, no declarado o desinstalado conserva su entrada en `cursors` intacta sin borrarse ni fallar.
- **Salida JSON de `mailquery new`.** `new` sustituye el campo raíz `cursor` por `cursors: { "<driver>": { "previous": <ISO-8601 | null>, "current": <ISO-8601 | null> } }`, con una entrada por cada plugin sano ejecutado. Si un subconjunto de plugins está en primera corrida (sin entrada previa en `state.json`), se aplica su ventana de `lookback` y se emite `W_FIRST_RUN` indicando los drivers afectados.
- **Retirada de migración `schema: 1`.** Se elimina la migración automática de `state.json` `schema: 1 → 2`. Un `state.json` con `schema != 3` falla con `E_STATE_CORRUPT` (exit 3) con un `hint` que indica renombrar o eliminar `~/.mailquery/state.json` para iniciar un cursor limpio.

Se comprueba con AC-185.

**RF-116. Contrato de errores plano y catálogo extensible de errores y warnings.** Prioridad M.

**Como** harness de agentes y autor de plugins, **quiero** un contrato de errores plano uniforme para 1 o N fallos y mecanismos extensibles para que cada plugin propague sus propios códigos de error y de warning, **para** diagnosticar fallos específicos de cualquier cliente sin romper la estabilidad de los códigos genéricos del núcleo.

Condiciones:

- **Sobre JSON plano cuando `ok: false`.** Toda respuesta de error JSON de primer nivel (CLI y errores propios de `mcp_server.py`) sustituye el objeto anidado `error: {...}` por las claves raíz `ok`, `command`, `code`, `errors`, `hint`. La lista parcial `failed[]` dentro de una respuesta `show` con `ok: true` conserva su formato por elemento.
- **Selección determinista de `code` y `exit`.** `code` es el código genérico del núcleo que fija el `exit` code del proceso. Ante múltiples fallos, manda siempre el primer fallo en orden determinista: primero los fallos del núcleo si existen; en su defecto, el primer plugin fallido en el orden de declaración en `config.toml` (o en el orden de los argumentos `uid` en `show`).
- **Generalización de códigos del núcleo.** `E_OUTLOOK_NOT_RUNNING` se generaliza a `E_CLIENT_NOT_RUNNING` (`exit 6`), `E_DB_BUSY` se generaliza a `E_CLIENT_BUSY` (`exit 5`) y se retira `E_ACCOUNT_LABELS_UNAVAILABLE` (`apple_mail` emite `W_ACCOUNT_LABELS_UNAVAILABLE` y resuelve por UUID; una etiqueta no resuelta devuelve `E_CONFIG_ACCOUNT_UNKNOWN`).
- **Gramática única de `errors[]`.** `errors` es una lista no vacía de cadenas de una línea (sin campo paralelo `failures` ni duplicados):
  - Error del núcleo: `"core [<CODE>]: <message>"`.
  - Error de plugin sin código propio: `"<driver> [<CODE>]: <message>"`.
  - Error de plugin con código propio: `"<driver> [<CODE>|<PLUGIN_CODE>]: <message>"`.
- **Acción sugerida `hint`.** `hint` es una cadena única en raíz (o `null` si no aplica), saneada según los límites de §12.6.
- **Catálogo propio de errores por plugin y mapeo de `Reason`.** `PluginError` acepta `plugin_code: str | None = None` (validado contra `[A-Z0-9_]{1,64}`; si es inválido se descarta con saneado). `Reason` añade seis valores nuevos con mapeo cerrado en el núcleo:
  - `OS_INCOMPATIBLE` → `E_PLUGIN_INCOMPATIBLE` (`exit 3`).
  - `CLIENT_NOT_RUNNING` → `E_CLIENT_NOT_RUNNING` (`exit 6`).
  - `CLIENT_UNSUPPORTED` → `E_CLIENT_UNSUPPORTED` (`exit 3`).
  - `DEPENDENCY_MISSING` → `E_DEPENDENCY_MISSING` (`exit 3`).
  - `STORE_NOT_FOUND` → `E_STORE_NOT_FOUND` (`exit 3`).
  - `SCHEMA_UNSUPPORTED` → `E_SCHEMA_UNSUPPORTED` (`exit 3`).
- **Catálogo extensible de warnings por plugin.** El núcleo conserva únicamente su catálogo genérico de warnings (añadiendo `W_PLUGIN_UNAVAILABLE`). Cada plugin puede emitir códigos propios `W_*` (validados contra `W_[A-Z0-9_]{1,62}`) tanto a nivel de mensaje (`BodyRow.warnings`) como a nivel de operación/sesión (`PluginContext.emit_warning(code, detail)`). `warnings.py` agrupa y renderiza cualquier código `W_*` de forma genérica sin conocer códigos específicos de ningún cliente.

Se comprueba con AC-182, AC-183, AC-186 y AC-187.

**RF-117. `doctor`, `--version` y `mailboxes` unificados sin backend nativo.** Prioridad M.

**Como** operador o harness de agentes, **quiero** que `doctor`, `--version` y `mailboxes` traten todos los plugins de manera uniforme sin campos ni bloques específicos de un cliente concreto, **para** operar de forma predecible en cualquier plataforma.

Condiciones:

- **`doctor` sin bloque nativo.** `checks[]` de primer nivel contiene únicamente los chequeos comunes del núcleo (`python`, `home`, `driver`, `config`, `state`, `lock`). Todos los plugins declarados en `config.toml` —incluidos `apple_mail` y `outlook`— se reportan de forma uniforme dentro de `plugins[]`, cada uno con sus `doctor_checks()` y su chequeo `config` de resolución de cuentas/carpetas.
- **`doctor` sin cuentas declaradas.** Si no existe `config.toml` o no hay bloques `[scope]`, `plugins` es `[]`, `checks[]` evalúa el núcleo sin abrir ningún plugin y `ok` refleja los chequeos comunes.
- **`--version` sin `backend` ni filtro por SO.** El formato pasa a `mailquery <versión> (Python <x.y.z>; <plataforma>; drivers: <driver> <versión>, ...)`. Lista alfabéticamente todos los plugins descubiertos por metadata de entry points `mailquery.backends`, sin importarlos y sin filtrar por SO.
- **`mailboxes` sin `excluded_stores` ni fallback nativo.** Se elimina el campo `excluded_stores` del JSON de `mailboxes` y el bloque `excluded_stores` de `mailboxes --text` (RF-104); un plugin que excluye stores (como `outlook`) lo reporta mediante su warning de sesión (`W_STORE_EXCLUDED`) en `warnings`. Sin bloques `[scope]` declarados en `config.toml`, `mailboxes` devuelve `accounts: []` + `W_NO_ACCOUNTS` sin abrir ningún plugin (el descubrimiento inicial sin `config.toml` corresponde a `mailquery init`).

Se comprueba con AC-184 y AC-188.

**RF-118. Servicios del núcleo y superficie pública ampliada de `plugin_api = 1`.** Prioridad M.

**Como** autor de un plugin, **quiero** disponer en `mailquery.plugins` y `PluginContext` de todos los servicios del núcleo independientes del SO y de las capacidades antes reservadas a los drivers internos, **para** construir plugins con paridad completa respecto a `apple_mail` y `outlook`.

Condiciones:

- **Reexportación completa del protocolo.** `mailquery.plugins` exporta `MailBackend`, `AccountRow`, `MailboxRow`, `MessageRow`, `BodyRow`, `HeaderRow`, `AttachmentRow`, `AttachmentMetadataRow`, `BodySource`, `Uid`, `MessageNotFound`, `Capabilities`, `DriverMetadata`, `PluginContext`, `PluginError`, `Reason`, `short_id` y `SHORT_ID_ALPHABET`.
- **Servicios del núcleo disponibles para todo plugin.** `PluginContext` entrega a todo plugin al instanciarse, independientemente del SO y los use o no:
  - `driver: str`, `home: Path`, `tmp_dir: Path` (`~/.mailquery/tmp/plugin-<driver>`).
  - `short_id(raw_id: str) -> str`.
  - `native_ids: PluginNativeIds` (acceso a `~/.mailquery/db/cache.db` particionado por `driver`, abierto de forma diferida en su primera operación).
  - `emit_warning(code: str, detail: str = "") -> None` (emisión de warnings de operación/sesión).
  - `log_event(event: str, **fields) -> None` (registro estructurado sin importar `logging_setup`).
  - `abort_on_timeout(seconds: float, detail: str = "") -> NoReturn` (reporte de `E_CLIENT_TIMEOUT`, vaciado de streams/logs y salida limpia para watchdogs de llamadas ininterrumpibles sin importar `cli`).
- **Cabeceras y cuerpo enriquecido opcionales.** Todo plugin puede implementar opcionalmente `load_headers(row) -> HeaderRow | None` (para A6) y devolver `body_html: str | None` (si el mensaje trae varias partes HTML, el plugin las entrega unidas) y `reply_evidence: bool` en `BodyRow`, de modo que el núcleo aplica exactamente las mismas reglas de A3 (HTML→texto, `W_HTML_NO_TEXT` y `W_HIDDEN_CONTENT`), A6 y RF-91 (corte de citas) a cualquier plugin.
- **Política de ejecución declarativa en `Capabilities`.** `Capabilities` incorpora `execution: Literal["worker_thread", "direct"] = "worker_thread"`. Por defecto, el núcleo ejecuta cada llamada de plugin en un hilo aparte con corte duro (RNF-21). Un plugin cuyo entorno exige afinidad de hilo (como COM STA en Outlook) declara `execution="direct"` y el núcleo valida los topes de tiempo al volver y entre bloques sin diferenciar por nombre de driver.
- **Modelo común limpio.** `BodySource` reemplaza `emlx_path` por `location: str | None`; `MessageRow` reemplaza `global_message_id` por `dedupe_key: str | int | None` y elimina `message_class`; `AccountRow` elimina `store_index`, `labelled` y `excluded`, añadiendo únicamente el campo genérico opcional `excluded_reason: str | None` (si una cuenta declarada en `[scope]` tiene `excluded_reason`, el núcleo la omite con warning en vez de fallar con `E_CONFIG_ACCOUNT_UNKNOWN`); `MailBackend` elimina `labels_available`, `excluded_stores()`, `ExcludedStoreError`, `parse_uid()` y `LegacyUid`.

Se comprueba con AC-180 y AC-181.

**RNF-23. Cumplimiento estricto de límites de código, frontera arquitectónica y pre-release.**

**Como** mantenedor de `mailquery`, **quiero** que la refactorización respete las fronteras de paquetes y los límites de tamaño y complejidad de código, **para** evitar archivos monolíticos y regresiones de acoplamiento.

Condiciones:

- **Test arquitectónico automatizado.** La suite incluye un test AST que verifica: (a) ningún módulo en `src/mailquery/` importa `mailquery_plugins`; (b) ningún módulo en `src/mailquery_plugins/` importa de `mailquery` fuera de `mailquery.plugins`; (c) ningún módulo en `src/mailquery/` fuera de `_platform.py`, `init_wizard.py` y la lectura informativa de `--version` referencia `sys.platform` o `platform.system`; (d) ningún módulo en `src/mailquery/` contiene constantes de control por nombre de cliente (`apple_mail`, `outlook`).
- **Límites de código.** Todo archivo `.py` nuevo o modificado cumple los límites de `AGENTS.md`: ≤ 800 líneas en `src/`, ≤ 1.050 líneas en `tests/`, ≤ 120 caracteres por línea y ≤ 4 niveles de anidamiento.
- **Pre-release y documentación sincronizada.** `__version__` en `src/mailquery/__init__.py` incrementa la pre-release alpha vigente (`3.0.0a8` → `3.0.0a9`) con docstring neutro (sin repetir el número de pre-release en el PRD, §22.3), y todos los documentos consumidores (`INTERFACES.md`, `README.md`, `README.es.md`, `SKILL.md`, `config.example.toml`, `--help`, `mcp_server.py`, `docs/recipes/`, `docs/security/threat-model.md`, `docs/tests/`, `scripts/install.ps1`) reflejan el contrato actualizado.

Se comprueba con AC-179 y AC-190.

### Decisiones de arquitectura

**ADR-59. Arquitectura orientada a plugins sin drivers privilegiados y aislamiento de primitivas de runtime.**

Todos los clientes de correo —incluidos `apple_mail` y `outlook`— son plugins independientes bajo `src/mailquery_plugins/<driver>/` registrados únicamente por entry points `mailquery.backends` y restringidos a la superficie pública `mailquery.plugins`. El núcleo no contiene conocimiento de clientes ni validaciones de SO ligadas a clientes; las primitivas puras de portabilidad del runtime de Python se aíslan en `src/mailquery/_platform.py`, y solo `mailquery init` puede inspeccionar el SO para descubrir clientes instalados.

- *Motivo:* garantiza que `apple_mail` y `outlook` puedan extraerse a paquetes independientes sin cambios y elimina privilegios ocultos que fragmentaban el comportamiento entre drivers internos y externos.
- *Alternativas descartadas:* mantener `apple_mail` y `outlook` en `src/mailquery/backends/` con restricciones por convención; subir a `plugin_api = 2` antes de publicar `3.0.0`.
- *Sustituye parcialmente:* ADR-10, ADR-13, ADR-17, ADR-19, ADR-22, ADR-49, ADR-52, ADR-55.

**ADR-60. Contrato de errores plano para 1 o N fallos y catálogos extensibles de errores y warnings por plugin.**

Cuando `ok: false`, la salida JSON usa claves raíz planas `ok`, `command`, `code`, `errors` y `hint`, donde `code` fija el `exit` code del proceso desde la taxonomía genérica del núcleo (generalizando `E_OUTLOOK_NOT_RUNNING` → `E_CLIENT_NOT_RUNNING`, `E_DB_BUSY` → `E_CLIENT_BUSY` y retirando `E_ACCOUNT_LABELS_UNAVAILABLE`) y `errors` lista cada fallo en una línea con gramática `"<source> [<CODE>]: <message>"` o `"<driver> [<CODE>|<PLUGIN_CODE>]: <message>"`. Del mismo modo, el núcleo conserva solo el catálogo genérico de warnings y todo plugin puede emitir códigos `W_*` propios a nivel de mensaje y de sesión (`PluginContext.emit_warning`), agrupados genéricamente por `warnings.py`.

- *Motivo:* mantiene estable la política de reintentos del harness basada en `code`/`exit` y ofrece a cualquier plugin un canal oficial y homogéneo para errores y warnings específicos sin ensuciar el núcleo ni `MailBackend`.
- *Alternativas descartadas:* mantener `error: {...}` anidado más un campo `failures`; permitir al plugin sustituir directamente `code` o elegir `exit`; mantener propiedades específicas de cliente (`labels_available`, `excluded_stores()`) en `MailBackend`.
- *Supera:* regla de exclusión total de códigos propios de plugin de ADR-23 y código específico de cliente de ADR-13.

**ADR-61. Degradación parcial con `W_PLUGIN_UNAVAILABLE`, prefijo `<driver>:` obligatorio y cursor por driver en `state.json` (`schema: 3`).**

Todo bloque `[scope."<driver>:<cuenta>"]`, argumento de cuenta CLI y `uid` requieren el prefijo `<driver>:` de forma obligatoria. En `search`, `new` y `mailboxes`, si un plugin instalado y declarado falla por incompatibilidad de SO o disponibilidad, se registra en log, se emite `"W_PLUGIN_UNAVAILABLE: <driver> [<CODE>|<PLUGIN_CODE>]: <message>"` y el comando continúa con los plugins sanos (`exit 0`); solo falla con `exit != 0` si ningún plugin queda operativo o en `show`/`attachment` dirigido. `state.json` adopta `schema: 3` con `cursors["<driver>"]` independiente por plugin (y `new` emite `cursors: {"<driver>": {"previous", "current"}}`), retirando la migración legacy `schema: 1`.

- *Motivo:* permite operar con configuraciones multi-plugin aunque uno sea incompatible con el SO o esté cerrado, sin perder correos en `new` ni depender de inferencias por SO.
- *Alternativas descartadas:* mantener fail-fast absoluto de ADR-25; mantener cursor global único; conservar migración `schema: 1 → 2` o añadir `[runtime].default_driver`.
- *Supera:* fail-fast de ADR-25, cursor global único de ADR-07, fallback sin prefijo de ADR-17 y migración `schema: 1 → 2` de ADR-19.

### Arquitectura y diseño de contratos

**Figura: Vista de componentes tras el desacoplamiento**

```mermaid
flowchart LR
    H[Harness / Usuario] -->|argv / JSON| CLI[mailquery.cli]
    H -->|JSON-RPC stdio| CLI
    CLI -->|mcp serve| MCP[mailquery.mcp_server]
    CLI -->|init| INIT[mailquery.init_wizard<br/>única detección de SO y clientes]
    CLI --> CFG[mailquery.config]
    CLI --> SR[mailquery.search]
    CLI --> ATT[mailquery.attachments]
    CLI --> REG[mailquery.backends.registry<br/>solo entry points mailquery.backends]
    CLI --> PLAT[mailquery._platform<br/>primitivas puras de runtime]
    CLI --> STT[mailquery.state<br/>cursors por driver]
    CLI --> LOG[mailquery.logging_setup]
    SR --> API[[mailquery.plugins<br/>plugin_api = 1 y PluginContext]]
    ATT --> API
    REG -->|carga diferida si está en config.toml| API
    API -->|servicios del núcleo| SRV[short_id, cache.db, warnings, log, timeout]
    API -.->|entry point| PLG_AM[mailquery_plugins.apple_mail]
    API -.->|entry point| PLG_OL[mailquery_plugins.outlook]
    API -.->|entry point| PLG_EX[Plugin externo cualquiera]
```

**Ejemplo de respuesta JSON de error (1 o N fallos):**

```json
{
  "ok": false,
  "command": "search",
  "code": "E_CLIENT_NOT_RUNNING",
  "errors": [
    "outlook [E_CLIENT_NOT_RUNNING|E_OUTLOOK_COM_UNAVAILABLE]: Outlook is not running",
    "apple_mail [E_PLUGIN_INCOMPATIBLE|E_APPLE_MAIL_UNSUPPORTED_OS]: Apple Mail requires macOS"
  ],
  "hint": "Start the mail client or inspect declared plugins with `mailquery doctor`."
}
```

**Ejemplo de `state.json` (`schema: 3`) y salida `cursors` de `mailquery new`:**

```json
{
  "schema": 3,
  "cursors": {
    "apple_mail": {
      "last_date_received": "2026-12-27T20:15:00Z",
      "last_uid": "apple_mail:83143",
      "emitted_uids": ["apple_mail:83143"],
      "lookback_seconds": 3600,
      "updated_at": "2026-12-27T20:16:00Z"
    }
  }
}
```

```json
{
  "cursors": {
    "apple_mail": {
      "previous": "2026-12-27T19:00:00Z",
      "current": "2026-12-27T20:15:00Z"
    }
  }
}
```

**Ejemplo de warning en degradación parcial (`ok: true`, `exit 0`):**

```text
W_PLUGIN_UNAVAILABLE: apple_mail [E_PLUGIN_INCOMPATIBLE|E_APPLE_MAIL_UNSUPPORTED_OS]: Apple Mail requires macOS
```

**Estructura de carpetas bajo `src/`:**

- `src/mailquery/`: núcleo 100 % agnóstico (`_platform.py` nuevo; se elimina `backends/__init__.py` y salen `store.py`, `emlx.py`, `accounts.py`, `backends/apple_mail.py`, `backends/outlook.py`, `backends/outlook_com.py`).
- `src/mailquery_plugins/apple_mail/`: plugin independiente (`__init__.py`, `backend.py`, `store.py`, `emlx.py`, `accounts.py`).
- `src/mailquery_plugins/outlook/`: plugin independiente (`__init__.py`, `backend.py`, `com_proxy.py`).

### Cambios en elementos existentes del PRD

- **§3 (`03-objetivos.md`):** actualiza `O8`, `O9`, `O12` y §3.3 (F2) para retirar el fallback nativo, la distinción de backends internos y la excepción nominal de corte duro.
- **§4 (`04-solo-lectura.md`) y RNF-01/RNF-02/RNF-12:** la garantía I-1 del núcleo es estructural (sin acceso a clientes ni red); `apple_mail` y `outlook` declaran `readonly: "structural"` y `network: false` como plugins estándar sin categoría privilegiada «interno».
- **RF-24:** se reemplaza la selección por SO por selección exclusiva mediante `<driver>:` en `[scope."<driver>:<cuenta>"]`.
- **RF-29 y §12.9:** `--version` elimina `<backend>` y lista todos los drivers descubiertos por metadata sin filtrar por SO.
- **RF-33, RF-34, RF-35, RF-36, RF-38, RF-39:** elimina nombres reservados y fallback por SO, incorpora degradación parcial con `W_PLUGIN_UNAVAILABLE`, `check_compatibility()`, servicios en `PluginContext`, `Capabilities.execution`, `PluginError.plugin_code`, warnings extensibles y `uid` siempre prefijado.
- **RF-74, RF-79 y §12.8:** `doctor` mantiene en `checks[]` solo los chequeos comunes del núcleo (`python`, `home`, `driver`, `config`, `state`, `lock`); todos los plugins declarados van bajo `plugins[]` y los incompatibles/fallidos emiten `W_PLUGIN_UNAVAILABLE`.
- **RF-84, RF-104, RF-105, RF-106:** `mcp serve` usa el sobre plano de errores y `E_CLIENT_NOT_RUNNING`; `mailboxes --text` elimina el bloque `excluded_stores`; `mailboxes --account`, `config add`/`remove` e `init --yes --account` exigen `<driver>:`.
- **RF-91:** las reglas de citas HTML y pruebas de respuesta pasan a estar disponibles para cualquier plugin que entregue `body_html`/`reply_evidence`.
- **RNF-21:** la distinción de corte duro en hilo aparte vs ejecución directa pasa de ser por nombre (`apple_mail`/`outlook`) a guiarse por `Capabilities.execution`.
- **§11.1, §11.2, §11.3, §12.03, §12.04, §18:** `source.emlx_path` → `source.location`, `global_message_id` → `dedupe_key`, `state.json` `schema: 3` con `cursors["<driver>"]` y `new` con `cursors`.
- **§12.5, §12.6, §12.7, §12.10, §12.11, §13, §14, §15, §17, §20, §21, Anexo E:** nuevo sobre plano de errores (`ok`, `command`, `code`, `errors`, `hint`), `E_CLIENT_NOT_RUNNING` / `E_CLIENT_BUSY`, retirada de `E_ACCOUNT_LABELS_UNAVAILABLE` y `E_DB_BUSY`, separación de catálogo genérico de warnings del núcleo vs warnings de plugins, eliminación de `backend=` en `event=start`, prefijo obligatorio en todos los ejemplos y actualización de ACs afectados.
- **§9 y §10.1:** actualiza diagrama de componentes, tabla de responsabilidades y árbol de carpetas.

### Elementos que se eliminan

- `src/mailquery/backends/__init__.py` (selección de backend por SO).
- Constantes `_INTERNAL_DRIVERS`, `_BUILTIN_DRIVERS`, `RESERVED_DRIVER_NAMES` y función `native_driver()`.
- Parámetros `mail_root`, `accounts_db` y `_platform_override` en `cli.py`, `config_cli.py` e `init_wizard.py`.
- Propiedades y excepciones específicas de cliente en `MailBackend`: `labels_available`, `excluded_stores()`, `ExcludedStoreError`, `parse_uid()` y `LegacyUid`.
- Campos específicos de cliente en el modelo común y salidas: `source.emlx_path`, `global_message_id`, `message_class`, `store_index`, `labelled`, `excluded` (sustituido por `excluded_reason: str | None`), `excluded_stores` en `mailboxes` (JSON y `--text`), `cursor` único en `new` y `backend=` en `event=start`.
- Migración automática de `state.json` `schema: 1 → 2` y aceptación de `uid` o cuentas sin prefijo `<driver>:`.
- Objeto anidado `error: {...}` en respuestas JSON de error y códigos específicos de cliente `E_OUTLOOK_NOT_RUNNING`, `E_DB_BUSY` y `E_ACCOUNT_LABELS_UNAVAILABLE`.
- Campo `backend <backend>` en `mailquery --version` y chequeos nativos de primer nivel en `doctor`.

### Riesgos

- **Tests existentes dependientes de internos:** pruebas unitarias que inyectan `mail_root`/`accounts_db`/`outlook_app` o validan el sobre `error: {...}` o `cursor` de `new` deberán actualizarse al nuevo contrato plano, a `cursors` y a inyección vía `BackendRegistry`.
- **Scripts e integraciones externas:** `scripts/install.ps1` (que comprobaba `backend outlook` en `-v`) y los consumidores MCP/skill/recetas deberán actualizarse al nuevo formato de `--version`, errores planos, `cursors` de `new` y `E_CLIENT_NOT_RUNNING`.

## Criterios de aceptación

**AC-179.** Un test AST automatizado verifica que ningún módulo bajo `src/mailquery/` importa `mailquery_plugins`, que ningún módulo bajo `src/mailquery/` (salvo `_platform.py`, `init_wizard.py` y la impresión informativa de `--version`) consulta `sys.platform` ni `platform.system`, que no existen constantes de control por nombre de cliente (`apple_mail`, `outlook`) en el núcleo, y que `event=start` en el log no emite `backend=`.

**AC-180.** Un test AST automatizado verifica que ningún módulo bajo `src/mailquery_plugins/apple_mail/` ni `src/mailquery_plugins/outlook/` importa módulos de `mailquery` fuera de `mailquery.plugins`. Ambos plugins se descubren exclusivamente vía entry points `mailquery.backends` y funcionan con las mismas reglas que un plugin externo.

**AC-181.** Un plugin externo de prueba puede utilizar `PluginContext` (`short_id`, `native_ids`, `emit_warning`, `log_event`, `abort_on_timeout`), `load_headers()`, `body_html`/`reply_evidence`, `AccountRow.excluded_reason` y `Capabilities.execution`, obteniendo el mismo comportamiento en `search`, `new`, `show`, `attachment` y `doctor` que `apple_mail` y `outlook`.

**AC-182.** Con `config.toml` declarando un plugin incompatible con el SO actual (p. ej. un plugin cuyo `@classmethod check_compatibility` lanza `PluginError(reason=Reason.OS_INCOMPATIBLE, plugin_code="E_TEST_OS")`) y otro plugin sano, `search`, `new` y `mailboxes` devuelven `exit 0`, incluyen los resultados del plugin sano, emiten `"W_PLUGIN_UNAVAILABLE: <driver> [E_PLUGIN_INCOMPATIBLE|E_TEST_OS]: ..."` en `warnings` y registran el error en el log. Un driver no instalado en `[scope]` sigue fallando con `E_DRIVER_UNKNOWN` (exit 2).

**AC-183.** Cuando todos los plugins declarados en `config.toml` fallan, `search`, `new` y `mailboxes` devuelven `ok: false`, `exit != 0`, `code` principal (del primer fallo en orden determinista) y todas las líneas de fallo en `errors[]`. Cuando `show` o `attachment` reciben uno o varios `uid` cuyo driver falla, devuelven `ok: false`, `exit != 0` y todas las líneas de fallo en `errors[]`.

**AC-184.** `doctor` (en texto y `--json`) reporta en `checks[]` solo los chequeos comunes del núcleo (`python`, `home`, `driver`, `config`, `state`, `lock`) y en `plugins[]` todos los plugins declarados en `config.toml` de manera uniforme (incluidos `apple_mail` y `outlook`). Si un plugin declarado falla por incompatibilidad de SO o disponibilidad, aparece con `ok: false` en `plugins[]` y emite `W_PLUGIN_UNAVAILABLE` en `warnings`.

**AC-185.** Un bloque `[scope."cuenta"]` sin prefijo `<driver>:` falla con `E_CONFIG_INVALID` (exit 2); un `uid` o argumento de cuenta CLI (`mailboxes --account`, `config add`/`remove`, `init --yes --account`) sin prefijo falla con `E_USAGE` (exit 2); `state.json` guarda `cursors["<driver>"]` bajo `schema: 3` (conservando sin borrar cursores de drivers no declarados), `new` emite `cursors: {"<driver>": {"previous", "current"}}` avanzando solo los plugins sanos, y un `state.json` con `schema != 3` falla con `E_STATE_CORRUPT` (exit 3) con hint de reinicio.

**AC-186.** Toda respuesta JSON de error de primer nivel (CLI y `mcp_server.py`) tiene las claves raíz `ok: false`, `command`, `code`, `errors` y `hint`, cumpliendo la gramática `"core [<CODE>]: <message>"`, `"<driver> [<CODE>]: <message>"` o `"<driver> [<CODE>|<PLUGIN_CODE>]: <message>"`; `Reason.CLIENT_NOT_RUNNING` se mapea a `E_CLIENT_NOT_RUNNING` (`exit 6`) y `Reason.BUSY` a `E_CLIENT_BUSY` (`exit 5`).

**AC-187.** Un plugin puede emitir códigos de warning propios `W_*` tanto por mensaje (`BodyRow.warnings`) como por sesión (`PluginContext.emit_warning`), y `warnings.py` los agrupa y entrega genéricamente sin conocer el nombre del plugin ni su catálogo. `apple_mail` y `outlook` emiten `W_ACCOUNT_LABELS_UNAVAILABLE`, `W_EMLX_*`, `W_BODY_NOT_LOCAL` y `W_STORE_EXCLUDED` exclusivamente por este mecanismo.

**AC-188.** `mailquery --version` imprime `mailquery <versión> (Python <x.y.z>; <plataforma>; drivers: ...)` sin campo `backend`, listando alfabéticamente todos los plugins descubiertos por entry points sin importarlos ni filtrarlos por SO; `mailboxes` (JSON y `--text`) no incluye `excluded_stores` y sin `[scope]` devuelve `accounts: []` + `W_NO_ACCOUNTS` sin abrir ningún plugin; `show --fields source` emite `source.location` en lugar de `source.emlx_path`.

**AC-189.** Ningún plugin instalado y no declarado en `config.toml` es importado ni instanciado durante `search`, `new`, `show`, `attachment`, `mailboxes` o `doctor`.

**AC-190.** `__version__` en `src/mailquery/__init__.py` refleja el incremento de la pre-release alpha (`3.0.0a9`), todos los archivos `.py` nuevos o modificados cumplen los límites de `AGENTS.md` (≤ 800 líneas en `src/`, ≤ 1.050 en `tests/`, ≤ 120 caracteres por línea y ≤ 4 niveles de anidamiento), todos los documentos consumidores están actualizados y pasa la suite completa.

## IDs

- Crea: RF-112…RF-118, RNF-23, ADR-59…ADR-61, AC-179…AC-190
- Elimina: —

## Dependencias

Ninguna

## Decisiones

- **¿Cómo tratar las primitivas puras de portabilidad del SO del runtime de Python (locks, permisos, rutas, consola, subprocesos)?** (2026-12-27) Aislarlas en un único módulo interno de runtime (`src/mailquery/_platform.py`) y prohibir al 100 % cualquier validación de SO ligada a clientes o plugins fuera de `mailquery init`.
- **¿Cómo manejar los bloques `[scope]`, los `uid`/argumentos CLI sin prefijo y la migración legacy de `state.json` `schema: 1`?** (2026-12-27) Hacer obligatorio el prefijo `<driver>:` siempre en `[scope."<driver>:<cuenta>"]`, en `uid` y en argumentos de cuenta CLI (`mailboxes --account`, `config add`/`remove`, `init --yes --account`), y eliminar la migración legacy de `state.json` `schema: 1` (corte limpio antes de publicar `3.0.0`).
- **¿Cuál es la regla de degradación parcial ante fallos de plugin frente a ADR-25?** (2026-12-27) En `search`, `new` y `mailboxes`, si un plugin instalado y declarado falla por incompatibilidad de SO o disponibilidad se omite, se registra en log + warning `W_PLUGIN_UNAVAILABLE` y se continúa con los demás (`exit 0`); si todos fallan o en `show`/`attachment` dirigido, devuelve error (`exit != 0`); `doctor` también emite el warning.
- **¿Cómo manejar el cursor de `new` y su salida JSON con degradación parcial?** (2026-12-27) Cursor por driver en `state.json` (`schema: 3`, `cursors["<driver>"]` conservando `last_date_received`, `last_uid`, `emitted_uids` tope 1.000, `lookback_seconds`, `updated_at`, sin borrar entradas de drivers no declarados/desinstalados) y reemplazar `cursor` por `cursors: {"<driver>": {"previous", "current"}}` en la salida JSON de `new`.
- **¿Cómo unificar `doctor`, `--version` y `mailboxes` sin backend nativo?** (2026-12-27) `doctor` ejecuta los chequeos comunes del núcleo (`python`, `home`, `driver`, `config`, `state`, `lock`) más `plugins[]` uniforme para todos los plugins declarados (incluidos `apple_mail` y `outlook`); `--version` elimina el campo `backend` y lista todos los plugins descubiertos por entry points sin filtrar por SO; `mailboxes` retira `excluded_stores` en JSON y `--text`.
- **¿Dónde ubicar `apple_mail` y `outlook` y qué versión de `plugin_api` usar?** (2026-12-27) Moverlos a paquetes hermanos `src/mailquery_plugins/apple_mail/` y `src/mailquery_plugins/outlook/` en la distribución por defecto, registrados solo por entry points `mailquery.backends` con test AST estricto; mantener `plugin_api = 1` ampliado (3.0.0 sin publicar) y subir la pre-release a `3.0.0a9`.
- **¿Cómo cerrar la superficie ampliada de `plugin_api = 1` sin privilegios por nombre?** (2026-12-27) Reexportar el protocolo y tipos desde `mailquery.plugins` (incluido `SHORT_ID_ALPHABET`), añadir `@classmethod check_compatibility()`, `load_headers()` y `body_html`/`reply_evidence` opcionales, `AccountRow.excluded_reason: str | None`, `Capabilities.execution` declarativo y servicios completos en `PluginContext` (`short_id`, `native_ids`, `emit_warning`, `log_event`, `abort_on_timeout`).
- **¿Cómo debe ser el contrato de errores JSON y la propagación del catálogo de errores y warnings de cada plugin?** (2026-12-27) Sustituir `error: {...}` por claves raíz planas `ok`, `command`, `code`, `errors`, `hint` con gramática `"<source> [<CODE>]: <message>"` / `"<driver> [<CODE>|<PLUGIN_CODE>]: <message>"` (y la misma convención en `W_PLUGIN_UNAVAILABLE`), generalizar `E_OUTLOOK_NOT_RUNNING` → `E_CLIENT_NOT_RUNNING` (`exit 6`) y `E_DB_BUSY` → `E_CLIENT_BUSY` (`exit 5`), retirar `E_ACCOUNT_LABELS_UNAVAILABLE`, y adoptar un modelo extensible de warnings propios `W_*` por plugin retirando `labels_available`, `excluded_stores()`, `ExcludedStoreError` y `source.emlx_path` (generalizado a `source.location`).

## Glosario

- **Plugin de backend (driver):** paquete independiente que implementa `plugin_api = 1`, se descubre mediante el entry point `mailquery.backends` y se carga solo si está declarado en `config.toml`. Incluye tanto los plugins instalados por defecto (`apple_mail`, `outlook`) como los externos, sin distinción ni privilegios en el núcleo.
- *(Eliminado)* **Backend nativo / driver interno:** concepto retirado; todos los backends son plugins equivalentes.

## Conciliación con el PRD

**Tabla: Conciliación con el PRD**

| ID | Contrato | Archivo | Ancla | Qué cambia | Estado |
|---|---|---|---|---|---|
| RC-01 | Resumen de la arquitectura orientada a plugins sin drivers privilegiados | `01-resumen.md` | `## 1. Resumen ejecutivo` | Refleja núcleo agnóstico, `apple_mail` y `outlook` como plugins independientes por defecto, contrato plano de errores, cursor por driver y degradación parcial (RF-112…RF-118) | implementado |
| RC-02 | Objetivos y no objetivos sin backend nativo ni excepción nominal | `03-objetivos.md` | O8; O9; O12; `### 3.3 No objetivos` | Retira fallback nativo, menciones de backends internos y excepción nominal Apple Mail/Outlook en F2 (RF-112, RF-117, RF-118) | implementado |
| RC-03 | Garantía de solo lectura sin distinción «interno» vs «externo» | `04-solo-lectura.md` | `## 4. Garantía de solo lectura (requisito de primer nivel)` | Núcleo estructuralmente read-only sin acceso a clientes; `apple_mail` y `outlook` declaran `readonly: "structural"` como plugins estándar (RF-112, RF-113) | implementado |
| RC-04 | Selección de driver sin inferencia por SO | `06-requisitos-funcionales.md` | RF-24 | Reemplaza fallback por SO por prefijo obligatorio `<driver>:` (RF-112, RF-115) | implementado |
| RC-05 | Formato de `--version` sin `backend` | `06-requisitos-funcionales.md` | RF-29 | Quita `backend` y el filtro por SO en la lista de drivers (RF-117) | implementado |
| RC-06 | Registro, alcance, multi-driver, contrato de plugin, `uid` y `doctor` | `06-requisitos-funcionales.md` | RF-33; RF-34; RF-35; RF-36; RF-38; RF-39 | Elimina nombres reservados y fallback por SO, incorpora degradación parcial con `W_PLUGIN_UNAVAILABLE`, `check_compatibility()`, servicios en `PluginContext`, `Capabilities.execution`, `Capabilities.accepts_uuid_prefix`, warnings y errores extensibles, y `uid` siempre prefijado (RF-112…RF-118) | implementado |
| RC-07 | `doctor` unificado, `mcp serve`, citas y CLI `mailboxes`/`config`/`init` | `06-requisitos-funcionales.md` | RF-74; RF-79; RF-84; RF-91; RF-104; RF-105; RF-106 | Todos los plugins declarados van en `plugins[]` con `W_PLUGIN_UNAVAILABLE`; `mcp serve` usa errores planos y `E_CLIENT_NOT_RUNNING`; citas HTML disponibles a todo plugin; `mailboxes --text` sin `excluded_stores`; `<driver>:` obligatorio en argumentos CLI (RF-114…RF-118) | implementado |
| RC-08 | Requisitos nuevos RF-112…RF-118 | `06-requisitos-funcionales.md` | después de `### 6.14 Paginación stateless` | Añade RF-112…RF-118 | implementado |
| RC-09 | Timeouts guiados por `Capabilities.execution` y nuevo RNF-23 | `07-requisitos-no-funcionales.md` | RNF-01; RNF-02; RNF-12; RNF-21 | Reemplaza excepción nominal Apple Mail/Outlook por `Capabilities.execution`, actualiza RNF-01/RNF-02/RNF-12 sin categoría «interno» y añade RNF-23 | implementado |
| RC-10 | ADRs actualizadas y nuevas ADR-59…ADR-61 | `08-adr.md` | ADR-07; ADR-10; ADR-13; ADR-17; ADR-19; ADR-22; ADR-23; ADR-25; ADR-49; ADR-52; ADR-55 | Marca supersesiones y añade ADR-59…ADR-61 al final de la tabla | implementado |
| RC-11 | Arquitectura, diagrama y responsabilidades de módulos | `09-arquitectura.md` | `### 9.1 Vista de componentes`; `### 9.2 Responsabilidades de módulos` | Actualiza diagrama y tabla con `_platform.py`, `mailquery_plugins.*`, eliminación de `backends/__init__.py` y privilegios internos (RF-112, RF-113, RF-118) | implementado |
| RC-12 | Estructura de carpetas del repositorio | `10-carpetas-y-cache.md` | `### 10.1 Repositorio` | Muestra `src/mailquery/_platform.py` y `src/mailquery_plugins/{apple_mail,outlook}/`, y retira los módulos movidos de `src/mailquery/` (RF-112, RF-113) | implementado |
| RC-13 | Modelo común limpio y `state.json` `schema: 3` con cursor por driver | `11-modelo-de-datos.md` | `### 11.1 Modelo común`; `### 11.2 Estado local:`; `### 11.3 Correspondencia de cada backend con el modelo común` | Cambia `source.emlx_path` a `source.location`, `global_message_id` a `dedupe_key`, `AccountRow.excluded_reason`, elimina migración `schema: 1` e introduce `cursors["<driver>"]` bajo `schema: 3` (RF-115, RF-118) | implementado |
| RC-14 | Tabla de comandos sin `excluded_stores` en `mailboxes` | `12-cli.md` | `**Tabla: Comandos**` | Retira `excluded_stores[]` de la descripción de `mailboxes` (RF-117) | implementado |
| RC-15 | Cursor por driver en `new` | `12.03-new.md` | `### 12.3` | Documenta `cursors` por driver en la salida JSON y primera corrida independiente por plugin (RF-115) | implementado |
| RC-16 | `show --fields source` con `source.location` | `12.04-show.md` | `### 12.4` | Sustituye `source.emlx_path` por `source.location` (RF-118) | implementado |
| RC-17 | Contrato JSON plano de errores, `cursors` de `new` y `mailboxes` sin `excluded_stores` | `12.05-1-contrato-json.md` | `### 12.5 Contrato de salida (JSON)` | Documenta el sobre plano `ok`, `command`, `code`, `errors`, `hint`, `cursors` en `new`, elimina `excluded_stores` de `mailboxes` y actualiza la tabla de cuerpo con warnings de plugin (RF-115, RF-116, RF-117) | implementado |
| RC-18 | Ejemplos de error planos en `show` y `attachment` | `12.05-2-ejemplos-show-attachment.md` | `**Ejemplos de` | Convierte los ejemplos de error C–H y `Error:` del objeto anidado `error: {...}` al sobre plano `code`/`errors`/`hint` (RF-116) | implementado |
| RC-19 | Ejemplos de `mailboxes` sin `excluded_stores` y error plano | `12.05-3-ejemplos-contenido-salida.md` | `  "excluded_stores": [],`; `**Ejemplo — campo desconocido.**` | Actualiza los ejemplos de `mailboxes` y campo desconocido al contrato sin `excluded_stores` y sobre plano de errores (RF-116, RF-117) | implementado |
| RC-20 | Diccionario de errores con `E_CLIENT_NOT_RUNNING`, `E_CLIENT_BUSY` y `plugin_code` | `12.06-errores.md` | `**Tabla: Códigos de salida**`; `**Tabla: Errores propios de cada plataforma**`; `` `E_PLUGIN_INCOMPATIBLE` ``; `` `E_STATE_CORRUPT` ``; `**Tabla: Correspondencia entre` | Generaliza `E_OUTLOOK_NOT_RUNNING` → `E_CLIENT_NOT_RUNNING` (exit 6) y `E_DB_BUSY` → `E_CLIENT_BUSY` (exit 5), retira `E_ACCOUNT_LABELS_UNAVAILABLE`, añade las 6 razones de `Reason`, documenta `plugin_code` y retira migración `schema: 1` (RF-115, RF-116) | implementado |
| RC-21 | Ayuda general actualizada | `12.07-ayuda.md` | `### 12.7 Ayuda` | Elimina `backend` de `--version` y prefija los ejemplos con `apple_mail:` (RF-115, RF-117) | implementado |
| RC-22 | Ayuda de subcomandos actualizada | `12.07-2-ayuda.md` | `Cada subcomando añade` | Exige `<driver>:` en `mailboxes`, `config`, `init` y `attachment`, y retira menciones a backend nativo y `uid` legado (RF-115, RF-117) | implementado |
| RC-23 | `doctor` unificado y warning por plugin no disponible | `12.08-doctor.md` | `**Tabla: Chequeos de`; `**Tabla: Chequeos propios`; `- **Dependencias:**` | Retira chequeos nativos de primer nivel; mantiene `python`, `home`, `driver`, `config`, `state`, `lock` en `checks[]` y todos los plugins declarados en `plugins[]` más `W_PLUGIN_UNAVAILABLE` (RF-114, RF-117) | implementado |
| RC-24 | `--version` sin campo `backend` ni filtro por SO | `12.09-version.md` | `### 12.9` | Nuevo formato sin `backend` y lista alfabética de todos los entry points sin filtrar por SO (RF-117) | implementado |
| RC-25 | Catálogo genérico del núcleo vs warnings extensibles de plugins y `W_PLUGIN_UNAVAILABLE` | `12.10-warnings.md` | `### 12.10 Catálogo de warnings`; después de `` `W_SCOPE_EXPANDED` `` | Separa catálogo genérico del núcleo (añadiendo `W_PLUGIN_UNAVAILABLE`) de los warnings propios de cada plugin (`apple_mail`, `outlook` y externos) (RF-114, RF-116) | implementado |
| RC-26 | `attachment` sin `uid` legado y con `check_compatibility()` | `12.11-attachment.md` | `**Tabla: Opciones de`; `**Tabla: Precedencia de` | Elimina `uid` legado sin prefijo y alinea validación de driver con `check_compatibility()` (RF-114, RF-115) | implementado |
| RC-27 | Despliegue, requisitos y `install.ps1` sin `backend outlook` | `13-despliegue.md` | `**Tabla: Requisitos de instalación por plataforma**`; `### 13.2 Instalación`; `### 13.3 Actualización y desinstalación` | Actualiza `E_CLIENT_NOT_RUNNING`, plugins por defecto, chequeo de `install.ps1` en `drivers:` y conservación de `cursors` en `state.json` (RF-113, RF-115, RF-116, RF-117) | implementado |
| RC-28 | Logs `event=start` sin campo `backend=` | `14-logs.md` | `## 14. Logs` | Elimina `backend=<driver nativo>` de `event=start` y actualiza formato de errores/warnings de plugins (RF-112, RF-114) | implementado |
| RC-29 | Prefijo `<driver>:` obligatorio en `config.toml` y ejemplos | `15-configuracion.md` | `### 15.1 Tabla de propiedades configurables`; `### 15.2 Identificador de cuenta`; `### 15.3 Validación y errores`; `### 15.4 Archivo mínimo (opcional)`; `### 15.5 Archivo completo (todas las propiedades)`; `### 15.6 Valores fijos (no configurables)` | Elimina default por SO y fila `Backend nativo`, exige `<driver>:` en todos los bloques y ejemplos, y documenta `excluded_reason` (RF-115, RF-118) | implementado |
| RC-30 | Stores excluidos en Windows vía `W_STORE_EXCLUDED` y prefijo obligatorio | `15-2-stores-windows.md` | `### 15.7 Alcance de stores en Windows (ADR-15)` | Reemplaza `excluded_stores[]` por warning extensible `W_STORE_EXCLUDED` y prefijo `outlook:` obligatorio (RF-115, RF-116, RF-117) | implementado |
| RC-31 | Comportamiento ante errores generalizado | `17-comportamiento-errores.md` | `**Tabla: Comportamiento ante errores comunes a ambos backends**` | Actualiza `E_CLIENT_NOT_RUNNING`, `E_CLIENT_BUSY` y degradación parcial de plugins (RF-114, RF-116) | implementado |
| RC-32 | Cursor por driver en `new` | `18-procesamiento-unico.md` | `## 18. Procesamiento único e idempotencia` | Documenta `cursors["<driver>"]` independiente por plugin y degradación parcial sin pérdida de mensajes (RF-115) | implementado |
| RC-33 | Actualización de criterios de aceptación existentes | `20-criterios-aceptacion.md` | AC-01; AC-02; AC-03; AC-04; AC-05; AC-06; AC-18; AC-19; AC-32; AC-59 | Actualiza los 10 ACs que contradicen el contrato agnóstico, sin migración `schema: 1`, degradación parcial, `backend=` en log y `excluded_stores` (RF-112…RF-118) | implementado |
| RC-34 | Actualización de AC-158 y alta de AC-179…AC-190 | `20-2-criterios-aceptacion.md` | AC-158; después de AC-178 | Actualiza AC-158 sin backend nativo y añade AC-179…AC-190 | implementado |
| RC-35 | Contrato del harness y MCP con errores planos | `21-harness.md` | `### 21.1 Contrato`; `### 21.4 Servidor MCP` | Actualiza el manejo de errores al sobre plano `ok`, `command`, `code`, `errors`, `hint` y `E_CLIENT_NOT_RUNNING` (RF-116) | implementado |
| RC-36 | Cambios visibles de 3.0.0 | `22-versiones.md` | `### 22.4 Cambios visibles en 3.0.0 (amplían §22.2)` | Documenta prefijo obligatorio, cursor por driver (`schema: 3` y `cursors` en `new`), retirada de `schema: 1`, sobre plano de errores, `E_CLIENT_NOT_RUNNING`, `E_CLIENT_BUSY`, degradación parcial, warnings extensibles, `source.location`, `--version`, `doctor` y `mailboxes` unificados | implementado |
| RC-37 | Riesgos de plugins y degradación parcial | `23-riesgos.md` | `### 23.1 Riesgos aceptados de plugins y adjuntos` | Actualiza riesgo de `Capabilities.execution="direct"` y degradación parcial con `W_PLUGIN_UNAVAILABLE` | implementado |
| RC-38 | Ejemplos de invocación sin `uid` legado y con prefijo obligatorio | `anexos/E-ejemplos-invocacion.md` | `### Anexo E — Ejemplos de invocación` | Retira notas de `uid` legado y añade prefijo `<driver>:` en `config add` (RF-115) | implementado |

## Documentos consumidores

- `docs/INTERFACES.md`: actualizado
- `README.md`: actualizado
- `README.es.md`: actualizado
- `skills/mailquery/SKILL.md`: actualizado
- `src/mailquery/data/SKILL.md`: actualizado
- `docs/config.example.toml`: actualizado
- `src/mailquery/data/config.example.toml`: actualizado
- `docs/recipes/01-new-mail-digest.md`: actualizado
- `docs/recipes/02-search-invoices.md`: actualizado
- `docs/security/threat-model.md`: actualizado
- `docs/tests/`: actualizado
- `scripts/install.ps1`: actualizado

## Checklist de conciliación

**Tabla: Checklist de conciliación**

| ID | Ítem | Cómo se verifica | Estado |
|---|---|---|---|
| CL-01 | Cada fila de "Conciliación con el PRD" está aplicada en su archivo | Revisión fila por fila | pendiente |
| CL-02 | El resto del PRD no cambia | Diff del PRD limitado a los archivos de la tabla, el glosario, el Anexo D, la portada y el historial | pendiente |
| CL-03 | Los IDs de la unidad están creados y eliminados en el PRD, sin huecos ni referencias rotas | `doc_14` | pendiente |
| CL-04 | Las decisiones están en el Anexo D y el glosario está aplicado | Revisión de "Decisiones" y "Glosario" | pendiente |
| CL-05 | Los documentos consumidores están actualizados | Ninguno está `pendiente` | pendiente |
| CL-06 | No quedan textos obsoletos en el PRD ni en los documentos consumidores: "backend nativo", "driver nativo del SO", "nombres reservados para los internos", "migración `schema 1 → 2`", "`backend apple_mail`", "`backend outlook`", "`E_OUTLOOK_NOT_RUNNING`", "`E_DB_BUSY`", "`E_ACCOUNT_LABELS_UNAVAILABLE`", "`source.emlx_path`", "`\"error\": {`", "`error.code`", "`excluded_stores`", "`global_message_id`", "`labels_available`" | Búsqueda de cada texto | pendiente |
| CL-07 | El defecto registrado está cerrado | Su entrada de `docs/KNOWN-DEFECTS.md` | no aplica |
| CL-08 | La versión del documento, el historial y los próximos IDs libres están al día | Portada e `HISTORIAL.md` | pendiente |
| CL-09 | La suite pasa | Suite completa, con `doc_14` y `doc_15` | pendiente |
| CL-10 | El test arquitectónico AST pasa (cero acoplamiento core↔plugins, cero `sys.platform` fuera de `_platform.py`/`init_wizard.py`) | Test arquitectónico en la suite | pendiente |
| CL-11 | Todos los archivos `.py` nuevos y modificados cumplen los límites de `AGENTS.md` y `__version__` está en `3.0.0a9` | Verificación de líneas, longitud, anidamiento y `__init__.py` | pendiente |

## Desviaciones aprobadas

- **Campo aditivo `Capabilities.accepts_uuid_prefix`.** Añade a `Capabilities` la clave opcional `accepts_uuid_prefix: NotRequired[bool]` (default `False` = cuenta opaca); `apple_mail` y `outlook` la declaran `True`. El núcleo resuelve el prefijo nativo por la capability declarada en lugar de por nombres de cliente, manteniendo intacto RF-34 para plugins sin el campo y sin cargar drivers no declarados (AC-179(d), AC-189). Aprobada por Ariel Dayler Salazar Hinojosa el 2026-12-29.
