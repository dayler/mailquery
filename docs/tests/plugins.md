# Plugins, drivers y API de plugin

#### UT-DRV-01 — Esquema de `[scope]`

Requisitos: AC-03 · Archivo: `tests/test_config.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `[scope."apple_mail:you@icloud.com"]` ⇒ driver `apple_mail`, cuenta resuelta dentro de sus cuentas. |
| .02 | N | Bloque `[scope."<cuenta>"]` sin `<driver>:` ⇒ `E_CONFIG_INVALID` (exit 2); la resolución prefijada `<driver>:<cuenta>` se cubre en `test_ut_drv_01_02_prefixed_fixture_config_resolves_the_native_driver`. |
| .03 | P | Etiqueta con `:` declarada con prefijo explícito funciona; sin prefijo ⇒ `E_DRIVER_UNKNOWN` (limitación documentada). |
| .04 | N | Driver con mayúsculas, guion, vacío o > 64 ⇒ `E_DRIVER_UNKNOWN`. |
| .05 | N | Driver bien formado pero no instalado ⇒ `E_DRIVER_UNKNOWN`; todos los comandos de datos fallan (no se ignora). |
| .06 | P | Dos bloques que resuelven a la misma `(driver, cuenta)` combinan `mailbox_list`. |


#### UT-DRV-02 — Resolución de cuentas por driver

Requisitos: AC-03 · Archivo: `tests/test_config.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Driver `apple_mail`: label, email único y UUID completo/prefijo ≥ 8 dentro del driver; una cuenta presente solo en la base de etiquetas es visible sin carpetas. |
| .02 | P | Plugin: `label`/`uuid` opacos, incluido un label corto (< 8) que se resuelve exacto; el prefijo de UUID no se resuelve. |
| .03 | N | Cuenta inexistente ⇒ `E_CONFIG_ACCOUNT_UNKNOWN`; ambigua ⇒ `E_ACCOUNT_AMBIGUOUS`. |
| .04 | N | Cuenta con `excluded_reason` se omite sin abortar; el `W_STORE_EXCLUDED` lo emite el plugin por `context.emit_warning` (sin lista `excluded` en `resolve_scope`). |


#### UT-DRV-03 — Driver instalado no declarado

Requisitos: AC-03 · Archivo: `tests/test_config.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Los comandos de datos no consultan un driver instalado sin bloques `[scope]`. |
| .02 | N | El helper de alcance devuelve `E_ACCOUNT_NOT_IN_SCOPE` (exit 2) para un driver instalado sin bloque `[scope]`, con el hint de declarar la cuenta. Los comandos `show` y `attachment` con ese prefijo se prueban en UT-UID-02 y UT-ATC-02. |
| .03 | N | Un prefijo de driver no instalado ⇒ `E_DRIVER_UNKNOWN` (exit 2). |


#### UT-DRV-04 — `[commands.attachments]`

Requisitos: AC-14, RF-40, RF-47 · Archivo: `tests/test_config.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Sin tabla ⇒ defaults `enabled=true`, `100`/`200`/`50`. |
| .02 | P | Valores válidos personalizados se aceptan y exponen. |
| .03 | N | `enabled` no booleano; `max_file_size_mb` 0, 501, `"100"`, `true`; `max_total_size_mb` 0, 1025; `max_count` 0, 501 ⇒ `E_CONFIG_INVALID`. |
| .04 | N | `max_total_size_mb < max_file_size_mb` ⇒ `E_CONFIG_INVALID` con hint. |
| .05 | N | Clave desconocida en `[commands.attachments]` o sección desconocida ⇒ `E_CONFIG_INVALID`. |


#### UT-DRV-05 — `doctor driver`

