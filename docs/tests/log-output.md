# Log y salida

#### UT-LOG-01 — Rotación

Requisitos: RF-18 · Archivo: `tests/test_logging.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | B | Con `max_size_mb = 1`, al superar 1 MB ⇒ `mailquery.log.1`. |
| .02 | B | 7 rotaciones ⇒ solo `.1`–`.5`; el más antiguo se borra. |

#### UT-LOG-02 — Permisos del log

Requisitos: RNF-05 · Archivo: `tests/test_logging.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | POSIX: `mailquery.log` 0600. |
| .02 | P | POSIX: rotados 0600. |
| .03 | P | Una ejecución terminada no deja abierto el archivo de log (limpieza segura en Windows). |

#### UT-LOG-03 — Formato

Requisitos: RF-18, RNF-07 · Archivo: `tests/test_cli.py`, `tests/test_logging.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `YYYY-MM-DD HH:MM:SS,mmm LEVEL logger run=…`. |
| .02 | P | `event=start command=… drivers=<drivers declarados>`, sin `backend=`. |
| .03 | P | Línea del store con estrategia y versión. |
| .04 | P | `event=end` con `exit_code` y conteos. |

#### UT-LOG-04 — Contenido

Requisitos: RF-18, RNF-05 · Archivo: `tests/test_logging.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Error ⇒ `code` + mensaje. |
| .02 | N | Con `--log-level debug` y etiquetas no disponibles, un error cuyo mensaje contiene asunto, dirección, nombre de persona, carpeta, etiqueta de cuenta, ruta, término de búsqueda y uid, tras un `search --text` ⇒ ninguno de esos datos, ni uuids de cuenta, cuerpo ni `snippet`, aparece en el log. |
| .03 | P | Warnings ⇒ número y códigos `W_*`, sin el detalle. |
| .04 | N | Error que no es `E_INTERNAL` ⇒ sin traceback. |

#### UT-LOG-05 — Log en JSON

Requisitos: RF-88, RNF-05, AC-77 · Archivo: `tests/test_logging.py`, `tests/test_cli.py`

**Tabla: Casos de UT-LOG-05**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Sin la clave o con `false`, `search` escribe en `mailquery.log` con el formato de texto y no crea `mailquery.jsonl`; un `mailquery.jsonl` existente y sus rotados no cambian. |
| .02 | P | Con `true`, escribe solo en `mailquery.jsonl`; un `mailquery.log` existente no cambia. |
| .03 | P | Cada línea es un objeto con `ts` (ISO 8601 con milisegundos y desfase), `level`, `logger`, `run` y `fields`; `text` solo cuando el evento tiene texto sin forma `clave=valor`. |
| .04 | P | En `fields`, `exit_code` y `duration_ms` son números, `truncated` es booleano (también un valor `TRUE` o `False` en cualquier combinación de mayúsculas), un valor `-` es `null` y `checks` de `doctor` es texto (`3/5`). |
| .05 | P | `event=error` lleva su mensaje completo en `fields.message`, como texto también si es numérico, si parece un booleano (`true`) o si tiene espacios. |
| .06 | N | Con el escenario de UT-LOG-04.02, ninguna línea contiene asuntos, direcciones, uids ni rutas. |
| .07 | P | Un `E_INTERNAL` lleva su traceback en `traceback`. |
| .08 | B | Con `level = "warning"`, o con `--log-level warning`, no hay líneas `INFO` en `mailquery.jsonl`. |
| .09 | P | POSIX: `mailquery.jsonl` y sus rotados tienen permisos 0600. |
| .10 | B | Con `max_size_mb = 1`, `mailquery.jsonl` rota a `mailquery.jsonl.1` y se conservan 5 rotados; `mailquery.log` y sus rotados no cambian. |
| .11 | P | La misma ejecución en los dos formatos produce los mismos eventos, en el mismo orden y con los mismos campos. |
| .12 | N | El formato JSON solo se aplica al logger `mailquery` y sus hijos: un logger de otro nombre, como el de un plugin, no recibe el formateador JSON ni escribe en `mailquery.jsonl`. |

#### UT-LOG-06 — Ruta del log en los mensajes

Requisitos: RF-88, AC-75, AC-77 · Archivo: `tests/test_cli.py`, `tests/test_outlook.py`

**Tabla: Casos de UT-LOG-06**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | El `hint` de `E_INTERNAL` nombra `mailquery.jsonl` con `[runtime.logging].json = true` y `mailquery.log` sin ella. |
| .02 | P | Los `hint` de Outlook de un error COM interno y de un miembro bloqueado por el proxy de solo lectura nombran el archivo del formato activo. |
| .03 | P | La ayuda raíz nombra `mailquery.log` y `mailquery.jsonl`. |

