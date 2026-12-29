---
aliases: ["Telemetría local de desarrollo"]
tags: [cambio]
---

# Telemetría local de desarrollo

**Tipo:** funcionalidad
**Base:** PRD 2.24
**Fecha:** 2026-12-28
**Aprobación:** Ariel Dayler Salazar Hinojosa, 2026-12-28
**Paquete:** 3.0.0 (menor)

## Estado

implementado

## Contexto

Durante el desarrollo y el ajuste de `mailquery` (en invocaciones directas por CLI y a través de `mcp serve`), hace falta medir qué consultas se ejecutan, con qué argumentos, cuánto tardan, qué tamaño exacto tienen las respuestas entregadas a `stdout` y cómo terminan (éxito, errores del núcleo o de plugins y warnings). Los logs técnicos de §14 (`mailquery.log` / `mailquery.jsonl`) omiten deliberadamente los argumentos de consulta y el tamaño de respuesta para preservar privacidad operativa y no sustituyen un registro estructurado de telemetría de desarrollo.

Esta unidad introduce un registro local de telemetría estrictamente orientado a desarrollo, implementado al 100 % en el núcleo de `mailquery`, transparente y desacoplado de los plugins, activable únicamente mediante edición manual de `~/.mailquery/config.toml` y con evaluación perezosa estricta (coste cero cuando está deshabilitado). No modifica el número de pre-release alpha vigente en `src/mailquery/__init__.py`.

**Alternativas descartadas:**

- Exponer la activación en `mailquery config`, flags CLI, variables de entorno, `mcp serve` o `SKILL.md`: permitiría que un agente o un usuario final active el registro de argumentos de búsqueda sin intención deliberada de desarrollo.
- Crear una carpeta dedicada `~/.mailquery/telemetry/`: innecesario para una funcionalidad exclusiva de desarrollo; `~/.mailquery/logs/` ya existe con permisos `0700` y agrupa los archivos de registro.
- Aplanar el objeto `result` en múltiples columnas dispersas en CSV (`scan_mode`, `scan_candidates`, `cached_count`, etc.): genera columnas vacías según el comando o en fallos y duplica el esquema entre formatos; conservar `result` como una única columna con el mismo JSON compacto mantiene simetría 1:1 de 11 columnas.
- Añadir un campo `backend` nativo, `ok` o `parsed_args`: `backend` desaparece con `arquitectura-plugins-agnostica` (solo existen `drivers`), `ok` es redundante con `result.exit_code == 0` y `parsed_args` es redundante con `args`.
- Integrar un protocolo de telemetría en `mailquery.plugins` o `PluginContext`: acopla innecesariamente los plugins a una herramienta de desarrollo del núcleo; toda la recolección se hace interceptando la ejecución y la salida desde el núcleo.

**Preguntas abiertas:** Ninguna.

## Requerimiento

### Resumen

1. El núcleo de `mailquery` añade la tabla opcional `[runtime.telemetry]` en `~/.mailquery/config.toml` con tres propiedades (`enabled = false`, `format = "jsonl"`, `max_size_mb = 10`). Viene deshabilitada por defecto y solo puede activarse o editarse manualmente en `config.toml`: queda fuera de `mailquery config` (`list`, `get`, `set`), de flags CLI, de variables de entorno de activación, de `mcp serve`, de `SKILL.md` y de la API de plugins. `config_writer` preserva las claves y valores de `[runtime.telemetry]` intactos cuando `mailquery config` o `mailquery init` reescriben otras secciones del archivo.
2. Evaluación perezosa estricta: cuando `[runtime.telemetry].enabled` es `false`, no se importa el módulo de telemetría, no se calcula ninguna métrica, tamaño, timestamp ni string adicional de telemetría, no se lee `os.environ` y no se crea ni abre ningún archivo de telemetría.
3. Cuando `[runtime.telemetry].enabled` es `true`, cada ejecución post-config de `search`, `new`, `show`, `attachment`, `mailboxes` y `doctor` (tanto en éxito como en error, invocada desde CLI o desde `mcp serve`) añade un registro best-effort en `~/.mailquery/logs/queries.jsonl` (`format = "jsonl"`) o `~/.mailquery/logs/queries.csv` (`format = "csv"`), con permisos `0600` y rotación por tamaño (5 respaldos).
4. El registro usa un esquema unificado de 11 claves/columnas (`ts`, `run_id`, `version`, `source`, `command`, `args`, `drivers`, `duration_ms`, `response_bytes`, `response_chars`, `result`), manteniendo `result` como una única columna con JSON compacto en CSV.
5. La funcionalidad pertenece en exclusiva al núcleo (`src/mailquery/`): los plugins no conocen su existencia ni requieren cambio alguno para quedar cubiertos, y la unidad no modifica `__version__`.