Requisitos: AC-02, AC-18 · Archivo: `tests/test_cli.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .02 | P | `detail` por driver con `graph (api=1; pkg …; network=…; readonly=…; body_local=…; attachments=…; native_order=…)`. |
| .05 | P | Sin config o sin bloques ⇒ `driver` no valida ningún plugin y detalla `no declared drivers`. |


#### UT-PL-01 — Registro de drivers

Requisitos: AC-01, RF-33 · Archivo: `tests/test_plugins.py`

**Tabla: Casos de UT-PL-01**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | El grupo `mailquery.backends` descubre por entry points los drivers declarados en `pyproject.toml`; el registro los lista con `driver`, `plugin_api` y versión **sin importar** los módulos; un nombre histórico (`apple_mail`/`outlook`) se acepta como plugin normal si no hay duplicado. |
| .03 | P | Metadata inyectada: un plugin externo que cumple el contrato (driver válido, API 1, capacidades y `check_compatibility()`) se registra por la misma vía y aparece en el listado; no se exige `pip install` en CI. |
| .05 | N | `driver` que no cumple `[a-z0-9_]{1,64}` (`Apple_Mail`, `apple-mail`, vacío, 65 caracteres) ⇒ `E_PLUGIN_INCOMPATIBLE`. |
| .06 | N | `plugin_api` ausente o `≠ 1` ⇒ `E_PLUGIN_INCOMPATIBLE`; el hint incluye esperado/encontrado. |
| .07 | N | Un plugin declarado no importa (dependencia faltante) ⇒ `E_PLUGIN_INCOMPATIBLE`; los demás drivers siguen siendo listables. |
| .08 | P | Carga perezosa: un comando con solo un driver declarado no importa el resto; `--version` no importa ninguno. |
| .09 | P | Orden alfabético en `drivers:` con dos drivers (plugin fake + otro entry point) y sin filtro de plataforma: todos los entry points descubiertos se listan en cualquier SO. |
| .10 | N | `driver` duplicado (dos plugins) ⇒ `E_PLUGIN_INCOMPATIBLE`, exit 3; el caso usa entry points falsos con `check_compatibility()`. |


#### UT-PL-02 — Capacidades

Requisitos: AC-02, RF-36 · Archivo: `tests/test_plugins.py`

**Tabla: Casos de UT-PL-02**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Mapa válido (`network`, `readonly`, `body_local`, `attachments`, `native_order`) aceptado y expuesto. |
| .02 | N | Falta una capacidad ⇒ `E_PLUGIN_INCOMPATIBLE`. |
| .03 | N | Valor fuera de enum (`attachments: "zip"`, `readonly: "yes"`, `native_order: "alpha"`) ⇒ `E_PLUGIN_INCOMPATIBLE`. |
| .04 | N | `attachments: "remote"` sin `network: true` ⇒ `E_PLUGIN_INCOMPATIBLE`. |
| .05 | N | `body_local: false` sin `network: true` ⇒ `E_PLUGIN_INCOMPATIBLE`. |
| .06 | P | Varios drivers, cada uno con su mapa, se validan por separado. |
| .07 | P/N | `Capabilities.execution` es opcional: `worker_thread` y `direct` son válidos; valor inválido o de tipo incorrecto ⇒ `E_PLUGIN_INCOMPATIBLE`. |


#### UT-PL-03 — `--version`

Requisitos: AC-18 · Archivo: `tests/test_plugins.py`

**Tabla: Casos de UT-PL-03**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Formato exacto: prefijo de la versión instalada (`mailquery.__version__`, sin literal) con `; drivers: <driver> <versión>,...` alfabético dentro del paréntesis. |
| .02 | P | Todos los entry points descubiertos se listan en cualquier SO (los nombres históricos `apple_mail`/`outlook` se listan igual en macOS y Windows), sin filtro de plataforma; un plugin externo se lista siempre. |
| .03 | N | Sin efectos: no crea `~/.mailquery`, no lee `config.toml`, no escribe log, no toma lock, no abre el store. |
| .04 | P | Un plugin instalado aparece listado aunque sea incompatible; `doctor` es quien reporta el problema. |
| .05 | N | No importa módulos de plugin (metadata de distribución); un plugin instalado sin metadata de plataforma no se filtra. |
| .06 | P | Sin paquete instalado (modo desarrollo), `--version` usa la versión de `__version__`/metadata de respaldo y no falla. |


#### UT-PL-04 — API de plugin y archivos autónomos

Requisitos: AC-01, RF-37 · Archivo: `tests/test_plugins.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `PluginContext(home, tmp_dir)` y `PluginError(reason, hint, detail, log_message)` con el enum cerrado de `reason`; el doble de plugin solo necesita el paquete `mailquery.plugins`. |
| .02 | N | El núcleo no lee `~/.mailquery/<driver>.toml` ni `~/.mailquery/logs/<driver>.log`: con esos archivos presentes, comandos y `doctor` se comportan igual. |
| .03 | N | El núcleo no crea, rota ni borra `<driver>.toml`, `logs/<driver>.log` ni `tmp/plugin-<driver>/`. |
| .04 | P | Escaneo de imports: `src/mailquery/plugins/**` y `backends/registry.py` solo usan stdlib y el propio paquete (RNF-12). |