#### UT-LOG-07 — Telemetría local de desarrollo (`queries.jsonl` / `queries.csv`)

Requisitos: RF-119, RF-120, RNF-24, AC-191…AC-196 · Archivo: `tests/test_telemetry.py`

**Tabla: Casos de UT-LOG-07**

| Caso | Tipo | Verifica |
|---|---|---|
| .01–.18 | P/N | JSONL: 11 claves exactas, `ts` ISO local con ms y desfase, `run_id` de logging, `version` y `source` (`mcp`/`cli` `MAILQUERY_CALLER`), `args`/`drivers`, tamaños UTF-8 exactos, `result` con `errors`/`warnings` estructurados y métricas de los 6 comandos; errores y warnings crudos deduplicados sin pérdida de plugins degradados; sin `ok`, `backend` ni `parsed_args`. |
| .20–.23 | P | CSV RFC 4180 con cabecera de 11 columnas, `args` con `shlex.join`, `drivers` por `,`, `result` JSON compacto en una columna, `\n` final, cabecera en nuevo/vacío/rotado y aislamiento entre formatos. |
| .30–.33 | P | Rotación al superar `max_size_mb * 1_048_576` (estrictamente mayor) con 5 respaldos `.1`..`.5`, sin rotar archivo vacío. |
| .40–.44 | N/P | Permisos `0600`/`0700`, `OSError` de escritura/rotación/tamaño/home ignorado y fallback de formato. |
| .50 | P | `enabled = false`: sin importar `mailquery.telemetry` en los 6 comandos (subproceso limpio), sin leer `MAILQUERY_CALLER` y sin crear `queries.*`. |
| .51 | P | JSONL e2e de los 6 comandos: 11 claves, `stdout` exacto, `drivers`, métricas, `warnings` crudos con 2+ plugins degradados. |
| .52 | P | Errores post-config (`E_TIME_OUT_OF_RANGE`, `E_INCLUDE_MAILBOX_DISABLED`, `E_LOCKED`, `E_INTERNAL`) y `E_PLUGIN_INCOMPATIBLE` agregado con 2 warnings crudos. |
| .53 | P | CSV e2e RFC 4180, `source: "mcp"` con `MAILQUERY_CALLER=mcp` sin duplicar y `MAILQUERY_CALLER=mcp` en el entorno hijo de `SubprocessToolRunner`. |
| .54 | P | Exclusiones (`config`, `skill`, `mcp install`, `init`, fallos pre-config, `mcp serve` padre y carga inválida) y ausencia de exposición en CLI, MCP, `SKILL.md`, `config.example.toml` y READMEs. |

#### UT-OUT-01 — JSON formateado

Requisitos: RF-16 · Archivo: `tests/test_output.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Texto no ASCII (`ñ`, `á`, emoji) ⇒ sin escapes `\u`. |

#### UT-OUT-02 — Fechas

Requisitos: RNF-08, PRD §11.3 · Archivo: `tests/test_output.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | B | Epoch 1 ⇒ ISO 8601 con el offset local. |
| .02 | B | Epoch 0 ⇒ `null`. |
| .03 | N | `None` ⇒ `null`. |
| .04 | N | `1e20` ⇒ `null` (no representable). |

#### UT-OUT-03 — Limpieza de contenido

Requisitos: RNF-09, RF-52 · Archivo: `tests/test_output.py`

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Caracteres de control en `snippet` ⇒ eliminados. |
| .02 | P | Secuencias ANSI en `body_text` de `show` ⇒ eliminadas. |

#### UT-SNI-01 — `--show-native-id` en `show`

Requisitos: RF-83, RF-73, AC-68, AC-70 · Archivo: `tests/test_show_native_id.py`

**Tabla: Casos de UT-SNI-01**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Con Apple Mail, `show <uid> --show-native-id` da la misma salida que sin la opción (salvo `generated_at`). |
| .02 | P | Con un plugin con `display_native_id`, `messages[].uid` es `<driver>:<forma nativa>`; las demás claves y valores, los textos de los warnings y `cached_path` son los mismos que sin la opción, y `cache.db` no cambia. |
| .03 | P | Con un plugin sin el gancho, la salida es la misma con la opción y sin ella. |
| .04 | N | Un plugin cuya forma nativa no cumple las reglas de un `<native_id>` ⇒ `E_PLUGIN_FAILED` (exit 3) y sin mensaje en la salida. |
| .05 | N | `search`, `new`, `attachment`, `mailboxes` y `doctor` con `--show-native-id` ⇒ `E_USAGE` (exit 2), sin crear el home. |
| .06 | N | Un `display_native_id` que supera el tope de 30 s (acortado en el test) ⇒ `E_CLIENT_TIMEOUT`. |
| .07 | P | `show --help` describe `--show-native-id` como opción de depuración. |
| .08 | B | Con `--fields subject`, el `uid` que siempre se entrega muestra la forma nativa. |

