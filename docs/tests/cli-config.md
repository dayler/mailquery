# CLI y configuración

#### UT-CFG-01 — `max_size_mb`

Requisitos: RF-18, RF-19 · Archivo: `tests/test_config.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | B | 1 y 1024 ⇒ válidos. |

#### UT-CFG-02 — `retention_days`

Requisitos: RF-19 · Archivo: `tests/test_config.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `[runtime.logging].retention_days = 7` ⇒ `E_CONFIG_INVALID` con el hint `retention_days was replaced by max_size_mb`. |

#### UT-CFG-03 — `[commands].url_display`

Requisitos: RF-63 · Archivo: `tests/test_config.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Sin tabla ⇒ `neutralize`; `neutralize`, `keep` y `strip` son válidos. |
| .02 | N | `url_display = "raw"` y `url_display = 1` ⇒ `E_CONFIG_INVALID`, exit 2, `hint` con `neutralize`, `keep` y `strip`, antes de abrir el store. |
| .03 | N | Una clave desconocida en `[commands]` ⇒ `E_CONFIG_INVALID`, exit 2. |
| .04 | N | `commands = 1` (valor que no es una tabla) ⇒ `E_CONFIG_INVALID`, exit 2, antes de abrir el store. |

#### UT-CFG-04 — `[commands.attachments].timeout_seconds`

Requisitos: AC-43 · Archivo: `tests/test_config.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Sin clave ⇒ 60; 10 y 600 válidos. |
| .02 | N | 9, 601, `"60"`, `60.0` y `true` ⇒ `E_CONFIG_INVALID`, exit 2, también en `search` y `show`, antes del store. |
| .03 | B | Con un valor válido, `show` y `search` dan la misma salida que sin la clave. |

#### UT-CFG-05 — `[runtime.logging].json`

Requisitos: RF-88, AC-77 · Archivo: `tests/test_config.py`, `tests/test_cli.py`

**Tabla: Casos de UT-CFG-05**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Sin la clave ⇒ `json` es `false`; `true` y `false` se cargan como booleanos. |
| .02 | N | `json = "yes"` ⇒ `E_CONFIG_INVALID` (exit 2), y la ejecución lo registra en `mailquery.log` en texto. |
| .03 | N | `json = true` con otra clave inválida ⇒ `E_CONFIG_INVALID`, registrado en `mailquery.log` en texto, sin crear `mailquery.jsonl`. |

#### UT-CFG-06 — Configuración del log del servidor

Requisitos: RF-84 · Archivo: `tests/test_config.py`

**Tabla: Casos de UT-CFG-06**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `load_logging_config` toma `level`, `max_size_mb` y `json` de `[runtime.logging]` aunque el resto del archivo no sea válido. |
| .02 | B | Archivo ausente, TOML inválido o `[runtime.logging]` inválida ⇒ texto, `info` y 10 MB, sin lanzar. |

#### UT-CFG-07 — `[runtime.lock]`

Requisitos: RF-89, AC-80 · Archivo: `tests/test_config.py`

**Tabla: Casos de UT-CFG-07**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Sin `[runtime.lock]`: `retries = 5`, `initial_delay_ms = 150` y `backoff_factor = 2`. Con una sección que solo declara `retries`, las otras dos claves valen su valor por defecto. |
| .02 | B | Se aceptan `retries` 0 y 10; `initial_delay_ms` 10 y 5000; `backoff_factor` 1, 1.5 y 10. |
| .03 | N | `retries` igual a `-1`, `11`, `"5"`, `5.0` o `true` ⇒ `E_CONFIG_INVALID` (exit 2) con el rango 0 a 10 en el `hint`: `valid range: 0..10` fuera de rango y `set retries to an integer between 0 and 10` con otro tipo. |
| .04 | N | `initial_delay_ms` igual a `9` o `5001` ⇒ `E_CONFIG_INVALID` con `valid range: 10..5000` en el `hint`. |
| .05 | N | `backoff_factor` igual a `0.5`, `11`, `"2"` o `true` ⇒ `E_CONFIG_INVALID` con el rango 1 a 10 en el `hint`: `valid range: 1..10` fuera de rango y `set backoff_factor to a number between 1 and 10` con otro tipo. |
| .06 | N | La clave `max_delay_ms` en `[runtime.lock]` ⇒ `E_CONFIG_INVALID` con `retries`, `initial_delay_ms` y `backoff_factor` en el `hint`. |
| .07 | N | Los `hint` de sección desconocida y de clave de primer nivel desconocida nombran `[scope]`, `[commands]` y `[runtime]`. |
| .08 | P | `load_logging_config` con `[runtime.lock] retries = 11` devuelve la configuración del log sin fallar. |

#### UT-CFG-08 — `[commands.search].max_age`

Requisitos: RF-96, AC-126 · Archivo: `tests/test_config.py`

**Tabla: Casos de UT-CFG-08**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Ausencia de `config.toml` o de `[commands.search].max_age` ⇒ `max_age == "1y"` y `max_age_seconds == 365 * 86400`. |
| .02 | P | Unidades válidas (`1d`, `2w`, `3mo`, `1y`, `100y`, mayúsculas `3MO`) ⇒ segundos exactos (`d=86400`, `w=7d`, `mo=30d`, `y=365d`). |
| .03 | P | `"none"` y `"NONE"` ⇒ `max_age_seconds is None`. |
| .04 | N | Valores inválidos (`"0d"`, `"10min"`, `"2h"`, `"101y"`, `""`, `"abc"`, `90`, `false`) ⇒ `E_CONFIG_INVALID` (exit 2) con formato y rango en `hint`. |
| .05 | N | Clave desconocida en `[commands.search]` ⇒ `E_CONFIG_INVALID` nombrando `max_age` en el `hint`. |