#### UT-PL-05 — Contexto de plugin con la caché de ids nativos

Requisitos: RF-80, RF-36, AC-69, AC-70 · Archivo: `tests/test_plugins.py`

**Tabla: Casos de UT-PL-05**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | El plugin recibe en su `PluginContext` el acceso a la base de su driver, que se abre en su primera operación; con él asigna en `query`, registra en el aviso y resuelve en `find_message`: `show` de un uid impreso por `search` devuelve su mensaje. |
| .02 | N | El plugin no ve ni cambia las filas de otro driver ya presentes en `cache.db`; dos plugins declarados reciben accesos distintos, cada uno a su driver. |
| .03 | P | El registro funciona dentro del gancho de aviso, que corre vigilado por el tope de 30 s en un hilo trabajador; al terminar el comando, el acceso está cerrado y `cache.db` se puede borrar. |
| .04 | P | `from mailquery.plugins import short_id` funciona y es la función de la librería, importando primero `mailquery.plugins` o primero `mailquery.native_ids`; `PLUGIN_API` sigue siendo 1. |
| .05 | N | Con un plugin declarado, `mailboxes`, `doctor` y `--version` no crean `~/.mailquery/db/` ni `cache.db`. |
| .06 | N | Durante `search`, el `printed_messages` del plugin registra en una base bloqueada, sin permiso o inválida, sin capturar el error ⇒ `E_CLIENT_BUSY` (exit 5), `E_PERMISSION` (exit 3) o `E_PLUGIN_FAILED` (exit 3), sin mensajes en la salida. |


#### UT-PL-06 — Ganchos opcionales y aviso de mensajes impresos

Requisitos: RF-82, RF-83, RF-36, AC-65, AC-70 · Archivo: `tests/test_plugins.py`

**Tabla: Casos de UT-PL-06**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `printed_messages` se llama una vez por driver con los `<native_id>` de sus filas impresas, sin repetir y en el orden de la respuesta, en `search`, `search --group-by from`, `new` y `new --peek`. |
| .02 | N | No se llama en `search --count`, en una respuesta sin mensajes de `search` o de `new`, ni en `show`, `attachment`, `mailboxes` y `doctor`. |
| .03 | N | Los mensajes leídos que no van en la respuesta (más allá de `--limit` o descartados por un filtro) no van en la lista, ni un uid que solo aparece en el texto de un warning (el plugin de prueba lo pone en el warning del cuerpo de un mensaje impreso). |
| .04 | P | Un plugin sin ganchos funciona igual y no recibe nada; lo que devuelve `printed_messages` no cambia la respuesta; `plugin_api` sigue en 1. |
| .05 | N | Un `printed_messages` que lanza `PluginError` con `reason` o una excepción cualquiera ⇒ el error mapeado de RF-50 (`E_CLIENT_BUSY`, `E_PLUGIN_FAILED`…); la salida no tiene mensajes y `new` no escribe `state.json`. |
| .06 | N | Un `printed_messages` que supera el tope de 30 s (acortado en el test) ⇒ `E_CLIENT_TIMEOUT`, sin mensajes y sin escribir estado. |
| .07 | P | Con dos plugins declarados, cada uno recibe solo los `<native_id>` de sus filas. |
| .08 | N | La llamada del núcleo a `display_native_id`: sin gancho no llama a nada; con gancho devuelve su valor; un valor que no cumple las reglas de un `<native_id>` (vacío, con `/`, con `..`, con espacio) ⇒ `E_PLUGIN_FAILED` (exit 3). |