### Requerimientos

**RF-119. Registro local de telemetría de desarrollo activable solo en `config.toml`.** Prioridad S.

**Como** desarrollador de `mailquery`, **quiero** activar manualmente un registro local de consultas en `~/.mailquery/config.toml`, **para** analizar argumentos, latencia, tamaño de respuestas, drivers y desenlaces de CLI y MCP sin exponer la opción a agentes ni a usuarios finales.

Condiciones:

- **Esquema en `[runtime.telemetry]`.** `[runtime.telemetry]` admite únicamente tres claves: `enabled` (booleano, default `false`), `format` (`"jsonl"` o `"csv"`, default `"jsonl"`) y `max_size_mb` (entero `1..1024`, default `10`). Cualquier otra clave, tipo o rango inválido falla con `E_CONFIG_INVALID` (exit 2).
- **Activación exclusivamente manual.** `runtime.telemetry.*` no forma parte de las claves gestionadas por `mailquery config` (`list` la omite; `get` y `set` la rechazan con `E_CONFIG_INVALID`). Ningún flag CLI, variable de entorno, parámetro de `mcp serve`, instrucción de `SKILL.md` ni método de `PluginContext` puede habilitarla, deshabilitarla o consultarla.
- **Preservación en reescrituras.** Cuando `mailquery config set/add/remove` o `mailquery init` reescriben `config.toml`, las claves y valores de `[runtime.telemetry]` existentes en disco se preservan intactos (en orden determinista; los comentarios TOML se omiten igual que en el resto de secciones).
- **Archivos, permisos y rotación.** Según `format`, se escribe en `~/.mailquery/logs/queries.jsonl` (JSON Lines UTF-8) o `~/.mailquery/logs/queries.csv` (RFC 4180 UTF-8 con terminador `\n` y fila de cabecera al crear, rotar o encontrar el archivo vacío con 0 bytes), con permisos `0600`. Al ir a escribir un evento que haría superar `max_size_mb * 1_048_576` bytes en un archivo no vacío (`1 MB = 1.048.576 bytes`), se rota el archivo activo conservando 5 respaldos (`.1`..`.5`), abriendo y cerrando por evento; cada formato toca únicamente su propio archivo.
- **Comandos cubiertos y origen.** Se registran únicamente las ejecuciones post-config de `search`, `new`, `show`, `attachment`, `mailboxes` y `doctor` (en `doctor`, solo cuando `config.toml` se cargó sin error), tanto en éxito como en error post-config (`E_TIME_OUT_OF_RANGE`, `E_INCLUDE_MAILBOX_DISABLED`, `E_LOCKED`, `E_PERMISSION`, errores de drivers/plugins, `E_INTERNAL`). Quedan excluidos `init`, `config`, `skill`, `mcp install`, el proceso padre `mcp serve` y los fallos previos a la carga de `config.toml` (`--help`, errores de `argparse`, validaciones previas a `config.toml` en CLI y `mcp serve`, y errores de carga de `config.toml`). Cada registro identifica `source` como `"mcp"` (cuando el proceso hijo fue lanzado por `mcp serve`) o `"cli"`.
- **Escritura best-effort.** Cualquier error de E/S al escribir o rotar telemetría se ignora silenciosamente y nunca modifica `exit_code`, `stdout` ni `stderr`. Una terminación forzada por `PluginContext.abort_on_timeout()` (`os._exit`) se acepta como omisión best-effort.

Se comprueba con AC-191, AC-192, AC-194 y AC-195.

**RF-120. Esquema unificado de eventos y bloque `result` en JSONL y CSV.** Prioridad S.

**Como** desarrollador de `mailquery`, **quiero** un esquema compacto e idéntico en JSONL y CSV que registre la invocación, el tamaño exacto de respuesta y el desenlace estructurado en `result`, **para** inspeccionar o analizar consultas con `jq`, DuckDB, Python u hojas de cálculo sin esquemas divergentes.

Condiciones:

- **Once claves/columnas fijas.** Todo registro contiene exactamente: `ts` (ISO 8601 local con milisegundos y desfase), `run_id` (correlación con `mailquery.log`/`mailquery.jsonl`, o `"-"` si `setup_logging` no se ejecutó), `version` (`__version__` vigente en runtime), `source` (`"cli"` o `"mcp"`), `command`, `args` (`raw_argv`), `drivers` (en `search`/`new`/`mailboxes`/`doctor`, drivers declarados en orden de `config.toml` sin duplicados, incluidos los degradados, o `[]` sin `[scope]`; en `show`/`attachment`, drivers de los `uid` solicitados en orden de argumento sin duplicados), `duration_ms`, `response_bytes` (bytes UTF-8 exactos escritos a `stdout`, incluido el `\n` final como en RF-94), `response_chars` (caracteres Unicode exactos escritos a `stdout`, incluido el `\n` final) y `result`. No se incluyen campos redundantes (`ok`, `parsed_args`, `backend`).
- **Contenido de `result`.** Objeto con cuatro claves siempre presentes: `exit_code` (`0` = éxito), `code` (`"OK"` si `exit_code == 0`, o el código genérico principal `"E_*"` en error), `errors` (lista de códigos estructurados sin texto libre: `"core:<CODE>"`, `"<driver>:<CODE>"` o `"<driver>:<CODE>|<PLUGIN_CODE>"`, vacía en éxito) y `warnings` (extraída de los warnings crudos antes de `group_warnings`, deduplicada preservando orden de primera aparición: `"W_*"` para warnings generales y `"W_PLUGIN_UNAVAILABLE:<driver>:<CODE>|<PLUGIN_CODE>"` o `"W_PLUGIN_UNAVAILABLE:<driver>:<CODE>"` por cada driver degradado). En éxito (`exit_code == 0`) añade solo las métricas propias del comando:
  - `search`: `count`, `truncated` (omitido en `--count`) y `scan` (`{mode, candidates, messages_read}`).
  - `new`: `count` y `truncated`.
  - `show`: `count` (`len(messages)`), más `failed_count` (solo si `> 0`) y `not_delivered_count` (solo si `> 0`).
  - `attachment`: `count`, `cached_count` y `attachments_bytes`.
  - `mailboxes`: `count` (`len(accounts)`).
  - `doctor`: `failed_checks` (número de chequeos de núcleo y plugins con `ok: false`).
- **Representación en CSV.** Las 11 columnas mantienen el mismo orden y nombres que en JSONL: `args` se formatea con `shlex.join`, `drivers` se unen con `,` y **`result` ocupa una única columna con el objeto JSON compacto** (`separators=(",", ":")`), escapado según RFC 4180 con terminador `\n`.

Se comprueba con AC-193 y AC-194.

**RNF-24. Evaluación perezosa de coste cero y aislamiento total en el núcleo.**

**Como** mantenedor de `mailquery`, **quiero** garantizar coste cero cuando la telemetría está deshabilitada y cero acoplamiento con los plugins, **para** no penalizar el rendimiento operativo ni contaminar la arquitectura orientada a plugins.

Condiciones:

- **Coste cero cuando `enabled = false`.** El guard `if config.telemetry.enabled:` se evalúa en el caller del CLI antes de importar `mailquery.telemetry`, leer `os.environ`, calcular `len()` / `.encode("utf-8")` sobre la salida, copiar `args` o construir cualquier métrica, timestamp o estructura adicional de telemetría. No se crea ni abre ningún archivo `queries.*`.
- **Sin doble serialización.** La medición de `response_bytes` y `response_chars` reutiliza directamente la cadena ya serializada y escrita a `stdout` por `output.write_json()` (tanto en éxito como en `_report_error()`), o el texto renderizado en `mailboxes --text` / `doctor`.
- **Desacoplamiento absoluto de plugins y SO.** Toda la telemetría vive en `src/mailquery/` (`telemetry.py` y hooks mínimos en el núcleo), sin cambios en `mailquery.plugins`, `PluginContext`, `MailBackend` ni `src/mailquery_plugins/*`, sin referencias nominales a clientes ni consultas directas a `sys.platform`/`platform.system()` fuera de `_platform.py`, y cumpliendo los límites de código de `AGENTS.md`.

Se comprueba con AC-191, AC-195 y AC-196.

### Decisiones de arquitectura