#### UT-CLI-04 — Opciones que no existen

Requisitos: RF-16, RF-19, RF-24 · Archivo: `tests/test_cli.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `--format`, `--config`, `--home`, `--quiet`, `--verbose`, `--no-color`, `--timeout` y `--backend` ⇒ `E_USAGE`, exit 2, cada una. |

#### UT-CLI-05 — `--log-level`

Requisitos: RF-18, PRD §12.1 · Archivo: `tests/test_cli.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `--log-level debug` sobreescribe `[runtime.logging].level`. |
| .02 | N | Después del subcomando ⇒ `E_USAGE`. |

#### UT-CLI-08 — UTF-8 y LF

Requisitos: RF-30 · Archivo: `tests/test_cli.py`

Por pipe en subprocess, con cp1252 y `PYTHONUTF8=0`.

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | JSON con texto no ASCII ⇒ bytes UTF-8. |
| .02 | P | JSON de error y resumen en `stderr` ⇒ UTF-8. |
| .03 | N | Ningún `\r\n` en `stdout` ni `stderr`. |

#### UT-CLI-09 — Códigos de salida y JSON de error

Requisitos: RF-22 · Archivo: `tests/test_cli.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Cada uno de los 31 códigos `E_*` vigentes de `mailquery.errors._EXIT_ERRORS` ⇒ su exit (6 para `E_CLIENT_NOT_RUNNING`); sobre plano `{ok: false, command, code, errors, hint}` con líneas `core [<CODE>]: <msg>`, un solo JSON y resumen en `stderr`. |

#### UT-CLI-10 — `doctor`: dependencias en Apple Mail

Requisitos: RF-23 · Archivo: `tests/test_cli.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | Los checks de `apple_mail` (`store`, `envelope_index`, `schema`, `readonly_strategy`, `accounts_db`) viven en `plugins[apple_mail].checks` con reasons `store_not_found`/`permission` en minúscula; `config` de núcleo queda `ok` y el `config` del plugin reporta `E_STORE_NOT_FOUND`. |
| .02 | P | Sin bloques `[scope]` ⇒ `config` de núcleo `ok` y `plugins: []`. |
| .03 | N | `envelope_index` falla con `store` bien ⇒ `schema` y `readonly_strategy` del plugin `not evaluated: envelope_index failed`. |
| .04 | N | Un `schema` fallido del plugin no bloquea el `config` de núcleo; una config con sintaxis inválida se reporta igual. |
| .05 | P | Bloque declarado con UUID (`apple_mail:<UUID>`) y `accounts_db` caído ⇒ `accounts_db` del plugin falla con `Accounts4.sqlite unavailable`; el `config` común queda `ok`. |

#### UT-CLI-11 — `doctor`: `state`

Requisitos: RF-23 · Archivo: `tests/test_cli.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `lookback = "15min"` y sin `state.json` ⇒ el detalle de `doctor` (§12.8) con `15min`. |
| .02 | P | Con cursor ⇒ `ok=true`, detalle `schema: 3; cursors: apple_mail last_uid=apple_mail:42`. |

#### UT-CLI-12 — `doctor`: `envelope_index`

Requisitos: RF-23 · Archivo: `tests/test_cli.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Con `-shm` ⇒ abre la base viva; `readonly_strategy` se lee en `plugins[]` con `live_ro`. |
| .02 | N | Base ilegible (permiso, mock sobre `mailquery_plugins.apple_mail.store`) ⇒ `ok=false` en los checks del plugin. |

#### UT-CLI-13 — Home