Test sin ID en `tests/test_cli.py`: un backend inyectado vía entry point como driver `apple_mail` cuyo `find_message` lanza `MessageNotFound("<hint>")` hace que `show` y `attachment` respondan con su error de "no encontrado" actual (código, mensaje y exit) y ese hint; sin la excepción, los textos no cambian.

#### UT-PL-07 — Superficie pública ampliada y ejecución declarativa

Requisitos: RF-116, RF-118, AC-181, AC-187 · Archivo: `tests/test_plugins_v1.py`

**Tabla: Casos de UT-PL-07**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `mailquery.plugins` reexporta `MailBackend`, tipos de fila, `Uid`, `MessageNotFound`, `Capabilities`, `DriverMetadata`, `PluginContext`, `PluginError`, `Reason`, `short_id` y `SHORT_ID_ALPHABET`; `mailquery.plugins.api` reexporta el protocolo de `runtime`; `RESERVED_DRIVER_NAMES` está retirado (no existe en el módulo ni en `__all__`). `PluginContext` entrega `driver`, `home`, `tmp_dir`, `native_ids`, `short_id`, `emit_warning`, `log_event` y `abort_on_timeout`, con valores por defecto seguros. |
| .02 | P | Modelo común limpio: `BodySource.location`, `MessageRow.dedupe_key` sin `global_message_id` ni `message_class`, `AccountRow.excluded_reason` sin `store_index`/`labelled`/`excluded`, `BodyRow.body_html`/`reply_evidence` opcionales; `MailBackend.check_compatibility()` no-op sobrescribible, `load_headers()` por defecto `None`, sin `labels_available`/`excluded_stores`/`parse_uid`, con `ExcludedStoreError` retirado y `MessageNotFound` operativo; `METADATA_OPERATIONS` sin operaciones de cliente retiradas. |
| .03 | P | `Capabilities.execution`: `worker_thread` por defecto ejecuta en hilo `mailquery-driver-call`; `direct` ejecuta en el hilo llamador, mapea `PluginError` con `plugin_code`, convierte fallos no mapeados y resultados inválidos en `E_PLUGIN_FAILED`, comprueba el plazo al volver ⇒ `E_CLIENT_TIMEOUT`, y conserva el paso inline legado de `internal=True`; `call_driver`/`call_optional_operation` aceptan `execution` explícito e `internal` legado; `wrap_driver` es idempotente y deja crudos los streams de plugins; `display_native_id` valida nativos de plugins y no de drivers legados; `printed_messages` se ejecuta por el protocolo. |

#### UT-PL-08 — Registro dinámico de entry points y migración a `_platform.py`

Requisitos: RF-112, RF-114, RF-117, AC-179, AC-182, AC-188, AC-189 · Archivo: `tests/test_registry_dynamic.py`