**ADR-62. Telemetría local de desarrollo exclusiva del núcleo, manual en `config.toml` y con evaluación perezosa estricta.**

La telemetría de desarrollo se implementa íntegramente en el núcleo (`src/mailquery/telemetry.py`) interceptando el ciclo de vida y la salida del CLI, se habilita únicamente editando `[runtime.telemetry]` en `~/.mailquery/config.toml` (excluida de `mailquery config`, MCP, Skill, CLI y plugins), escribe en `~/.mailquery/logs/queries.{jsonl,csv}` manteniendo `result` como JSON compacto en una única columna en CSV, y aplica evaluación perezosa estricta (`if config.telemetry.enabled:`) antes de cualquier cómputo o import.

- *Motivo:* ofrece observabilidad detallada de tamaño de respuesta, latencia y desenlace para desarrollo sobre cualquier plugin sin cambios en los plugins, sin riesgo de activación accidental por un agente y con impacto cero cuando está deshabilitada.
- *Alternativas descartadas:* carpeta `~/.mailquery/telemetry/` separada; aplanado multicolumna de `result` en CSV; protocolo de telemetría en `PluginContext`; activación por flag CLI o variable de entorno.

### Arquitectura y diseño de contratos

**Figura: Flujo de telemetría perezosa en el núcleo (transparente para plugins)**

```mermaid
flowchart LR
    CLI[cli.py<br/>_run_command / run_doctor] -->|ejecución normal| PLG[Plugins vía registry<br/>sin cambios ni conocimiento]
    CLI -->|serializa una sola vez| OUT[output.py<br/>write_json -> str]
    CLI -->|if config.telemetry.enabled| TEL[mailquery.telemetry<br/>import lazy]
    TEL -->|mide bytes/chars y arma evento| LOG["~/.mailquery/logs/<br/>queries.jsonl o queries.csv<br/>(0600, rotación × 5)"]
```

**Contratos de módulos del núcleo:**

- `src/mailquery/config_schema.py`, `src/mailquery/config.py` y `src/mailquery/config_writer.py`: dataclass inmutable `TelemetryConfig(enabled: bool = False, format: str = "jsonl", max_size_mb: int = 10)`, `TELEMETRY_KEYS = ("enabled", "format", "max_size_mb")`, `TELEMETRY_FORMATS = ("jsonl", "csv")`, `"telemetry"` añadido a `RUNTIME_KEYS` y campo `telemetry: TelemetryConfig` en `Config`. En `config_writer.py`, `_RUNTIME_TABLES` y `_BODY_KEYS` incluyen `"telemetry"` para renderizado determinista, sin añadirla a `_KEY_SPECS`.
- `src/mailquery/output.py`: `write_json(payload: dict, compact: bool = False) -> str` devuelve la línea serializada (con `\n` final) que escribió a `stdout` (sin trabajo adicional).
- `src/mailquery/mcp_server.py`: `SubprocessToolRunner.run()` añade `MAILQUERY_CALLER=mcp` en `env` del subproceso hijo (marca solo informativa; jamás habilita telemetría y solo se consulta cuando `config.telemetry.enabled` es `True`).
- `src/mailquery/telemetry.py`: módulo autocontenido con `record_query(...) -> None` (construcción del evento de 11 claves, extracción genérica de códigos de `errors` y warnings crudos antes de `group_warnings`, escritura y rotación best-effort `0600` para `jsonl` y `csv` usando las primitivas de portabilidad de `_platform.py`).
- `src/mailquery/cli.py` y `src/mailquery/cli_doctor.py`: guard `if config.telemetry.enabled:` al cerrar `_run_command` (cli.py) y `run_doctor` (cli_doctor.py) (éxito y cualquier error post-config, reutilizando el `str` devuelto por `_report_error()` / `write_json()` y restableciendo `_current_run_id = "-"` al cerrar handlers para evitar fugas entre ejecuciones en proceso), que importa y llama a `record_query(...)`.

**Tabla: Esquema unificado del registro de telemetría**