#### UT-SNI-02 — Uid de los warnings con `--show-native-id`

Requisitos: AC-91, RF-83 · Archivo: `tests/test_show_native_id.py`

**Tabla: Casos de UT-SNI-02**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Plugin con `display_native_id`: los warnings de cuerpo y de contenido de `show --show-native-id` nombran `<driver>:<forma nativa>`, el valor del campo `uid`; sin la opción, `<driver>:<native>`. |
| .02 | P | Apple Mail, sin el hook: los textos son los mismos con la opción y sin ella. |


#### UT-OUT-04 — Serialización JSON compacta

Requisitos: RF-16, RF-30, RF-93, AC-108 · Archivo: `tests/test_output.py`

**Tabla: Casos de UT-OUT-04**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `dumps_json(payload, compact=True)` emite una sola línea sin espacios después de `,` ni de `:`, conserva el orden de claves y no escapa los caracteres no ASCII (`ensure_ascii=False`); `write_json(..., compact=True)` termina en un único `\n`. |
| .02 | P | Sin `compact`, la salida conserva la indentación de 2 espacios y es semánticamente igual tras `json.loads`. |

#### UT-OUT-05 — `W_COSTLY_SCAN` y agrupación homogénea de warnings

Requisitos: RF-99, RF-100, AC-140, AC-142, AC-143 · Archivo: `tests/test_warnings.py`

**Tabla: Casos de UT-OUT-05**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `N == 1` conserva cada warning con su formato individual exacto. |
| .02 | P | `W_SENDER_AUTH_FAILED` con `N >= 2` ⇒ `W_SENDER_AUTH_FAILED (<N>): <uid1> (<r1>), <uid2> (<r2>)`. |
| .03 | P | `W_EXTERNAL_LINKS`, `W_SCRIPT_LINK`, `W_LONG_URL`, `W_NON_ASCII_DOMAIN` y `W_HIDDEN_CONTENT` con `N >= 2` ⇒ `W_CODE (<N>): <uid1> (<n1>), <uid2> (<n2>)`. |
| .04 | P | `W_REPLY_TO_MISMATCH`, `W_HTML_NO_TEXT` y `W_ATTACHMENTS_UNAVAILABLE` con `N >= 2` ⇒ `W_CODE (<N>): <uid1>, <uid2>`. |
| .05 | P | `W_BODY_UNREADABLE` con `N >= 2` en formas `... in <uid>` y `... for uid <uid> ...`, incluido S/MIME ⇒ `W_CODE (<N>): <uid1> (<motivo1>), <uid2> (<motivo2>)`. |
| .06 | P | Orden por primera aparición intercalando códigos agrupados y únicos; sin tope artificial de ítems (25 ítems listados completos). |
| .07 | P | Código desconocido repetido ⇒ `W_UNKNOWN (<N>): <detalle1>, <detalle2>`; respaldos `<detalle>`; `W_PLUGIN_UNAVAILABLE` como código genérico con respaldo al detalle; `warning_code()` reconoce formas individuales y agrupadas y se valida `W_[A-Z0-9_]{1,62}`. |
| .08 | P | `W_ATTACHMENT_ACTIVE_CONTENT` con `N >= 2` y `attachments` ⇒ `W_ATTACHMENT_ACTIVE_CONTENT (<N>): <sanitized_name_1> (<motivo_1>), ...`; una sola ocurrencia conserva el formato individual; respaldo `attachment <index>` si falta el índice. |
| .09 | P | Códigos de plugin repetidos de cualquier `W_*` se agrupan genéricamente por su detalle completo; `costly_scan_warning()` en bordes 149/150 y 2999/3000 y redondeo a 1 decimal; `assemble_search_warnings()` respeta el orden alcance → truncado → costoso → mensajes. |

#### UT-OUT-06 — Agrupación de warnings de punta a punta (CLI)

Requisitos: RF-99, RF-100, AC-142, AC-143, AC-144, AC-145 · Archivo: `tests/test_warnings_integration.py`