**Tabla: Casos de UT-PL-08**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Descubrimiento exclusivo por el grupo `mailquery.backends` (`importlib.metadata.entry_points(group=...)`), sin fallback estático de `apple_mail`/`outlook`. |
| .02 | N | Driver no instalado ⇒ `E_DRIVER_UNKNOWN` (exit 2), hint con los drivers instalados o `none`, `plugin_code` nulo. |
| .03 | P | Listado alfabético (`installed()`, `versions()`, `declared()`, `entries()`) solo con metadata, sin importar plugins (`load_calls == 0`), deduplicando nombres repetidos y sin filtrar por SO (nombres históricos presentes en cualquier plataforma). |
| .04 | P | Versión de entry point desde `.version`, `.dist.version` o `package_version()`; `package_version()` con metadata o `__version__`; `installed_entry_points()` tolera errores de metadata. |
| .05 | P | Carga perezosa: `info()`/`load()` solo importan el driver solicitado y reutilizan la carga. |
| .06 | N | Nombre de driver inválido, entry points duplicados y `driver` declarado distinto del entry point ⇒ `E_PLUGIN_INCOMPATIBLE`. |
| .07 | N | `plugin_api` ausente, booleano o distinto de 1 ⇒ `E_PLUGIN_INCOMPATIBLE`. |
| .08 | N | Mapa de capacidades: no mapping, clave faltante/desconocida, valores inválidos de `network`, `body_local`, `readonly`, `attachments`, `native_order` y `execution`; `attachments="remote"` o `body_local=false` sin `network=true` ⇒ `E_PLUGIN_INCOMPATIBLE`. |
| .09 | P | `Capabilities.execution` válido (`worker_thread`/`direct`) se valida y se devuelve en la metadata; ausente se omite. |
| .10 | P | `check_compatibility()` se invoca antes de `cls(context)` (orden `check` → `init`) y el constructor no se invoca si falla. |
| .11 | N | `PluginError(Reason.OS_INCOMPATIBLE, plugin_code=...)` ⇒ `E_PLUGIN_INCOMPATIBLE` (exit 3) con `message`, `hint` del plugin o por defecto y `plugin_code` propagado; otras razones conservan su código y `plugin_code`. |
| .12 | N | Fallo inesperado de `check_compatibility()` o hook ausente ⇒ `E_PLUGIN_INCOMPATIBLE`; un `MailqueryError` del hook se propaga. |
| .13 | P | `PluginContext` se pasa al constructor; instancia existente se reutiliza; fábrica con hook funciona; `open_drivers()` conserva orden y contexto; `apple_mail`/`outlook` son plugins normales (sin reservados ni clave `internal`). |
| .14 | N | `PluginError` del constructor se mapea con `plugin_code`; fallo genérico del constructor ⇒ `E_PLUGIN_INCOMPATIBLE`; `MailqueryError` del constructor se propaga; la carga del entry point se cachea. |
| .15 | N | Fallos de importación: `ImportError` y excepción genérica ⇒ `E_PLUGIN_INCOMPATIBLE`; `PluginError` ⇒ código mapeado con `plugin_code`; `MailqueryError` se propaga. |
| .16 | N | `registry.py` sin `INTERNAL_TARGETS`, `INTERNAL_CAPABILITIES`, `_internal_available`, `RESERVED_DRIVER_NAMES`, `sys.platform`, `platform.system` ni imports de `mailquery.backends`; `paths.py` y `cli_style.py` sin `sys.platform`/`platform.system`. |
| .18 | P/N | `paths.py`: `path_limits()` delega en `_platform`; layout `cache_root`/`message_dir`/`attachment_path`; fallback a `stable_identifier` por componente y por ruta; validación de `sanitized_name`; rechazo de uid vacío/sin driver/sin nativo/no prefijado (`E_USAGE`). |
| .19 | P | `cli_style.py`: `supports_color` delega en `_platform`; variantes de `TerminalStyle` (colores, glifos ASCII/Unicode, reglas, pasos, `for_stream`). |

#### UT-PL-09 — `AppleMailBackend` como plugin

Requisitos: RF-113, RF-116, RF-118, AC-187 · Archivo: `tests/test_apple_mail_plugin.py`