| Clave / Columna | Tipo en JSONL | Formato en CSV (RFC 4180) | Descripción |
|---|---|---|---|
| `ts` | `string` | texto | Timestamp local ISO 8601 con milisegundos y desfase |
| `run_id` | `string` | texto | Correlación con `mailquery.log` / `mailquery.jsonl` |
| `version` | `string` | texto | `__version__` en runtime (sin modificarla) |
| `source` | `string` | texto | `"cli"` o `"mcp"` |
| `command` | `string` | texto | `search`, `new`, `show`, `attachment`, `mailboxes` o `doctor` |
| `args` | `list[string]` | `shlex.join(args)` | `raw_argv` recibido |
| `drivers` | `list[string]` | unidos por `,` | Drivers involucrados en la consulta |
| `duration_ms` | `int` | entero | Duración total en milisegundos |
| `response_bytes` | `int` | entero | Bytes UTF-8 exactos escritos a `stdout` |
| `response_chars` | `int` | entero | Caracteres Unicode exactos escritos a `stdout` |
| `result` | `object` | JSON compacto (1 columna) | `exit_code`, `code`, `errors`, `warnings` y resumen de entrega |

**Ejemplos de registro:**

```json
{"ts":"2026-12-28T00:05:12.104-04:00","run_id":"a1b2c3d4e5f6","version":"3.0.0a9","source":"mcp","command":"search","args":["--compact","search","--since","7d","--from","stripe","--max-bytes=40000"],"drivers":["apple_mail","outlook"],"duration_ms":284,"response_bytes":6420,"response_chars":6398,"result":{"exit_code":0,"code":"OK","errors":[],"warnings":["W_PLUGIN_UNAVAILABLE:outlook:E_PLUGIN_INCOMPATIBLE|E_OUTLOOK_UNSUPPORTED_OS","W_COSTLY_SCAN"],"count":8,"truncated":false,"scan":{"mode":"metadata","candidates":42,"messages_read":0}}}
```

```csv
ts,run_id,version,source,command,args,drivers,duration_ms,response_bytes,response_chars,result
2026-12-28T00:05:12.104-04:00,a1b2c3d4e5f6,3.0.0a9,mcp,search,--compact search --since 7d --from stripe --max-bytes=40000,"apple_mail,outlook",284,6420,6398,"{""exit_code"":0,""code"":""OK"",""errors"":[],""warnings"":[""W_PLUGIN_UNAVAILABLE:outlook:E_PLUGIN_INCOMPATIBLE|E_OUTLOOK_UNSUPPORTED_OS"",""W_COSTLY_SCAN""],""count"":8,""truncated"":false,""scan"":{""mode"":""metadata"",""candidates"":42,""messages_read"":0}}"
```

### Cambios en elementos existentes del PRD

- **§6 (`06-requisitos-funcionales.md`):** actualiza `RF-105` (condición 2: `mailquery config get/set` excluye `[runtime.telemetry]`) y `RF-111` (condiciones 2 y 4: `[runtime]` incluye además `[runtime.telemetry]` solo manual para desarrollo, fuera de las 19 claves de `mailquery config` e `init`).
- **§7 (`07-requisitos-no-funcionales.md`):** actualiza `RNF-05` para aclarar que la prohibición de telemetría se refiere a telemetría externa/red y que existe la telemetría local de desarrollo opt-in manual (`0600`, RF-119).
- **§9 (`09-arquitectura.md`):** añade `telemetry.py` a la tabla de responsabilidades del núcleo, dejando explícito que no interactúa con la API de plugins.
- **§10 (`10-carpetas-y-cache.md`):** añade `telemetry.py` en §10.1 y los archivos opcionales `queries.jsonl` / `queries.csv` bajo `logs/` en §10.2 (creados solo con `[runtime.telemetry].enabled = true`).
- **§14 (`14-logs.md`):** documenta los archivos opcionales de telemetría local de desarrollo en `~/.mailquery/logs/` (`queries.jsonl` / `queries.csv`), su diferencia respecto a `mailquery.log`/`mailquery.jsonl` y su carácter best-effort.
- **§15 (`15-configuracion.md`):** añade `[runtime.telemetry]` (`enabled`, `format`, `max_size_mb`) en §15.1 y §15.3 como opción solo manual para desarrollo excluida de `mailquery config`, MCP y Skill; aclara en §15.5 que se omite deliberadamente del ejemplo completo y de `docs/config.example.toml`, y extiende en §15.6 los valores fijos de rotación (5 respaldos y `1 MB = 1.048.576 bytes`) a `[runtime.telemetry]`.
- **§16 (`16-seguridad.md`):** aclara en §16.2 que la política de cero red y cero analytics externos se mantiene intacta y que la telemetría local de desarrollo (opt-in manual, `0600`) puede contener argumentos de búsqueda en `queries.{jsonl,csv}`, nunca cuerpos ni respuestas.
- **§22 (`22-versiones.md`) y §23 (`23-riesgos.md`):** registra el añadido de desarrollo en §22.4 y el riesgo aceptado de argumentos de búsqueda en disco cuando el developer activa manualmente `[runtime.telemetry].enabled = true`.