**Tabla: Casos de UT-OUT-06**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --fields all`: 3 `W_SENDER_AUTH_FAILED`, 2 `W_EXTERNAL_LINKS` y 1 `W_REPLY_TO_MISMATCH` se agrupan en orden de primera aparición; con `--limit` menor, las filas omitidas no suman a `<N>` ni aportan ítems. |
| .02 | P | `new --fields all`: `N >= 2` warnings de mensaje repetidos se agrupan; `W_FIRST_RUN` queda al final e incluye el/los drivers afectados por la ventana de lookback (`first run for <driver>`). |
| .03 | P | `show` con varios uid: `W_BODY_UNREADABLE` agrupa formas `for uid` y `in <uid>`; `N == 1` conserva el formato individual; al cortarse por 60.000 caracteres, el mensaje omitido no aparece en `warnings[]`. |
| .04 | P | `attachment --all`: `N >= 2` adjuntos con contenido activo ⇒ `W_ATTACHMENT_ACTIVE_CONTENT (<N>): <sanitized_name_1> (<motivo_1>), ...`. |
| .05 | P | `mailboxes` y `search` con `N >= 2` stores excluidos ⇒ `W_STORE_EXCLUDED (<N>): <detalle_1>, ...`, donde el detalle lo define el plugin que emite el warning de sesión (`outlook`: `<store> at <path> is excluded: <reason>` o `<store> is excluded: <reason>` sin ruta) y `warnings.py` agrupa por código; `W_NO_ACCOUNTS` precede al grupo cuando todo el alcance está excluido. |
| .06 | P | `search --text --max-bytes N` plano: los mensajes omitidos no suman a `<N>` ni aparecen en la lista; tamaño UTF-8 real ≤ `N`; `W_COSTLY_SCAN` se conserva. |
| .07 | P | `new --max-bytes N`: solo los entregados entran en el grupo; tamaño UTF-8 real ≤ `N`. |
| .08 | P | `show --max-bytes N`: solo los mensajes de `messages[]` entran en el grupo; tamaño UTF-8 real ≤ `N`. |
| .09 | P | `mailquery --compact` parsea la misma lista `warnings[]` que la CLI estándar con `W_COSTLY_SCAN` y warnings agrupados. |
| .10 | P | `search --text --group-by from --max-bytes N`: los grupos omitidos no suman a `<N>` ni aportan ítems; tamaño UTF-8 real ≤ `N`; `W_COSTLY_SCAN` se conserva. |

#### UT-OUT-07 — Primitivas de plataforma, errores planos y warnings extensibles

Requisitos: RF-112, RF-116, AC-179, AC-186, AC-187 · Archivo: `tests/test_platform_errors.py`

**Tabla: Casos de UT-OUT-07**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Sobre plano de 1 fallo con claves raíz `ok`, `command`, `code`, `errors` y `hint` (sin `error` ni `failures`); `hint` ausente, `None` o vacío ⇒ `null`; `message` y `hint` saneados y en una sola línea. |
| .02 | P | Gramática `core`/`driver`/`driver\|plugin_code`, descarte de `plugin_code` inválido y saneado en una sola línea. |
| .03 | P | `build_error_payload` de 1 y N fallos, deduplicación, lista vacía rechazada y `code` desconocido ⇒ `E_INTERNAL`. |
| .04 | P/N | `E_CLIENT_NOT_RUNNING` (exit 6), `E_CLIENT_BUSY` (exit 5), ausencia de `E_OUTLOOK_NOT_RUNNING`/`E_DB_BUSY`/`E_ACCOUNT_LABELS_UNAVAILABLE` y validación de `plugin_code` `[A-Z0-9_]{1,64}`. |
| .05 | P | `W_PLUGIN_UNAVAILABLE` con y sin `plugin_code` y saneado. |
| .06 | P | Agrupación genérica de códigos de plugin (`W_EMLX_*`, `W_ACCOUNT_LABELS_UNAVAILABLE`, `W_BODY_NOT_LOCAL`, `W_STORE_EXCLUDED`, `W_PLUGIN_UNAVAILABLE`) por detalle. |
| .07 | P/N | Validación `W_[A-Z0-9_]{1,62}`: `warning_code` e `is_valid_warning_code` aceptan el patrón y rechazan guion, minúsculas, longitud 63 o prefijo distinto. |
| .08 | P | `is_windows`, `supports_posix_permissions`, `path_limits` y respaldo `pathconf`. |
| .09 | P | Permisos privados `0600`/`0700` y `fchmod`. |
| .10 | P | Bloqueo `fcntl`/`msvcrt`. |
| .11 | P | Límite de `argv` Windows/POSIX y respaldo `ARG_MAX`. |
| .12 | P | Soporte ANSI en consola (no-Windows, Windows con entorno, VT simulado y respaldo). |
| .13 | P | Flags `subprocess` sin ventana y `stream_isatty`. |
| .14 | N | Ausencia de referencias a clientes en `_platform.py`, `errors.py` y `warnings.py` (`apple_mail`, `outlook`, `mailquery_plugins`, `W_EMLX`, `W_BODY_NOT_LOCAL`, `W_STORE_EXCLUDED`, `E_DB_BUSY`, `E_ACCOUNT_LABELS_UNAVAILABLE`). |