**Tabla: Casos de UT-PL-09**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `check_compatibility()` en no-macOS lanza `PluginError` con `Reason.OS_INCOMPATIBLE` y `plugin_code="E_APPLE_MAIL_UNSUPPORTED_OS"`. |
| .02 | P | `W_ACCOUNT_LABELS_UNAVAILABLE` se emite vía `PluginContext.emit_warning` y llega a `warnings` de la operación, sin `labels_available` ni `E_ACCOUNT_LABELS_UNAVAILABLE`. |
| .03 | P | `BodySource.location` lleva la ruta del `.emlx` del mensaje (y `None` cuando no hay), en lugar de `emlx_path`. |
| .04 | P | `MessageRow.dedupe_key` transporta el identificador global del mensaje en las filas de Apple Mail. |
| .05 | N | Los fallos de store `BUSY`, `STORE_NOT_FOUND`, `SCHEMA_UNSUPPORTED` y `PERMISSION` del backend lanzan `PluginError` con su `Reason` y un `plugin_code` del plugin. |

#### UT-PL-10 — `OutlookBackend` como plugin

Requisitos: RF-113, RF-116, RF-118, AC-187 · Archivo: `tests/test_outlook_plugin.py`

**Tabla: Casos de UT-PL-10**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `check_compatibility()` en no-Windows lanza `PluginError` con `Reason.OS_INCOMPATIBLE` y `plugin_code="E_OUTLOOK_UNSUPPORTED_OS"`. |
| .02 | N | `check_compatibility()` en Windows sin `pywin32` lanza `PluginError` con `Reason.DEPENDENCY_MISSING` y `plugin_code="E_OUTLOOK_PYWIN32_MISSING"`. |
| .03 | P | `Capabilities.execution` de `OutlookBackend` es `"direct"`. |
| .04 | P | `W_STORE_EXCLUDED` se emite vía `PluginContext.emit_warning` y llega a `warnings` de la operación. |
| .05 | P | `AccountRow.excluded_reason` de una cuenta declarada excluida lleva el motivo de la exclusión. |
| .06 | N | Outlook no en ejecución lanza `PluginError(Reason.CLIENT_NOT_RUNNING, plugin_code="E_OUTLOOK_COM_UNAVAILABLE")`. |
| .07 | P | El watchdog COM llama a `PluginContext.abort_on_timeout()` del contexto inyectado cuando vence el plazo. |

#### UT-PL-11 — Prefijo obligatorio y `AccountRow.excluded_reason`

Requisitos: RF-115, RF-118, AC-185, AC-187 · Archivo: `tests/test_config_reorg.py`

**Tabla: Casos de UT-PL-11**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Bloque sin prefijo ⇒ `E_CONFIG_INVALID` (exit 2) con hint `<driver>:<cuenta>`. |
| .02 | P | Bloque prefijado conserva `driver`/`account`. |
| .03 | P | `excluded_reason` omite la cuenta declarada sin `E_CONFIG_ACCOUNT_UNKNOWN` ni entrada en `excluded` (sin doble `W_STORE_EXCLUDED`). |
| .04 | N | Etiqueta no legible ⇒ `E_CONFIG_ACCOUNT_UNKNOWN` y el UUID resuelve. |

#### UT-PL-12 — Store de Apple Mail entre hilos, eco de claves y `parse_native_id`

Requisitos: RF-50, RF-118, AC-181, AC-186 · Archivo: `tests/test_apple_mail_plugin.py`

**Tabla: Casos de UT-PL-12**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Store real de Apple Mail bajo `execution="worker_thread"`: `call_driver` con `mailboxes` y `query` sobre el fixture comparten la conexión SQLite sin fallo de afinidad de hilo. |
| .02 | P | `recipients()` devuelve claves en la misma representación pedida (`int`/`str`), consultando con `int`, y el mismo contenido `to`/`cc`. |
| .03 | P | `parse_native_id` devuelve `int` y es aceptado por el validador del núcleo. |