### Riesgos

- **Argumentos sensibles en disco cuando está habilitada:** `args` puede contener términos de búsqueda, direcciones o UIDs. Se mitiga deshabilitándola por defecto (`enabled = false`), exigiendo edición manual en `config.toml`, excluyéndola de `mailquery config`/MCP/Skill, aplicando permisos `0600` y no registrando nunca cuerpos ni respuestas.

## Criterios de aceptación

**AC-191.** Con `[runtime.telemetry]` ausente o con `enabled = false`, ejecutar `search`, `new`, `show`, `attachment`, `mailboxes` o `doctor` no importa `mailquery.telemetry`, no lee `MAILQUERY_CALLER`, no calcula tamaños ni construye registros de telemetría y no crea `~/.mailquery/logs/queries.jsonl` ni `queries.csv`.

**AC-192.** `[runtime.telemetry]` valida estrictamente `enabled` (`bool`), `format` (`"jsonl"` | `"csv"`) y `max_size_mb` (`1..1024`), rechazando claves desconocidas, tipos o rangos inválidos con `E_CONFIG_INVALID` (exit 2). `mailquery config list` no la muestra; `mailquery config get/set runtime.telemetry.*` falla con `E_CONFIG_INVALID`; y `mailquery config set/add/remove` e `init` preservan intactos las claves y valores de `[runtime.telemetry]` escritos manualmente. Ningún flag CLI, variable de entorno, parámetro de `mcp serve` ni texto de `SKILL.md` expone ni activa la telemetría.

**AC-193.** Con `[runtime.telemetry].enabled = true` y `format = "jsonl"`, cada ejecución post-config de `search`, `new`, `show`, `attachment`, `mailboxes` y `doctor` (éxito y cualquier error post-config, incluidos `E_TIME_OUT_OF_RANGE`, `E_INCLUDE_MAILBOX_DISABLED`, `E_LOCKED` y `E_INTERNAL`) añade una línea JSON válida en `~/.mailquery/logs/queries.jsonl` (`0600`) con exactamente las 11 claves (`ts`, `run_id`, `version`, `source`, `command`, `args`, `drivers`, `duration_ms`, `response_bytes`, `response_chars`, `result`), donde `response_bytes` y `response_chars` coinciden exactamente con lo escrito en `stdout` (incluido el `\n` final), `result` contiene `exit_code`, `code` (`"OK"` o `"E_*"`), `errors` y `warnings` estructurados (sin pérdida ante 2+ plugins degradados en `W_PLUGIN_UNAVAILABLE`, deduplicados en orden de primera aparición) y las métricas propias del comando en éxito, y no existen los campos `backend`, `ok` ni `parsed_args`.

**AC-194.** Con `[runtime.telemetry].enabled = true` y `format = "csv"`, cada ejecución añade una fila RFC 4180 válida con terminador `\n` en `~/.mailquery/logs/queries.csv` (`0600`) con cabecera de 11 columnas (`ts,run_id,version,source,command,args,drivers,duration_ms,response_bytes,response_chars,result`) donde `result` es una única columna que contiene el objeto JSON compacto, y al crear, encontrar vacío (0 bytes) o rotar el archivo al superar `max_size_mb * 1_048_576` bytes (conservando 5 respaldos) el archivo incluye la fila de cabecera. Un formato no modifica ni rota el archivo del otro formato.

**AC-195.** Una llamada ejecutada a través de `mcp serve` registra `source: "mcp"` sin duplicar eventos (el proceso padre `mcp serve`, `init`, `config`, `skill`, `mcp install` y fallos previos a cargar `config.toml` no generan registros); una llamada CLI directa registra `source: "cli"`. Un fallo de E/S al escribir telemetría no altera `exit_code`, `stdout` ni `stderr`.