Requisitos: RNF-05 · Archivo: `tests/test_cli.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | POSIX: home 0755 ⇒ `home` `ok=false`. |
| .02 | N | `win32` parcheado: crear el archivo de prueba lanza `PermissionError` ⇒ `ok=false`. |

#### UT-CLI-14 — Comando `mcp`

Requisitos: RF-84, RF-87, AC-75 · Archivo: `tests/test_cli.py`

**Tabla: Casos de UT-CLI-14**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `mailquery --help` lista `mcp` con el texto `serve the read commands as MCP tools over stdio`, y su línea `Output:` dice que `mcp serve` habla el protocolo MCP por stdout. |
| .02 | N | `mailquery mcp` ⇒ `E_USAGE`, exit 2, JSON de error con `"command": "mcp"`. |
| .03 | N | `mailquery mcp serve extra` ⇒ lo mismo. |
| .04 | P | `mailquery mcp --help` y `mailquery mcp serve --help` muestran `claude mcp add --scope user mailquery -- mailquery mcp serve` y la entrada genérica `mcpServers`. |
| .05 | P | `mailquery --log-level debug mcp serve` se acepta. |
| .06 | P | `cli.main` con `mcp serve` en el mismo proceso, con stdin y stdout sustituidos, responde a `initialize` y devuelve 0 al terminar stdin. |

#### UT-CLI-15 — Reintento del lock en los comandos

Requisitos: RF-89, AC-79, AC-80 · Archivo: `tests/test_cli.py`

**Tabla: Casos de UT-CLI-15**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Lock retenido 2 s por otro proceso, sin `[runtime.lock]`: `search` termina con exit 0 tras liberarse y su salida es la de una ejecución sin espera salvo `generated_at` y `scan.duration_ms`. |
| .02 | N | `retries = 2`, `initial_delay_ms = 100` y lock retenido 60 s: `E_LOCKED` (exit 5) tras dos pausas de 100 y 200 ms, registradas en el `sleep` del lock, y antes de 10 s, con el `message` `another mailquery run is already in progress` y el `hint` `still held after 2 retries: <ruta>; retry later ([runtime.lock] in ~/.mailquery/config.toml sets the retries)`, comparados literalmente con la ruta del lock. |
| .03 | N | `retries = 0` y lock retenido: `E_LOCKED` sin esperar, con el `hint` `wait for the running invocation to finish and retry (the harness should only retry exit code 5)`. |
| .04 | P | `search`, `new`, `show`, `attachment` y `mailboxes` construyen el lock con `config.lock`. |
| .05 | N | Cada comando de datos con `retries = 11`: `E_CONFIG_INVALID` (exit 2) con el rango en el `hint`, sin tomar el lock. |
| .06 | P | `doctor` con el lock retenido: `held by another mailquery process` sin ninguna pausa, con cualquier `[runtime.lock]`; con `retries = 11`, el chequeo `config` informa el error y el chequeo `lock` responde sin esperar. |
| .07 | P | `mailquery --help` muestra, después de la línea `Configuration:`, la línea `Lock: a busy run lock is retried 5 times, pausing 150 ms and doubling each time ([runtime.lock] in config.toml)`, partida en dos líneas de 100 columnas como mucho con la continuación sangrada. |
| .08 | P | Dos `new` lanzados a la vez, cada uno de menos de 2 s: los dos terminan con exit 0 y cada mensaje nuevo sale en uno solo. |
| .09 | N | El archivo del lock no se puede abrir: el comando da `E_PERMISSION` sin esperar. |

#### UT-INS-01 — Comprobación final de `install.ps1`

Requisitos: RNF-05 · Archivo: `tests/test_install_scripts.py`

Solo en `win32`, con `pipx` y `mailquery` falsos al inicio del `PATH`.

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `import win32com` falla en el venv ⇒ muestra el problema con el hint `pipx reinstall mailquery`, exit ≠ 0. |
| .02 | N | `mailquery -v` falla o no muestra `drivers:` ⇒ ídem. |
| .03 | P | Todo bien ⇒ exit 0 y `config.toml` sembrado con la ACL restringida. |

#### UT-INS-02 — Aviso de deprecación de los instaladores

Requisitos: RF-101, AC-151 · Archivo: `tests/test_install_scripts.py`

**Tabla: Casos de UT-INS-02**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `scripts/install.sh` contiene el aviso de deprecación con `pipx install mailquery`, `uv tool install mailquery`, `mailquery init`, `mailquery mcp install` y `mailquery skill install`; `sh -n`, `--help` y `--dry-run --no-config` siguen funcionando y el aviso aparece en la salida del dry-run. |
| .02 | P | `scripts/install.ps1` contiene el mismo aviso y el parser de PowerShell no reporta errores cuando `pwsh` está disponible. |
| .03 | P | `scripts/install.bat` contiene el mismo aviso y sigue delegando en `install.ps1`. |
| .04 | P | `skills/install.sh` contiene el mismo aviso; `sh -n`, `--help` y `--dry-run --path DIR` siguen funcionando y el aviso aparece en la salida del dry-run. |
| .05 | P | `skills/install.ps1` contiene el mismo aviso y el parser de PowerShell no reporta errores cuando `pwsh` está disponible. |

#### UT-CLI-16 — Varios uids en `show`

Requisitos: RF-90, AC-85, AC-86, AC-87, AC-88, AC-91, AC-92 · Archivo: `tests/test_cli.py`

**Tabla: Casos de UT-CLI-16**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `show A B C A`: exit 0, `content_notice`, `messages[]` con `A` y `B` en ese orden y una vez cada uno, `failed[]` con un objeto para `C` cuyo `code`, `message` y `hint` son los de `show C`, y `not_delivered: []`. |
| .02 | P | Con tres uids, el lock se construye y se toma una vez y `BackendRegistry.open` abre el driver una vez (sin `get_backend`). |
| .03 | P | `show A --fields subject B`, `show A B --fields subject` y `show --fields subject A B` dan la misma salida salvo `generated_at`. |
| .04 | P | Con uno y con varios uids, las claves de primer nivel son exactamente `ok`, `command`, `generated_at`, `content_notice`, `messages`, `failed`, `not_delivered` y `warnings`, en ese orden; no hay `message` ni `count`. |
| .05 | N | `show C`: el sobre plano de error (`ok/command/code/errors/hint`) y el mismo exit que en la línea base (`E_USAGE`, 2, `message uid <C> was not found` y su hint), `failed[]` conserva `uid`/`code`/`message`/`hint` y el log tiene su `event=error`; `show C D` devuelve el error de `C`. |
| .06 | N | 51 uids: `E_USAGE` (exit 2) con el mensaje `show accepts at most 50 uids, got 51` y el hint `split the uids into several calls`, sin crear `~/.mailquery` ni abrir el cliente; también si 50 son el mismo uid. |
| .07 | B | 50 uids, con repeticiones: exit 0. |
| .08 | N | `show A X`, con `X` de formato inválido (`apple_mail:bad!`): el `E_USAGE` de `show X`, sin crear `~/.mailquery` ni abrir el cliente; `apple_mail:abc` ya no es inválido de sintaxis. |
| .09 | N | `--fields foo` con 51 uids: el error de `--fields`; 51 uids con el primero de formato inválido: el error del número de uids. |
| .10 | P | Los uids sin prefijo (`83143`) ⇒ `E_USAGE`; los prefijados repetidos (`show apple_mail:83143 apple_mail:83143`) colapsan en un solo mensaje; `show apple_mail:99999` (inexistente): un solo elemento en `failed[]` con `uid` `apple_mail:99999`; en `not_delivered[]` cada uid sale con la forma escrita; `apple_mail:083143` y `apple_mail:83143` cuentan como dos uids distintos. |
| .11 | P | `show B A`: `messages[]` con `B` y después `A`; `failed[]` y `not_delivered[]` siguen el orden pedido. |
| .12 | P | Cinco mensajes con cuerpos de más de 20.000 caracteres y un uid inexistente pedido después del cuarto: `messages[]` con los tres primeros (`body_truncated: true`), `not_delivered[]` con el cuarto, el inexistente y el quinto, en ese orden, y `failed: []`; con `--fields subject`, los cinco en `messages[]`, `not_delivered: []` y el inexistente en `failed[]`. |
| .13 | B | Tres cuerpos de 20.000 caracteres se entregan (60.000); un cuarto con un cuerpo de 1 carácter va a `not_delivered[]`; un cuarto con `body_text` `""` se entrega. |
| .14 | P | Con `--fields attachments` y con `--fields body_truncated`, seis uids de cuerpo largo se entregan todos: sin `body_text` no hay tope. |
| .15 | P | `show A B C --strip-links`, con `A` y `B` con enlaces externos y sin `Accounts4.sqlite`: las URLs de los dos mensajes se sustituyen; `warnings[]` lleva primero `W_ACCOUNT_LABELS_UNAVAILABLE` una vez, después los de `A` y después los de `B`, cada uno con el uid completo de su mensaje, y ninguno nombra `C`. |
| .16 | N | Un uid de una cuenta no declarada: en `failed[]` con `uid`, `code`, `message` y `hint` de su `show` aislado (`E_ACCOUNT_NOT_IN_SCOPE`); los demás se entregan con exit 0. |
| .17 | N | `nosuchdriver:1` (driver no instalado) junto a `A`: en `failed[]` con `E_DRIVER_UNKNOWN`; solo, el sobre plano de error sin crear `~/.mailquery`. |
| .18 | N | `config.toml` inválido o lock ocupado con varios uids: el sobre plano de error de la llamada (`ok/command/code/errors/hint`, `E_CONFIG_INVALID` o `E_LOCKED`) con su exit, sin `messages` ni `warnings`. |
| .19 | P | `--show-native-id` con varios uids de Apple Mail: la salida es la misma que sin la opción salvo `generated_at`. |
| .20 | P | `mailquery --help` muestra `show one or more messages by uid`; `show --help` muestra `UID [UID ...]`, la descripción `Show one or more messages by uid.`, el texto del posicional `message uid (see mailquery search); up to 50 per call`, el de `--fields` y el de `--show-native-id` de la sección "Ayuda" de la unidad (comparados con los espacios normalizados) y el epílogo de ejemplos y notas. |
| .21 | P | El `event=end` de un `show` con dos mensajes entregados y un uid en `failed[]` lleva `count=2`, y el log no tiene `event=error`. |
| .22 | B | Cinco cuerpos largos seguidos de `nosuchdriver:1` y de un uid de una cuenta no declarada, pedidos después del cuarto: los dos van a `not_delivered[]`, no a `failed[]`. |
| .23 | N | `show -- -x`: el separador se conserva y `-x` se valida como uid, que da el `E_USAGE` de formato de `show -x` con `-x` en el mensaje, no el de argumento obligatorio ausente. |
| .24 | P | Con varios uids, los warnings de cuerpo de cada mensaje salen agrupados en el orden de `messages[]`, y los de la llamada primero. |

#### UT-CLI-18 — Opción `--keep-quoted` y ayuda de `show`

Requisitos: RF-73, RF-91, AC-104, AC-92 · Archivo: `tests/test_cli.py`

**Tabla: Casos de UT-CLI-18**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `show --help`, `search --help` y `new --help` muestran el texto literal de `--keep-quoted`; `show --help` muestra el de `--fields`. |
| .02 | N | `--keep-quoted` en `mailboxes`, `doctor`, `attachment` y `mcp` devuelve `E_USAGE`. |

#### UT-CLI-19 — Flag global `--compact` y ayudas

Requisitos: RF-16, RF-84, RF-93, AC-108, AC-75 · Archivo: `tests/test_cli.py`

**Tabla: Casos de UT-CLI-19**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `mailquery --compact <cmd>` (y los dos órdenes con `--log-level`) emite JSON compacto de una línea con el mismo objeto parseado que sin `--compact` en `search` (plana, `--group-by`, `--count`), `new`, `show`, `attachment`, `mailboxes` y `doctor --json`. |
| .02 | P | Los errores JSON previos al despacho y los del subcomando salen compactos con `--compact`: sin subcomando, `--unknown`, `--log-level bogus search`, `search --unknown-flag`, `search --since bogus`, `mcp` y `mcp serve extra`. |
| .03 | N | `mailquery search --compact` y `mailquery --log-level --compact search` devuelven `E_USAGE` (exit 2) en JSON formateado con sangría de 2 espacios. |
| .04 | P | Con `-h`/`--help`, `-v`/`--version`, `doctor` sin `--json` y `mailquery --compact mcp serve` (con `stdin` en EOF, exit 0), `--compact` no tiene efecto ni da error. |
| .05 | P | `mailquery --help` muestra `usage: mailquery [-h] [-v] [--log-level LEVEL] [--compact] <command> ...` y el texto de `--compact`; `mailquery mcp --help` y `mailquery mcp serve --help` documentan la salida JSON compacta automática. |
| .06 | P | `mailquery --compact attachment --index 1 not-a-uid` (y con `unknown_driver:1`) devuelve `E_USAGE`/`E_DRIVER_UNKNOWN` (exit 2) en JSON compacto de una línea; sin `--compact` el mismo error sale en JSON formateado con sangría de 2 espacios. |

#### UT-CLI-20 — `--max-bytes`: rango, orden de validación previa y ayuda

Requisitos: RF-94, RF-71, RF-73, AC-116, AC-52 · Archivo: `tests/test_cli.py`

**Tabla: Casos de UT-CLI-20**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `--max-bytes` con `4095`, `10000001`, `0`, `-1` y `abc` en `search`, `new` y `show`, y `search --count --max-bytes 4096`, devuelven `E_USAGE` (exit 2) sin crear `~/.mailquery` ni abrir el cliente, con los mensajes y hints literales de RF-94 (`abc` lo rechaza el parser); `4096` y `10000000` pasan la validación previa sin error. |
| .02 | N | Orden de validación previa: `search --count --max-bytes 100` da el error de `--count`; `show --fields bogus --max-bytes 100 A` da el de `--fields`; `show --max-bytes 100 bad_uid` da el de `--max-bytes`; `search --group-by from --limit 99 --max-bytes 100` da el de `--limit`. |
| .03 | N | `mailboxes --max-bytes 4096`, `attachment <uid> --all --max-bytes 4096` y `doctor --max-bytes 4096` devuelven `E_USAGE` (exit 2). |
| .04 | P | `search --help`, `new --help` y `show --help` contienen literalmente el texto de `--max-bytes` de la sección "Ayuda" y `search --help` ya no contiene la frase obsoleta `it cannot be combined with --fields, --group-by or --limit`. |
| .05 | P | `show UID --max-bytes 4096 --fields headers UID2` (la opción entre uids) consume su valor, no lo trata como uid y entrega los dos uids en el orden pedido, sin `failed[]` ni `not_delivered[]`. |
| .06 | N | `search --limit` sin `--group-by` acepta `1..500` cuando solo lee metadatos y `1..200` cuando hay términos efectivos en `--text`/`--text-any` o `--fields` con `snippet`/`body`/`all`; `0`, `501` y `-3` (metadatos) y `201` (cuerpo) devuelven `E_USAGE` (exit `2`) antes de crear `~/.mailquery`, con `(max 500)`/`(max 200)` en `message` y `1..500`/`1..200` en `hint`. |

#### UT-CLI-21 — Filtros de exclusión en la CLI

Requisitos: RF-95, RF-73, AC-122 · Archivo: `tests/test_cli.py`

**Tabla: Casos de UT-CLI-21**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `new --not-from x`, `new --not-subject x`, `show --not-from x <uid>`, `attachment <uid> --all --not-from x`, `mailboxes --not-from x` y `doctor --not-from x` dan `E_USAGE` (exit 2). |
| .02 | P | `search --help` contiene literalmente los textos de "Ayuda" de `--not-from` y `--not-subject`. |

#### UT-CLI-22 — `--since` obligatorio y tope `[commands.search].max_age` en la CLI

Requisitos: RF-96, AC-123, AC-124, AC-126, AC-128 · Archivo: `tests/test_cli.py`

**Tabla: Casos de UT-CLI-22**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `search` sin `--since` (y con `--from`, `--unread`, `--text`) ⇒ `E_USAGE` (exit 2) con `--since 3mo` en `hint`, sin crear `~/.mailquery` ni leer `config.toml`. |
| .02 | N | `search --count` y `search --group-by from` sin `--since` ⇒ `E_USAGE` (exit 2). |
| .03 | N | `search` sin `--since` con `[commands.search].max_age = "none"` ⇒ sigue dando `E_USAGE` (exit 2). |
| .04 | P | `new`, `show`, `attachment`, `mailboxes` y `doctor` no exigen `--since`. |
| .05 | N | `search --since 2y` (con default `1y`) ⇒ `E_TIME_OUT_OF_RANGE` (exit 4) antes de abrir el cliente, con el límite activo, recomendación `3mo` y `~/.mailquery/config.toml` en `hint`. |
| .06 | N | Con `[commands.search].max_age` inválido, un comando de datos (`search --since 1w`) devuelve `E_CONFIG_INVALID` (exit 2) con formato y rango en `hint`, y `doctor --json` hace fallar el chequeo `config`. |
| .07 | P | `search --help` documenta `--since` obligatorio, `[commands.search].max_age`, `E_TIME_OUT_OF_RANGE`, recomendación `3mo`, ejemplos con `--since` y no menciona `E_UNBOUNDED_SCAN`. |


#### UT-CLI-23 — Instaladores informativos `mcp install` y `skill install`

Requisitos: RF-102, RF-103, AC-147, AC-148, AC-149 · Archivo: `tests/test_harness_install.py`

**Tabla: Casos de UT-CLI-23**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `mcp install` sin flags: exit `0`, texto inglés exacto con encabezado, nota de no edición, prompt de copiar y pegar y pie con `--json`; no crea archivos en `HOME` ni `~/.mailquery`. |
| .02 | P | `mcp install --json` y `--compact`: JSON válido con `ok: true`, `command`, `server` (`name`, `transport: "stdio"`, `command`, `resolved_command` resuelto o `null`, `args: ["mcp", "serve"]`), `mcp_servers`, `examples` (`claude_code`, `generic_json`) y `notes`; funciona sin `config.toml`. |
| .03 | N | `mcp install` con `HOME` inexistente o no escribible no falla ni crea directorios. |
| .04 | P | `skill install` sin flags: exit `0`, texto inglés exacto con el prompt que invoca `mailquery skill install --print`; no escribe en disco. |
| .05 | P | `skill install --json` y `--compact`: JSON válido con `ok: true`, `command`, `skill` (`name`, `version`, `filename`, `source_path`, `print_command`), `common_targets` y `notes`. |
| .06 | P | `skill install --print`: exit `0`, `stdout` idéntico byte a byte (UTF-8) a `skills/mailquery/SKILL.md`, sin cabeceras. |
| .07 | N | `skill install --json --print`: exit `2`, JSON de error con `code: "E_USAGE"` y `command: "skill"`. |


#### UT-CFG-09 — Escritor atómico y validador de `config.toml`

Requisitos: RF-105, RF-111, AC-155, AC-177 · Archivo: `tests/test_config_writer.py`

**Tabla: Casos de UT-CFG-09**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Primera creación en `home` inexistente: `home` `0700` y `config.toml` `0600` (POSIX), sin `.bak-*`. |
| .02 | P | Modificación de `config.toml`: respaldo `config.toml.bak-<YYYYMMDDHHMMSS>` (`0600`) con el contenido anterior y reemplazo atómico (`0600`). |
| .03 | P | Sin cambios efectivos: `changed=False`, sin respaldo, `mtime_ns` intacto. |
| .04 | P | `dry_run`: preview completo (primera vez) o diff unificado (modificación) sin crear respaldo ni tocar disco. |
| .05 | N | Validación en memoria: TOML inválido, tipo o rango fuera de §15.1 o clave heredada fallan con `E_CONFIG_INVALID` sin tocar `config.toml`; las rutas usadas son `[commands.search]`. |
| .06 | N | Aislamiento de plugins: `~/.mailquery/<driver>.toml` preexistente no se lee ni se escribe (byte a byte intacto). |
| .07 | N | Catálogo escalar `CONFIG_KEYS` de 19 claves en `[commands]`/`[runtime]` (incluidas `commands.url_display` y `commands.mcp.max_bytes`): tipos, rangos y `E_CONFIG_INVALID` ante clave, tipo o rango inválidos. |
| .08 | P | Serializador determinista: `[commands]` y `[runtime]` con sus escalares directos antes de sus subtablas (`[commands.search]`, `[commands.new]`, `[commands.attachments]`, `[commands.mcp]`, `[runtime.logging]`, `[runtime.lock]`); preserva `[scope."..."]` y las tablas heredadas, y escapa nombres TOML. |
| .09 | N | `load_raw_config`: archivo ausente ⇒ `{}`; TOML inválido o ilegible ⇒ `E_CONFIG_INVALID`. |
| .10 | N | Fallos de respaldo o de reemplazo atómico se reportan como `E_CONFIG_INVALID`. |
| .11 | P | `apply_config_change` reenvía el registro de backends a la validación y escribe `config.toml` para una cuenta de plugin declarada en `[scope]`. |
| .12 | P | `CONFIG_KEYS` contiene exactamente las 19 claves escalares de las 3 raíces; `commands.url_display` tiene 2 segmentos y `commands.mcp.max_bytes` 3, con default `40000`. |
| .13 | N | `lookup_config_key` y `get_effective_value` rechazan las claves heredadas de 2 segmentos (`search.max_age`, `content.url_display`, `logging.level`, `lock.retries`, `new.lookback`, `attachments.enabled`) con `E_CONFIG_INVALID` y un `hint` que nombra la ruta nueva. |
| .14 | P | `commands.mcp.max_bytes` se escribe en `[commands.mcp]`, se relee con `get_effective_value` y sobrevive a una escritura válida de `config.toml`. |
| .15 | N | `apply_config_change` rechaza `[scope."<cuenta>"]` sin prefijo con `E_CONFIG_INVALID` (exit 2) y hint `<driver>:<cuenta>`, sin tocar disco. |


#### UT-CFG-10 — Comando `mailquery config`

Requisitos: RF-105, RF-111, AC-153, AC-154, AC-155, AC-177 · Archivo: `tests/test_config_cli.py`

**Tabla: Casos de UT-CFG-10**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `config path` imprime la ruta de `config.toml` y si el archivo existe o no. |
| .02 | P | `config list` (texto, `--json` y `--json --compact`) muestra las cuentas de `[scope]` con su `mailbox_list` y las 19 opciones efectivas con rutas de 2 o 3 segmentos (`commands.*`, `runtime.*`) frente a los defaults de §15.1. |
| .03 | P | `config get <key>` (texto y `--json`) devuelve el valor efectivo de las claves documentadas, incluidas `commands.url_display` y `commands.mcp.max_bytes`, usando el default cuando el archivo las omite. |
| .04 | N | Clave desconocida en `get` o `set` ⇒ `E_CONFIG_INVALID` (exit `2`) sin escribir; una clave heredada de 2 segmentos (`search.max_age`, `content.url_display`, `logging.level`) ⇒ `E_CONFIG_INVALID` con un `hint` que nombra la ruta nueva. |
| .05 | P/N | `set` válido actualiza el valor en su tabla anidada (`[commands.search]`, `[commands.mcp]`, `[commands]`, `[runtime.*]`); tipo o rango inválido, o sección no-tabla, ⇒ `E_CONFIG_INVALID` (exit `2`) sin escribir; repetir el valor da `No changes.`. |
| .06 | P/N | `add "<account>"` declara `[scope."<account>"]` sin `mailbox_list`; repetirlo (también con `<driver>:`) da `No changes.`; driver, cuenta vacía o `scope` no-tabla fallan con exit `2`. |
| .07 | P/N | `add "<account>" "<folder>"` valida la cuenta contra el driver y cada carpeta con `resolve_mailbox`, y añade sin duplicados sin distinguir mayúsculas; cuenta o carpeta inválida falla con exit `2` sin escribir. |
| .08 | P | `remove "<account>" "<folder>"` elimina la carpeta; al quitar la última elimina `mailbox_list` y conserva la cuenta. |
| .09 | P | `remove "<account>"` elimina el bloque y, si era el único, la sección `scope`. |
| .10 | N | Cuenta no declarada o carpeta ausente de `mailbox_list` ⇒ `E_USAGE` (exit `2`) sin modificar el archivo. |
| .11 | P | `--dry-run` en `set`/`add`/`remove` muestra el contenido nuevo o un diff unificado sin crear respaldo ni escribir; una escritura real crea `.bak-<ts>` `0600`, deja `config.toml` `0600` y no toca `<driver>.toml`. |

#### UT-CFG-11 — Núcleo de configuración en 3 raíces y `McpConfig`

Requisitos: RF-110, RF-111, AC-175, AC-176 · Archivo: `tests/test_config_reorg.py`

**Tabla: Casos de UT-CFG-11**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `Config` vacío o ausente toma los defaults exactos (`commands.mcp.max_bytes = 40000`, `commands.url_display = "neutralize"`, `runtime.lock.backoff_factor = 2.0`). |
| .02 | P | Tabla completa de 3 raíces (`[scope."..."]`, `[commands]` con sus subtablas, `[runtime]` con sus subtablas) parsea sus 19 claves escalares correctamente. |
| .03 | B | `commands.mcp.max_bytes` acepta los bordes `4096` y `10000000`, y rechaza `4095`, `10000001`, `"4096"` y `True` con `E_CONFIG_INVALID` (exit `2`). |
| .04 | P | `load_mcp_config(home)` devuelve un `McpConfig` cuya `max_bytes` se relee en cada llamada y vale `40000` si falta el archivo o el valor es inválido, sin lanzar excepción. |
| .05 | N | Subtabla o clave desconocida dentro de `[commands]` o `[runtime]` ⇒ `E_CONFIG_INVALID` (exit `2`). |
| .06 | N | Mezclar en el mismo archivo una sección heredada (p. ej. `[search]`) y su equivalente nueva (`[commands.search]`) ⇒ `E_CONFIG_INVALID`. |
| .07 | P | `[commands].url_display` antes y después de subtablas `[commands.search]`, y tipos escalares inválidos (`commands = "bad"`) ⇒ `E_CONFIG_INVALID`. |
| .08 | P | Un archivo con las seis secciones heredadas (`[search]`, `[new]`, `[attachments]`, `[content]`, `[logging]` y `[lock]`) ⇒ `E_CONFIG_INVALID`. |
| .09 | N | Sección heredada `[search]` ⇒ `E_CONFIG_INVALID` (exit `2`) con el `hint` que nombra la ruta nueva (`[commands.search]`). |
| .10 | N | Sección heredada `[new]` ⇒ `E_CONFIG_INVALID` (exit `2`) con el `hint` que nombra la ruta nueva (`[commands.new]`). |
| .11 | N | Sección heredada `[attachments]` ⇒ `E_CONFIG_INVALID` (exit `2`) con el `hint` que nombra la ruta nueva (`[commands.attachments]`). |
| .12 | N | Sección heredada `[content]` ⇒ `E_CONFIG_INVALID` (exit `2`) con el `hint` que nombra la ruta nueva (`[commands].url_display`). |
| .13 | N | Sección heredada `[logging]` ⇒ `E_CONFIG_INVALID` (exit `2`) con el `hint` que nombra la ruta nueva (`[runtime.logging]`). |
| .14 | N | Sección heredada `[lock]` ⇒ `E_CONFIG_INVALID` (exit `2`) con el `hint` que nombra la ruta nueva (`[runtime.lock]`). |
| .15 | N | `load_logging_config` y `load_mcp_config` ante un archivo con secciones heredadas siguen sin lanzar en `mcp serve` y devuelven defaults seguros (el proceso hijo devuelve `E_CONFIG_INVALID`). |

#### UT-CFG-12 — Superficies unitarias de `config`, `init` y `mailboxes`

Requisitos: RF-105, RF-106, RF-112, RF-115, RF-117; AC-185, AC-187, AC-188 · Archivo: `tests/test_config_cli_unit.py`

**Tabla: Casos de UT-CFG-12**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `config add` sin `<driver>:` ⇒ `E_USAGE` (exit 2) con hint `<driver>:<cuenta>`, sin escribir `config.toml`. |
| .02 | N | `config remove` sin `<driver>:` ⇒ `E_USAGE` (exit 2) con hint `<driver>:<cuenta>`. |
| .03 | N | `init --yes --account` sin `<driver>:` ⇒ `E_USAGE` (exit 2) con hint `<driver>:<cuenta>`, sin escribir. |
| .04 | P | `config add "<driver>:<cuenta>"` escribe `[scope."<driver>:<cuenta>"]` con `mailbox_list`; `W_STORE_EXCLUDED` y `W_ACCOUNT_LABELS_UNAVAILABLE` del plugin entran por el sink una sola vez. |
| .05 | P | `config list --json` informa `driver` siempre cadena; `config remove` prefijado elimina el bloque. |
| .06 | N | Cuenta con `AccountRow.excluded_reason` no se declara con `config add` ⇒ `E_CONFIG_INVALID`. |
| .07 | P | El sink sanea el detalle (sin ANSI/controles, una línea) e ignora códigos que no cumplen `W_*`. |
| .08 | P | `init --yes --account "<driver>:<cuenta>"` descubre el plugin, escribe la clave prefijada, verifica y una re-ejecución da `No changes.`. |
| .09 | P | `init` omite la cuenta con `excluded_reason`, emite `W_STORE_EXCLUDED` una sola vez por el sink y no imprime el bloque «Excluded stores». |
| .10 | N | `doctor_checks()` fallido en `init` ⇒ `E_PERMISSION` sin escribir. |
| .11 | N | Plugin incompatible en `init` se reporta y se omite; sin plugins sanos aborta sin escribir. |
| .12 | P | `render_mailboxes_text` muestra cuentas/carpetas y nunca `excluded_stores`; solo excluidos ⇒ salida vacía. |
| .13 | P/N | `filter_mailboxes_payload` exige `<driver>:` (`E_USAGE` exit 2), rechaza prefijo inválido y resuelve plugins por etiqueta/UUID exacto (no prefijo de UUID). |
| .14 | N | Filtrado de un driver no abierto ⇒ `E_DRIVER_UNKNOWN`. |
| .15 | P | Firmas de `run_config`/`run_init` sin `mail_root`/`accounts_db`/`backend`; helpers nativos retirados; `config_cli` sin `sys.platform`/`platform_native_driver`/`get_backend`; `sys.platform` solo en `_run_environment_checks`. |

#### UT-CFG-13 — Validación y exclusión de `[runtime.telemetry]`

Requisitos: RF-119, RF-120, AC-192 · Archivo: `tests/test_telemetry.py`

**Tabla: Casos de UT-CFG-13**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Ausencia de `[runtime.telemetry]` ⇒ `TelemetryConfig(False, "jsonl", 10)` por defecto. |
| .02 | P | Valores válidos (`enabled`, `format = "jsonl"\|"csv"`, `max_size_mb` en `1..1024`) se parsean con defaults de claves ausentes. |
| .03 | N | Clave desconocida en `[runtime.telemetry]` o `telemetry` no tabla ⇒ `E_CONFIG_INVALID`. |
| .04 | N | `enabled` no booleano, `format` fuera de `jsonl`/`csv` y `max_size_mb` booleano, no entero, `0`, `1025` o decimal ⇒ `E_CONFIG_INVALID`. |
| .05 | P | `config list --json` mantiene 19 opciones sin telemetría; `config get/set runtime.telemetry.*` ⇒ `E_CONFIG_INVALID` (exit 2) sin escribir. |
| .06 | P | `render_config_toml` y `apply_config_change` preservan `[runtime.telemetry]` al cambiar otras secciones; una sección inválida no reescribe. |

#### UT-CLI-24 — Ayuda de `mailquery config`

Requisitos: RF-105, RF-111, AC-160, AC-177 · Archivo: `tests/test_config_cli.py`

**Tabla: Casos de UT-CLI-24**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `mailquery config --help` y `mailquery config <subcommand> --help` para `path`, `list`, `get`, `set`, `add` y `remove` terminan con exit `0`, sin ANSI y con `Options:`, `Examples:` y `Notes:`, líneas ≤ 100 y sin los términos prohibidos de D-08. Los ejemplos de `config --help` usan `commands.search.max_age`, `commands.url_display` y `runtime.logging.level`; `config set --help` usa `commands.mcp.max_bytes`. |


#### UT-CLI-25 — Asistente `mailquery init`

Requisitos: RF-106, RF-111, AC-156, AC-157, AC-158, AC-177 · Archivo: `tests/test_init_wizard.py`

**Tabla: Casos de UT-CLI-25**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Primera ejecución `init --yes --account`: comprobaciones de entorno, `config.toml` `0600` con solo `INBOX` (sin `mailbox_list`), verificación `doctor`, store de correo intacto, exit `0`. |
| .02 | P | `--dry-run` muestra el contenido completo propuesto y no escribe. |
| .03 | N | Sin TTY ni `--yes`/`--account`, `--yes` sin `--account`, sin cuentas o sin selección: `E_USAGE` (exit `2`). |
| .04 | N | Entorno no utilizable aborta sin crear `config.toml`; en interactivo permite reintento y continúa; verificación final reportada. |
| .05 | P | Re-ejecución: diff unificado al añadir cuenta o `No changes.`, preselecciona y preserva `mailbox_list`, las claves escalares de `[commands]`, las subtablas `[commands.*]` (incluida `[commands.mcp]`) y las subtablas `[runtime.*]` (incluida `[runtime.logging]`); sin `.bak-*` si no hay cambios. |
| .06 | P/N | `--advanced` actualiza `commands.search.max_age`, `commands.attachments.enabled` y `commands.url_display`, valida los valores y rechaza los inválidos; el resumen de cambios (`render_summary`) muestra esas rutas con puntos. |
| .07 | P | Re-ejecución con cambios crea respaldo `.bak-<ts>` `0600` y escribe atómicamente `0600`. |
| .08 | N | Plugin con `accounts()` fallido muestra su `hint`, no toca `<driver>.toml` y continúa con los drivers sanos; un plugin sano es declarable. |
| .09 | P | Cuenta sin `INBOX`: aviso con `mailquery mailboxes --text --account` y `mailquery config add`. |

#### UT-CLI-26 — Cierre y ayuda de `mailquery init`

Requisitos: RF-106, RF-111, AC-159, AC-160, AC-177 · Archivo: `tests/test_init_wizard.py`

**Tabla: Casos de UT-CLI-26**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Salida de cierre con hint de carpetas adicionales y bloques MCP (`mailquery mcp install` + su prompt inmediato) y skill (`mailquery skill install` + su prompt inmediato). |
| .02 | P | `mailquery init --help`: exit `0`, texto plano sin ANSI, secciones `Options:`, `Examples:` y `Notes:` (§12.7); la ayuda de `--advanced` nombra `commands.search.max_age`, `commands.attachments.enabled` y `commands.url_display`. |

#### UT-CLI-27 — Sin tope automático de `--max-bytes` en la CLI directa

Requisitos: RF-110, AC-175 · Archivo: `tests/test_mcp_max_bytes.py`

**Tabla: Casos de UT-CLI-27**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search`, `new` y `show` desde la CLI directa sin `--max-bytes` no aplican el tope automático de `40000`. |