**AC-196.** Cualquier plugin (sin modificar `src/mailquery_plugins/*`, `mailquery.plugins` ni `PluginContext`) produce registros completos automáticamente al activar `[runtime.telemetry].enabled = true`. El test arquitectónico AST confirma que `src/mailquery/telemetry.py` no importa `mailquery_plugins`, no referencia nombres de clientes ni consulta `sys.platform`/`platform.system()`, todos los archivos cumplen los límites de `AGENTS.md` y `__version__` en `src/mailquery/__init__.py` permanece sin cambios.

## IDs

- Crea: RF-119, RF-120, RNF-24, ADR-62, AC-191…AC-196
- Elimina: —

## Dependencias

- arquitectura-plugins-agnostica

## Decisiones

- **¿Dónde se guardan los registros de telemetría de desarrollo?** (2026-12-27) En `~/.mailquery/logs/queries.jsonl` y `~/.mailquery/logs/queries.csv`, reutilizando `~/.mailquery/logs/` sin crear una carpeta nueva.
- **¿Qué formatos soporta `[runtime.telemetry]` y qué propiedades expone?** (2026-12-27) Tres propiedades exclusivas de edición manual en `config.toml` (`enabled = false`, `format = "jsonl" | "csv"`, `max_size_mb = 10` con 5 rotados), fuera de `mailquery config`, MCP, Skill, CLI y plugins.
- **¿Cómo se representa el desenlace `result` en JSONL y en CSV?** (2026-12-27) Un bloque `result` con `exit_code`, `code` (`"OK"` | `"E_*"`), `errors` y `warnings` en códigos estructurados sin texto libre (`driver:CODE|PLUGIN_CODE`, `W_*`), más resumen de entrega; en CSV `result` se mantiene como una única columna con el JSON compacto (11 columnas idénticas en ambos formatos, sin `backend`, `ok` ni `parsed_args`).
- **¿Qué relación tienen los plugins con la telemetría?** (2026-12-28) Ninguna: la telemetría vive y se ejecuta al 100 % en el núcleo interceptando el ciclo del CLI y su salida; no existe protocolo de telemetría para plugins y cualquier plugin queda cubierto automáticamente sin cambios.
- **¿Qué comandos cubre y cómo afecta a la versión alpha?** (2026-12-28) Solo comandos de consulta y diagnóstico (`search`, `new`, `show`, `attachment`, `mailboxes`, `doctor`) tras cargar `config.toml` (cero I/O extra cuando `enabled = false`), y esta unidad no modifica la versión alpha en `src/mailquery/__init__.py`.

## Glosario

Sin cambios

## Conciliación con el PRD

**Tabla: Conciliación con el PRD**

| ID | Contrato | Archivo | Ancla | Qué cambia | Estado |
|---|---|---|---|---|---|
| RC-01 | Requisitos funcionales de telemetría local de desarrollo y exclusión en `config`/`init` | `06-requisitos-funcionales.md` | RF-105; RF-111; después de `### 6.14 Paginación stateless` | Actualiza RF-105 y RF-111 para excluir `[runtime.telemetry]` de `mailquery config` e `init` y añade RF-119 y RF-120 en una nueva subsección | implementado |
| RC-02 | Requisito no funcional de evaluación perezosa, privacidad y aislamiento en el núcleo | `07-requisitos-no-funcionales.md` | RNF-05; después de RNF-22 | Aclara en RNF-05 que la prohibición es de telemetría externa/red y añade RNF-24 (coste cero con `enabled = false` y cero acoplamiento con plugins) | implementado |
| RC-03 | Decisión de arquitectura de telemetría local de desarrollo | `08-adr.md` | después de ADR-58 | Añade ADR-62 al final de la tabla de decisiones de arquitectura | implementado |
| RC-04 | Módulo `telemetry.py` en arquitectura del núcleo | `09-arquitectura.md` | `### 9.2 Responsabilidades de módulos` | Añade `telemetry.py` a la tabla de responsabilidades, sin relación con la API de plugins (RF-119, RNF-24) | implementado |
| RC-05 | Archivo `telemetry.py` en repo y `queries.{jsonl,csv}` en `~/.mailquery/logs/` | `10-carpetas-y-cache.md` | `### 10.1 Repositorio`; `### 10.2 Home de la aplicación` | Añade `src/mailquery/telemetry.py` en §10.1 y los archivos opcionales `logs/queries.jsonl` y `logs/queries.csv` en §10.2 (RF-119, RNF-24) | implementado |
| RC-06 | Relación con logs técnicos en `~/.mailquery/logs/` | `14-logs.md` | `## 14. Logs` | Añade bloque de telemetría local de desarrollo (`queries.jsonl` / `queries.csv`, opt-in manual, rotación independiente, best-effort, RF-119, RF-120) | implementado |
| RC-07 | Sección `[runtime.telemetry]` manual en `config.toml` y valores fijos | `15-configuracion.md` | `### 15.1 Tabla de propiedades configurables`; `### 15.3 Validación y errores`; `### 15.5 Archivo completo (todas las propiedades)`; `### 15.6 Valores fijos (no configurables)` | Documenta `[runtime.telemetry]` (`enabled`, `format`, `max_size_mb`) como opción manual de desarrollo excluida de `mailquery config`, MCP, Skill y del ejemplo completo (§15.5), preservada al reescribir `config.toml`, y extiende los valores fijos de rotación en §15.6 (RF-119) | implementado |
| RC-08 | Privacidad de telemetría local de desarrollo | `16-seguridad.md` | `### 16.2 Privacidad` | Aclara cero red/analytics externos y advierte que `queries.{jsonl,csv}` (opt-in manual, `0600`) guarda argumentos de consulta, nunca cuerpos ni respuestas (RF-119, RNF-24) | implementado |
| RC-09 | Criterios de aceptación de telemetría | `20-2-criterios-aceptacion.md` | después de AC-178 | Añade AC-191…AC-196 | implementado |
| RC-10 | Cambios visibles de 3.0.0 | `22-versiones.md` | `### 22.4 Cambios visibles en 3.0.0 (amplían §22.2)` | Añade entrada de telemetría local de desarrollo opt-in en `[runtime.telemetry]` (RF-119, RF-120) | implementado |
| RC-11 | Riesgo aceptado de argumentos de consulta en telemetría local | `23-riesgos.md` | `### 23.1 Riesgos aceptados de plugins y adjuntos` | Añade riesgo aceptado y mitigaciones de `[runtime.telemetry]` activada manualmente (RF-119, RNF-24) | implementado |

## Documentos consumidores

- `docs/INTERFACES.md`: actualizado
- `docs/security/threat-model.md`: actualizado
- `docs/tests/`: actualizado
- `skills/mailquery/SKILL.md`: sin cambio
- `docs/config.example.toml`: sin cambio
- `README.md`: sin cambio
- `README.es.md`: sin cambio

## Checklist de conciliación

**Tabla: Checklist de conciliación**

| ID | Ítem | Cómo se verifica | Estado |
|---|---|---|---|
| CL-01 | Cada fila de "Conciliación con el PRD" está aplicada en su archivo | Revisión fila por fila | pendiente |
| CL-02 | El resto del PRD no cambia | Diff del PRD limitado a los archivos de la tabla, el glosario, el Anexo D, la portada y el historial | pendiente |
| CL-03 | Los IDs de la unidad están creados y eliminados en el PRD, sin huecos ni referencias rotas | `doc_14` | pendiente |
| CL-04 | Las decisiones están en el Anexo D y el glosario está aplicado | Revisión de "Decisiones" y "Glosario" | pendiente |
| CL-05 | Los documentos consumidores están actualizados | Ninguno está `pendiente` | pendiente |
| CL-06 | No quedan textos obsoletos en el PRD ni en los documentos consumidores: "sin telemetría ni red en el núcleo", "Cero telemetría o analytics", "`[runtime]` contiene `[runtime.logging]` y `[runtime.lock]`" (sin mencionar `[runtime.telemetry]` manual) | Búsqueda de cada texto | pendiente |
| CL-07 | El defecto registrado está cerrado | Su entrada de `docs/KNOWN-DEFECTS.md` | no aplica |
| CL-08 | La versión del documento, el historial y los próximos IDs libres están al día | Portada e `HISTORIAL.md` | pendiente |
| CL-09 | La suite pasa | Suite completa, con `doc_14` y `doc_15` | pendiente |
| CL-10 | Evaluación perezosa de coste cero verificada (`enabled = false` no importa `telemetry`, no mide salida ni crea archivos) | Tests unitarios y de integración en `tests/` | pendiente |
| CL-11 | Aislamiento total en el núcleo (`mailquery.plugins` y `src/mailquery_plugins/*` sin cambios, test AST en verde y `__version__` intacto) | Test AST y `git diff` | pendiente |

## Desviaciones aprobadas

Ninguna
