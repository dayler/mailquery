---
aliases: ["Paginación stateless en search, límites, max-bytes en MCP y reorganización de config.toml"]
tags: [cambio]
---

# Paginación stateless en `search`, límites, `--max-bytes` en MCP y reorganización de `config.toml`

**Tipo:** cambio
**Base:** PRD 2.23
**Fecha:** 2026-12-08
**Aprobación:** Ariel Dayler Salazar Hinojosa, 2026-12-08
**Paquete:** 3.0.0 (mayor)

## Estado

conciliado (2026-12-09)

## Contexto

Los harness de agentes imponen topes estrictos de tamaño a las salidas de herramientas (en torno a 30–50 KB por llamada MCP o comando de shell). Hoy `--max-bytes` existe en `search`, `new` y `show`, pero no tiene valor por defecto en el servidor MCP (`mcp serve`), lo que permite que una respuesta válida de `mailquery` desborde el tope del harness y quede truncada en mitad del JSON o descartada por el propio harness.

Además, la paginación de `search` dependía de `--until <date_received>` en el `hint` cuando `--max-bytes` cortaba la respuesta, combinada con un retroceso de segundo (`_retreat_to_second`) que obligaba a desbordar el tope de bytes si el primer segundo de la página contenía muchos mensajes, y no existía una continuación fiable cuando el truncado venía de `--limit`, ni cuando varios mensajes compartían el mismo segundo `date_received` o tenían `date_received: null`. Al mismo tiempo, los límites de `search` (`200` resultados planos y `50` grupos en `--group-by`) resultan restrictivos para consultas solo de metadatos (cuando `new` ya admite `500`) y obligan a llamadas adicionales innecesarias.

Por último, añadir la nueva clave de configuración para el tope de bytes por defecto del servidor MCP (`commands.mcp.max_bytes`) evidenció que `~/.mailquery/config.toml` había crecido hasta siete tablas raíz planas (`[logging]`, `[search]`, `[new]`, `[attachments]`, `[content]`, `[lock]`, `[scope]`), y habría llegado a ocho con `[mcp]`. Aprovechando que `3.0.0` aún no se ha publicado, esta unidad de cambio consolida la configuración en tres raíces de dominio claras (`[scope]`, `[commands]` y `[runtime]`), introduce paginación stateless con `--cursor`/`next_cursor` en `search`, ajusta los límites de `search` y `--group-by`, activa el tope automático de bytes en `mcp serve` y actualiza toda la documentación, ayudas, servidor MCP, skill, versión pre-release alpha y catálogo de pruebas afectados.

## Requerimiento

Esta unidad de cambio integra cinco bloques coordinados de diseño:

### 1. Paginación stateless en `search` (`--cursor` / `next_cursor`)

- **Opciones CLI y parámetros MCP:**
  - `search` añade `--cursor TOKEN` (`string`, opcional) y `--raw-cursor` (`boolean`, opcional, solo depuración en CLI).
  - En el servidor MCP (`mcp serve`), la herramienta `search` expone `cursor` (`string`, opcional, derivado del parser) y **oculta** `raw_cursor` (junto con `--show-native-id`, `--text` de `mailboxes`, etc., RF-85).
  - `--cursor` y `--raw-cursor` son incompatibles con `--count` y con `--group-by`: combinar cualquiera de ellos con `--count` o `--group-by` devuelve `E_USAGE` (exit 2) en la validación previa, antes de abrir el store o leer el cliente (actualiza RF-71 y §12.12).
- **Campo `next_cursor` y `hint` en la salida JSON de `search` (plana):**
  - Cuando `truncated` es `true`, la respuesta plana de `search` incluye el campo `next_cursor` (`string`, después de `truncated` y antes de `hint`) con el token para pedir la página siguiente.
  - Cuando `truncated` es `false` (también con `count: 0`), la clave `next_cursor` **se omite** del objeto JSON (nunca `null` ni cadena vacía `""`).
  - Si una página posterior (con `--cursor`) devuelve `count: 0` (p. ej. porque los mensajes restantes se borraron o cambiaron de estado entre páginas), `truncated` es `false`, `next_cursor` se omite y `hint` es `null` (no se emite el `hint` de «no messages matched» de RF-76).
  - `search --count` y `search --group-by` nunca emiten `next_cursor`.
- **Unificación del truncado y retirada de `_retreat_to_second`:**
  - Tanto el truncado por `--limit` como el truncado por `--max-bytes` en `search` plano emiten `next_cursor`.
  - Se elimina el retroceso al segundo anterior (`_retreat_to_second`) y la excepción de desbordamiento del bloque del primer segundo (modifica RF-94, §12.5 y AC-111): `--max-bytes` corta siempre **fila a fila** en `search`, entregando siempre al menos 1 fila completa aunque supere `N` bytes (garantía de progreso mínimo de RF-94).
  - `hint` unificado cuando `search` plano devuelve `truncated: true`: texto corto que remite al campo `next_cursor` **sin duplicar el token** dentro de `hint`:
    - Si el corte fue por `--limit` (sin omisión por `--max-bytes`): `"pass --cursor with next_cursor to continue, or narrow the filters / raise --limit"`.
    - Si el corte fue por `--max-bytes`: `"pass --cursor with next_cursor to continue, or narrow the filters / raise --max-bytes"`.
  - `W_RESULTS_TRUNCATED` mantiene sus mensajes existentes (`<n> more messages match; refine the filters or raise --limit` o `<n> more message(s) omitted by --max-bytes`).
- **Formato del token de cursor:**
  - **Forma estándar (CLI y MCP):** prefijo `mqc1_` seguido de Base64url sin relleno `=` de un objeto JSON UTF-8 compacto (`separators=(",", ":")`, claves en orden fijo).
  - **Forma de depuración (`--raw-cursor`, solo CLI):** con `--raw-cursor`, `search` acepta en `--cursor` y emite en `next_cursor` ese mismo JSON compacto sin codificar, aplicando exactamente las mismas validaciones de esquema, versión, tipos y filtros. Sin `--raw-cursor`, `--cursor` exige estrictamente el prefijo `mqc1_` y codificación Base64url válida; un JSON crudo sin `--raw-cursor` falla con `E_USAGE` (exit 2).
  - **Campos del objeto JSON interno:**
    - `v` (`int`, no `bool`): versión del formato, actualmente `1`. Cualquier versión distinta o tipo no entero (incluidos booleanos) ⇒ `E_USAGE`.
    - `d` (`int | null`, no `bool`): `date_received` en segundos epoch Unix enteros del último mensaje entregado en la página anterior, o `null` si el último mensaje entregado no tiene fecha.
    - `seen` (`list[str]`): siempre presente (lista no vacía de 1 a `MAX_SEEN` `uid`s no vacíos): los últimos `uid`s entregados en el segundo `d` (o sin fecha si `d` es `null`), limitados a una constante fija no configurable **`MAX_SEEN = 5`**. Si dos páginas consecutivas terminan en el mismo `d`, `seen` acumula los `uid`s entregados en ese `d` conservando los últimos 5 (`[-5:]`); cuando `d` avanza a un segundo anterior (o de `int` a `null`), `seen` se reinicia con los `uid`s de ese nuevo `d` (limitados a `[-5:]`).
    - `q` (`str`): primeros 12 caracteres hexadecimales (minúsculas) del `SHA-256` del JSON canónico (`sort_keys=True, separators=(",", ":")`) de los filtros normalizados de la consulta: `subject` (términos efectivos con `_filter_terms`), `not_subject` (grupos efectivos con `_not_subject_groups`), `from`, `not_from`, `to`, `cc`, `text`, `text_any` (términos efectivos normalizados), `unread`, `flagged`, `has_attachments`, `include_mailboxes` (normalizados con `_parse_include_mailboxes`), más las cadenas literales `since` y `until` recibidas tras `.strip()` (o `null` si se omitieron). Excluye parámetros de presentación, tamaño de página o ejecución (`limit`, `max_bytes`, `fields`, `strip_links`, `keep_quoted`, `matches`, `log_level`, `compact`, `raw_cursor`). Si el `q` del cursor no coincide con el de la llamada actual ⇒ `E_USAGE` (exit 2) indicando que el cursor pertenece a otros filtros.
    - `s` (`int | null`, no `bool`): timestamp Unix entero truncado (`int(since)`) resuelto de `--since` en la página 1, o `null` únicamente cuando una invocación interna de `run_search` no recibe `since`. Desde la página 1, `effective_since` usa ya ese mismo entero truncado `int(since)` para evitar derivas de subsegundo entre la página 1 y las páginas siguientes. Ancla ventanas relativas como `--since 2w` para que el borde inferior no derive entre páginas aunque avance el reloj. Tanto el `--since` proporcionado por el usuario como `cursor.s` (cuando es entero) se validan contra `commands.search.max_age`, devolviendo `E_TIME_OUT_OF_RANGE` (exit 4) si alguno queda anterior a `now − max_age`.
  - Cualquier token mal formado (prefijo inválido, Base64url corrupto, JSON inválido, claves faltantes o desconocidas, tipos erróneos o booleanos en campos enteros, `seen` vacío o con más de `MAX_SEEN` elementos) ⇒ `E_USAGE` (exit 2) en la validación previa, antes de abrir el cliente.
- **Algoritmo de continuación (multi-driver, independiente del cliente, sin comparar ids nativos):**
  - El algoritmo no compara ni ordena identificadores nativos entre llamadas; se apoya únicamente en el orden total de `search` `(date_received DESC, driver ASC, native_order_key DESC)` dentro de la ejecución actual y en el corte por ancla sobre `seen`.
  - Consulta todos los drivers del alcance con `effective_since = cursor.s` y, cuando `cursor.d` es entero, `effective_until = min(filters.until, cursor.d + 1)` si se pasó `--until` o `effective_until = cursor.d + 1` si `filters.until is None`; cuando `cursor.d` es `null`, conserva `filters.until`.
  - Descarta los mensajes con `date_received > cursor.d` (si `cursor.d` es `null`, descarta todos los mensajes que tengan `date_received` no nulo).
  - Separa la partición `same_second` (mensajes con `date_received == cursor.d`, o con `date_received is None` cuando `cursor.d is None`) y aplica **corte por ancla siempre**:
    1. Si al menos un `uid` de `cursor.seen` aparece en `same_second`, identifica el índice `last_match_idx` de la última aparición de cualquiera de esos `uid`s en `same_second` y conserva únicamente `same_second[last_match_idx + 1:]` seguido de los mensajes estrictamente anteriores (`< d`). Esto garantiza progreso estricto e impide bucles infinitos.
    2. Si `same_second` está vacío (p. ej. el único mensaje en `d` se borró o dejó de cumplir `--unread`), continúa limpiamente con los mensajes estrictamente anteriores (`< d`) sin error.
    3. Si `same_second` **no está vacío** y **ningún** `uid` de `cursor.seen` está presente en `same_second`, falla siempre con `E_USAGE` (exit 2) indicando que la frontera de paginación cambió y que se reintente la búsqueda sin `--cursor`.
  - Sobre las filas restantes aplica `--limit` y `--max-bytes` normalmente.

### 2. Límites de `search` y `--group-by`

- **Límite máximo de `search --limit` (`SEARCH_MAX_LIMIT`, actualiza RF-14):**
  - **500** para búsquedas solo de metadatos (igualando `NEW_MAX_LIMIT = 500`), es decir, sin términos efectivos en `--text` ni `--text-any` (patrones vacíos o solo de caracteres invisibles tras `_filter_terms` no cuentan como escaneo de cuerpo) y sin `--fields` que incluya `snippet`, `body` o `all`.
  - **200** cuando hay escaneo o lectura de cuerpo (al menos un término efectivo en `--text` o `--text-any`, o `--fields` con `snippet`, `body` o `all`).
  - Superar el máximo efectivo devuelve `E_USAGE` (exit 2) en la validación previa, indicando el límite aplicable (`500` o `200`) en `message` y `hint`.
  - `commands.search.default_limit` mantiene su rango `1..200` y su valor por defecto `20`.
- **Límite máximo de grupos en `search --group-by` (`GROUP_MAX_GROUPS`, actualiza RF-70):**
  - Aumenta de `50` a **`100`** grupos máximos por respuesta (protegido por `--max-bytes` y, en MCP, por `commands.mcp.max_bytes`). El límite de mensajes por grupo (`GROUP_MAX_LIMIT`, `--limit 0..50`, default `5`) no cambia.

### 3. `--max-bytes` automático en MCP y optimización de corte

- **Valor por defecto en `mcp serve` (`commands.mcp.max_bytes`, actualiza RF-84, RF-86 y RF-94):**
  - Se introduce la propiedad configurable `commands.mcp.max_bytes` en `config.toml`, entero en el rango `4096..10000000`, con valor por defecto **`40000`** (~40 KB).
  - En `mcp serve`, cuando una llamada a `search` (sin `count: true`), `new` o `show` omite el parámetro `max_bytes`, el servidor inyecta automáticamente `--max-bytes=<valor efectivo>` en el proceso hijo (mismo patrón que la inyección automática de `--compact`, RF-93).
  - Cuando la herramienta es `search` con `count: true` y el cliente omite `max_bytes`, el servidor **no** inyecta `--max-bytes` automático (preservando la compatibilidad con RF-71); si el cliente pasa `max_bytes` explícitamente junto a `count: true`, el argumento se reenvía al proceso hijo para que devuelva `E_USAGE` según RF-71.
  - **Precedencia efectiva en MCP:** argumento `max_bytes` de la llamada MCP > `commands.mcp.max_bytes` en `config.toml` > default `40000`.
  - Si `config.toml` falta, es ilegible o tiene `commands.mcp.max_bytes` inválido al arrancar `mcp serve`, el servidor arranca igualmente con su valor por defecto (`40000`) y delega la validación estricta de `config.toml` al proceso hijo en cada llamada (consistente con RF-84 y RF-89). Para que los cambios en `config.toml` surtan efecto sin reiniciar el servidor (RF-86), el valor efectivo de `commands.mcp.max_bytes` se consulta al despachar cada `tools/call` con tolerancia a errores de lectura/validación para que el hijo reporte `E_CONFIG_INVALID`.
  - En la CLI directa, `--max-bytes` sigue sin valor por defecto automático (el usuario o el agente en shell lo pasan explícitamente cuando lo necesitan; `SKILL.md` recomienda `--max-bytes 32768` en llamadas CLI por shell).
- **Optimización algorítmica del corte por bytes (`_max_bytes_length`):**
  - Para evitar la discontinuidad de tamaño entre la respuesta completa (`truncated: false`, sin `next_cursor`/`hint`/`W_RESULTS_TRUNCATED`) y la respuesta truncada (`len(page) - 1`), el cálculo comprueba primero `candidate == len(page)` en `O(1)` (camino rápido: si cabe entera, no se trunca).
  - Si `len(page)` supera `max_bytes`, utiliza búsqueda binaria sobre `1..len(page) - 1` para elegir un prefijo que no supere `max_bytes` bytes UTF-8 (entregando siempre al menos 1 elemento aunque supere `max_bytes`), reduciendo serializaciones de `O(N)` a `O(log N)` para páginas de hasta 500 filas. No se exige identidad bit a bit con un escaneo lineal en el caso degenerado en que `next_cursor` encoge al cruzar un segundo con UIDs largos.

### 4. Reorganización de `config.toml` en 3 raíces de dominio, `mailquery config` e `init`

- **Esquema de 3 raíces en `~/.mailquery/config.toml` (actualiza §15, RF-105 y RF-106):**
  - `[scope."<driver>:<cuenta>"]`: `mailbox_list` (sin cambios en su estructura ni resolución de cuentas).
  - `[commands]`:
    - `url_display` (`string`, default `"neutralize"`, valores `"neutralize"`, `"keep"`, `"strip"` — compartido por `search`, `new` y `show`).
    - `[commands.search]`: `default_limit` (`20`, `1..200`), `max_scan` (`5000`, `100..50000`), `max_age` (`"1y"`, `"none"` o `1d..100y`), `allow_include_mailbox` (`false`, booleano).
    - `[commands.new]`: `default_limit` (`100`, `1..500`), `lookback` (`"10min"`, `1min..1d`).
    - `[commands.attachments]`: `enabled` (`true`), `max_file_size_mb` (`100`, `1..500`), `max_total_size_mb` (`200`, `1..1024`, `>= max_file_size_mb`), `max_count` (`50`, `1..500`), `timeout_seconds` (`60`, `10..600`).
    - `[commands.mcp]`: `max_bytes` (`40000`, `4096..10000000`).
  - `[runtime]`:
    - `[runtime.logging]`: `level` (`"info"`), `max_size_mb` (`10`, `1..1024`), `json` (`false`).
    - `[runtime.lock]`: `retries` (`5`, `0..10`), `initial_delay_ms` (`150`, `10..5000`), `backoff_factor` (`2.0`, `float`, `1..10`).
- **Corte limpio para 3.0.0:**
  - Las secciones heredadas de primer nivel (`[search]`, `[new]`, `[attachments]`, `[content]`, `[logging]`, `[lock]`) no se aceptan silenciosamente: fallan con `E_CONFIG_INVALID` (exit 2) con un `hint` explícito que indica la nueva sección o clave (p. ej. `[search] moved to [commands.search]`, `[content].url_display moved to [commands].url_display`, `[logging] moved to [runtime.logging]`, `[lock] moved to [runtime.lock]`).
  - La validación estricta de tablas desconocidas y claves desconocidas se mantiene en todos los niveles (`[commands]`, `[commands.*]`, `[runtime]`, `[runtime.*]`, `[scope.*]`).
- **`mailquery config` y `mailquery init`:**
  - `mailquery config list/get/set` opera sobre las 19 claves escalares del nuevo esquema usando claves con puntos: de 2 segmentos para `commands.url_display` y de 3 segmentos para las subtablas (`commands.search.max_age`, `commands.mcp.max_bytes`, `runtime.logging.level`, `runtime.lock.retries`, etc.).
  - `mailquery config get/set` con una clave heredada de 2 segmentos (p. ej. `search.max_age`, `content.url_display`, `logging.level`) devuelve `E_CONFIG_INVALID` (exit 2, consistente con `lookup_config_key`) con un `hint` que indica el nombre nuevo de la clave.
  - `mailquery init` lee, preserva y escribe el esquema de 3 raíces (serializando las claves escalares de `[commands]` antes de sus subtablas `[commands.*]`); con `--advanced` pregunta por `commands.search.max_age`, `commands.attachments.enabled` y `commands.url_display`.

### 5. Documentación, ayudas CLI, servidor MCP, `SKILL.md`, versión alpha y pruebas

- **Incremento de versión alpha (§22.3):** incrementar la pre-release alpha vigente en `mailquery.__version__` dentro de `src/mailquery/__init__.py` (fuente única de versión dinámica para `pyproject.toml`, `mailquery --version`, `doctor` y `serverInfo.version` del servidor MCP), sin repetir el número de pre-release en el PRD ni en los documentos consumidores.
- **`mailquery <cmd> --help`:** actualizar `search --help` (`--cursor`, `--raw-cursor`, nuevos límites `500`/`200`, `100` grupos, referencias `[commands.search].*`, `[commands].url_display`), `new --help` y `show --help` (`[commands.new].*`, `[commands].url_display`), `attachment --help` (`[commands.attachments].*`), `config --help` (ejemplos con 3 raíces y `commands.mcp.max_bytes`), `init --help` (`--advanced` con las claves nuevas), `mcp --help` / `mcp serve --help` (documentando `commands.mcp.max_bytes = 40000` automático y exclusión de `raw_cursor`) y la ayuda raíz (`[runtime.logging]`, `[runtime.lock]`).
- **Servidor MCP (`SERVER_INSTRUCTIONS` y esquema):** actualizar `SERVER_INSTRUCTIONS` para indicar la paginación mediante `cursor` con `next_cursor`, documentar el tope automático de `max_bytes` (`40000` por defecto, configurable en `commands.mcp.max_bytes`, no aplicado a `search --count`), restringir el uso de `count` a escaneos costosos de cuerpo y ocultar `raw_cursor` del esquema de `search`.
- **`skills/mailquery/SKILL.md` (y copia embebida `src/mailquery/data/SKILL.md`):** documentar `--cursor` / `next_cursor`, los límites `500`/`200` y `100` grupos, el tope automático `40000` en MCP y la guía explícita de usar `--max-bytes 32768` en invocaciones CLI por shell, además de actualizar todas las referencias a claves de `config.toml`.
- **`docs/config.example.toml` (y copia embebida), `README.md`, `README.es.md`, `docs/INTERFACES.md`, `docs/recipes/`, `docs/security/threat-model.md`:** actualizar todas las referencias al nuevo esquema de 3 raíces, `commands.mcp.max_bytes`, `--cursor`/`next_cursor` y los nuevos límites.
- **Catálogo de pruebas (`docs/tests/`) y suite automatizada (`tests/`):** actualizar todos los TCs afectados (p. ej. `AC-110`/`AC-111`, `50` → `100` grupos, límite `200` → `500`/`200`, esquema `config.toml` y `mailquery config`/`init`, `mcp serve`) y añadir los 10 escenarios nuevos de paginación con `--cursor` más los escenarios de `commands.mcp.max_bytes` (incluido `search --count` en MCP), límites `500`/`200`/`100` y migración de `config.toml`.

### Requerimientos

**RF-108. Paginación stateless con `--cursor` y `next_cursor` en `search`.** Prioridad S.

**Como** harness de agentes que consulta búsquedas largas o acotadas por bytes, **quiero** recibir un token `next_cursor` en toda respuesta truncada de `search` y pasarlo en `--cursor` (`cursor` en MCP) en la llamada siguiente, **para** recorrer todas las páginas de forma fiable sin duplicados ni omisiones, sin depender de `--until` ni de comparaciones de ids nativos.

Condiciones:

- **Opciones CLI y MCP.** `search` acepta `--cursor TOKEN` (MCP: `cursor`, `string`) y `--raw-cursor` (`boolean`, solo CLI, oculto en el esquema MCP). Combinar `--cursor` o `--raw-cursor` con `--count` o `--group-by` ⇒ `E_USAGE` (exit 2) en la validación previa.
- **Salida `next_cursor` y `hint`.** Cuando `search` plano devuelve `truncated: true` (por `--limit` o por `--max-bytes`), incluye `next_cursor` (`string`) y un `hint` corto que remite a `next_cursor` sin duplicar el token. Cuando `truncated: false`, `next_cursor` se omite; en una página posterior con `--cursor` y `count: 0`, `hint` es `null`.
- **Corte fila a fila.** `--max-bytes` en `search` plano corta siempre fila a fila (al menos 1 fila completa aunque supere `N`), retirando el retroceso al segundo anterior (`_retreat_to_second`) y el desbordamiento del primer segundo.
- **Formato del token.** Por defecto `mqc1_<base64url sin '='>` de JSON UTF-8 compacto con `v` (`1`, `int` no `bool`), `d` (`int | null`, no `bool`), `seen` (1..5 `uid`s no vacíos, constante fija `MAX_SEEN = 5`), `q` (12 hex de SHA-256 de filtros normalizados + `since`/`until` literales tras `.strip()`, excluyendo presentación/página) y `s` (`int | null`, no `bool`, `int(since)` de la página 1). `--raw-cursor` acepta y emite el JSON compacto sin codificar con idéntica validación; sin `--raw-cursor`, `--cursor` rechaza JSON crudo con `E_USAGE`.
- **Algoritmo multi-driver.** Consulta con `effective_since = cursor.s` (página 1 usa ya `int(since)`) y `effective_until = min(filters.until, cursor.d + 1)` (o `cursor.d + 1` si `filters.until is None`) cuando `d` es entero; descarta `> d`; sobre `same_second` aplica corte por ancla siempre (`last_match_idx + 1:` si hay coincidencia en `seen`; continúa con `< d` si `same_second` está vacío; `E_USAGE` si `same_second` no está vacío y ningún `uid` de `seen` aparece).
- **Validación y `max_age`.** Token mal formado, versión distinta de `1`, `q` distinto o frontera perdida en `same_second` no vacío ⇒ `E_USAGE` (exit 2). Tanto `--since` como `cursor.s` (cuando es entero) se validan contra `commands.search.max_age` (`E_TIME_OUT_OF_RANGE`, exit 4).
- **Paridad.** Idéntico en macOS (Apple Mail), Windows (Outlook clásico) y plugins externos sin cambios en `plugin_api`.

Se comprueba con AC-166, AC-167, AC-168, AC-169, AC-170, AC-171 y AC-172.

**RF-109. Límites diferenciados en `search` (`500`/`200`) y tope de `100` grupos en `--group-by`.** Prioridad S.

**Como** harness de agentes, **quiero** pedir hasta `500` filas en búsquedas solo de metadatos de `search` (manteniendo `200` cuando se escanea o lee el cuerpo) y hasta `100` grupos en `search --group-by`, **para** obtener vistas panorámicas en menos llamadas sin abrir cuerpos masivos.

Condiciones:

- **Límite de metadatos.** En `search` plano sin términos efectivos en `--text` ni `--text-any` y sin `--fields` que incluya `snippet`, `body` o `all`, `--limit` acepta `1..500`.
- **Límite de cuerpo.** Con al menos un término efectivo en `--text` o `--text-any`, o `--fields` con `snippet`, `body` o `all`, `--limit` acepta `1..200`.
- **Validación previa.** Un `--limit` fuera del rango efectivo ⇒ `E_USAGE` (exit 2) en la validación previa, indicando el máximo efectivo (`500` o `200`) en `message` y `hint`.
- **Default configurable.** `commands.search.default_limit` conserva el rango `1..200` y el valor por defecto `20`.
- **Grupos máximos.** `search --group-by` admite hasta `100` grupos por respuesta (`GROUP_MAX_GROUPS = 100`, antes `50`), manteniendo `--limit` por grupo en `0..50` (`GROUP_MAX_LIMIT = 50`, default `5`).

Se comprueba con AC-173 y AC-174.

**RF-110. Tope automático de bytes por defecto en el servidor MCP (`commands.mcp.max_bytes`) y corte por búsqueda binaria.** Prioridad S.

**Como** usuario y harness de agentes que usan `mailquery mcp serve`, **quiero** que el servidor MCP aplique automáticamente un tope de bytes seguro por defecto (`40000`, configurable en `commands.mcp.max_bytes`) a `search`, `new` y `show` cuando la llamada omite `max_bytes`, **para** impedir respuestas que rompan los límites de salida de herramientas del harness.

Condiciones:

- **Clave configurable.** `commands.mcp.max_bytes` es opcional en `config.toml`, entero en `4096..10000000`, default `40000`; un tipo o rango inválido ⇒ `E_CONFIG_INVALID` (exit 2).
- **Inyección automática en MCP.** Si `tools/call` para `search` (sin `count: true`), `new` o `show` omite `max_bytes`, `mcp serve` inyecta `--max-bytes=<efectivo>` al proceso hijo, con precedencia: argumento `max_bytes` > `commands.mcp.max_bytes` > `40000`. Con `search` y `count: true`, si se omite `max_bytes` no se inyecta; si se pasa explícitamente, se reenvía para conservar `E_USAGE` (RF-71).
- **Arranque y recarga.** `mcp serve` sigue arrancando aunque `config.toml` falte o tenga `commands.mcp.max_bytes` inválido (RF-84), y refleja cambios de `config.toml` desde la llamada siguiente sin reiniciarse (RF-86).
- **CLI directa.** En CLI directa, `--max-bytes` mantiene la ausencia de valor por defecto automático.
- **Corte por búsqueda binaria.** El cálculo de prefijo para `--max-bytes` en `search` comprueba primero `len(page)` en `O(1)` y, si excede `max_bytes`, busca por búsqueda binaria en `1..len(page) - 1` garantizando un resultado `<= max_bytes` (mínimo 1 elemento).

Se comprueba con AC-175.

**RF-111. Reorganización de `config.toml` en tres raíces de dominio (`[scope]`, `[commands]`, `[runtime]`).** Prioridad S.

**Como** operador de `mailquery`, **quiero** una estructura de `config.toml` agrupada en tres dominios claros (`scope`, `commands`, `runtime`) y gestionable por completo desde `mailquery config` e `init`, **para** evitar la proliferación de tablas raíz y mantener una configuración coherente al añadir nuevas propiedades por comando.

Condiciones:

- **Tres raíces.** Las únicas tablas raíz válidas en `~/.mailquery/config.toml` son `[scope]`, `[commands]` y `[runtime]`.
- **Mapeo exacto.** `[commands]` contiene `url_display` y las subtablas `[commands.search]`, `[commands.new]`, `[commands.attachments]`, `[commands.mcp]`; `[runtime]` contiene `[runtime.logging]` y `[runtime.lock]`; `[scope."<driver>:<cuenta>"]` mantiene `mailbox_list`.
- **Rechazo de secciones heredadas.** Cualquier sección raíz heredada (`[search]`, `[new]`, `[attachments]`, `[content]`, `[logging]`, `[lock]`) ⇒ `E_CONFIG_INVALID` (exit 2) con `hint` señalando la nueva ruta de sección o clave.
- **Gestión por `mailquery config`.** `mailquery config list/get/set` expone y valida las 19 claves escalares con sus rutas con puntos (`commands.url_display`, `commands.search.*`, `commands.new.*`, `commands.attachments.*`, `commands.mcp.max_bytes`, `runtime.logging.*`, `runtime.lock.*`), y rechaza claves heredadas con `E_CONFIG_INVALID` (exit 2) y `hint` de migración.
- **Asistente `mailquery init`.** `mailquery init` lee, preserva y escribe este esquema (incluyendo `--advanced` sobre `commands.search.max_age`, `commands.attachments.enabled` y `commands.url_display`).
- **Consistencia documental y versión.** Todas las ayudas `--help`, errores, `hint`, `doctor`, `README.md`, `README.es.md`, `config.example.toml`, `SKILL.md` y `SERVER_INSTRUCTIONS` usan exclusivamente las rutas nuevas, y `mailquery.__version__` en `src/mailquery/__init__.py` se incrementa a la siguiente pre-release alpha (§22.3).

Se comprueba con AC-176, AC-177 y AC-178.

### Decisiones de arquitectura

**ADR-57. Paginación stateless por corte de ancla con `MAX_SEEN = 5` sin comparar ids nativos.** En lugar de un cursor keyset basado en comparaciones `<`/`>` sobre `native_order_key` (que depende de la ordenación interna e inmutabilidad de los ids de cada cliente de correo) o de un cursor comprimido con `zlib` y listas grandes de `seen`, `search` emite un token opaco `mqc1_<base64url>` con `v`, `d`, `seen` (máximo 5 `uid`s), `q` y `s`. Al continuar, aplica siempre corte por ancla sobre `same_second` (`last_match_idx + 1:`), permite continuar limpiamente cuando `same_second` queda vacío y falla con `E_USAGE` si `same_second` no está vacío pero ningún ancla sobrevive, garantizando progreso estricto y cero duplicados silenciosos en todos los drivers sin modificar `plugin_api`.

**ADR-58. Consolidación de `config.toml` en 3 raíces (`[scope]`, `[commands]`, `[runtime]`) y tope automático `commands.mcp.max_bytes = 40000` en `mcp serve`.** En lugar de añadir una octava tabla raíz (`[mcp]`) o imponer un `--max-bytes` por defecto en la CLI directa que sorprendería a scripts, se reorganiza `config.toml` en tres dominios aprovechando que `3.0.0` no se ha publicado (con corte limpio y `E_CONFIG_INVALID` + `hint` de migración para secciones heredadas) y se activa el tope de `40000` bytes por defecto exclusivamente en `mcp serve` (salvo `search --count`), con guía explícita de `--max-bytes 32768` en `SKILL.md` para CLI por shell.

## Criterios de aceptación

**AC-166.** En macOS y Windows, `search` plano truncado por `--limit` o por `--max-bytes` incluye `next_cursor` (formato `mqc1_<base64url>` sin `=`) y un `hint` que remite a `next_cursor` sin duplicar el token; cuando `truncated` es `false` (también con `count: 0`), `next_cursor` se omite del JSON. Si una página posterior con `--cursor` devuelve `count: 0`, `hint` es `null`. `search --count` y `search --group-by` nunca incluyen `next_cursor`.

**AC-167.** En `search --max-bytes N` sin `--group-by`, el corte es siempre fila a fila (sin retroceso al segundo anterior) y la respuesta escrita en `stdout` (incluido el LF final; en MCP `content[0].text` sin LF ocupa `≤ N − 1`) nunca supera `N` bytes UTF-8, salvo cuando la primera fila por sí sola ya supera `N` (en cuyo caso se entrega exactamente esa 1 fila completa). Cuando la página completa cabe en `N` bytes (`truncated: false`), se entrega íntegra sin truncar.

**AC-168.** Ráfaga en el mismo segundo mayor que `MAX_SEEN = 5`: con 12 mensajes que comparten el mismo `date_received` al segundo y `--limit 3`, recorrer las 4 páginas encadenando `--cursor` con `next_cursor` mantiene `len(seen) <= 5` en todos los tokens, entrega los 12 mensajes sin duplicados ni omisiones y termina con `truncated: false` y sin `next_cursor`.

**AC-169.** Pérdida parcial de ancla y `same_second` vacío: (a) si entre dos páginas se elimina el último mensaje entregado (`seen[-1]`) pero permanece `seen[-2]` en el mismo segundo `d`, la página siguiente recupera el corte desde `seen[-2]` y continúa sin error ni duplicados; (b) si `same_second` queda vacío (p. ej. el único mensaje en `d` se borró o dejó de cumplir `--unread`), la página siguiente continúa limpiamente en `< d` sin error.

**AC-170.** Pérdida total de ancla con `same_second` no vacío: si `same_second` contiene al menos un mensaje pero ninguno de los `uid`s de `cursor.seen` está presente en `same_second`, `search --cursor` devuelve siempre `E_USAGE` (exit 2) indicando que la frontera cambió y que se reintente sin `--cursor`.

**AC-171.** Ráfaga sin fecha (`date_received: null`) mayor que `MAX_SEEN = 5` (en plugins o backends de prueba que emiten filas sin fecha), empate multi-driver en el mismo segundo y paginación combinada con `--max-bytes`: (a) más de 5 mensajes con `date_received: null` paginan en múltiples páginas sin duplicados ni omisiones; (b) varios mensajes de distintos drivers en el mismo segundo `d` se paginan respetando el orden total sin pérdida ni repetición; (c) combinar `--max-bytes` con `--cursor` recorre múltiples páginas hasta agotar resultados sin duplicados ni omisiones.

**AC-172.** Validación de `--cursor`, anclaje de `--since` relativo y `--raw-cursor`: (a) un token mal formado, con versión distinta de `1`, booleanos en campos enteros (`v`, `d`, `s`), JSON crudo sin `--raw-cursor`, `--cursor` o `--raw-cursor` combinado con `--count` o `--group-by`, o un `q` que no coincide con los filtros actuales devuelve `E_USAGE` (exit 2); (b) un `--since` relativo (p. ej. `2w`) queda anclado mediante `s` (entero truncado desde la página 1) aunque el reloj avance antes de pedir la página 2, y tanto `--since` como `cursor.s` se validan contra `commands.search.max_age` (`E_TIME_OUT_OF_RANGE`, exit 4); (c) en CLI, `--raw-cursor` emite y acepta el JSON compacto sin codificar con idéntica validación, y en `tools/list` de `mcp serve` la herramienta `search` expone `cursor` y no expone `raw_cursor`.

**AC-173.** En `search` plano solo de metadatos (sin términos efectivos en `--text` ni `--text-any` y sin `--fields` con `snippet`/`body`/`all`), `--limit` acepta hasta `500` y rechaza `501` con `E_USAGE` (exit 2) en la validación previa; cuando hay al menos un término efectivo en `--text` o `--text-any`, o `--fields` con `snippet`/`body`/`all`, `--limit` acepta hasta `200` y rechaza `201` con `E_USAGE` (exit 2). `commands.search.default_limit` sigue acotado a `1..200` (default `20`).

**AC-174.** `search --group-by` devuelve hasta `100` grupos por respuesta (`GROUP_MAX_GROUPS = 100`); con `101` grupos, entrega los `100` primeros, marca `truncated: true`, emite `W_RESULTS_TRUNCATED: 1 more group(s); refine the filters` y mantiene el corte por grupo completo cuando se combina con `--max-bytes`, conservando `--limit` por grupo en `0..50`.

**AC-175.** `commands.mcp.max_bytes` en `config.toml` tiene valor por defecto `40000`, acepta enteros en `4096..10000000` y rechaza otros tipos o rangos con `E_CONFIG_INVALID` (exit 2). En `mcp serve`, una llamada a `search` (sin `count: true`), `new` o `show` que omite `max_bytes` aplica `commands.mcp.max_bytes` (o `40000` si no está configurado); una llamada a `search` con `count: true` sin `max_bytes` funciona con éxito sin inyección automática (y con `max_bytes` explícito devuelve `E_USAGE`); un `max_bytes` explícito prevalece sobre `commands.mcp.max_bytes`; un cambio en `config.toml` aplica desde la llamada siguiente sin reiniciar `mcp serve`; en la CLI directa `--max-bytes` no tiene valor por defecto automático.

**AC-176.** `~/.mailquery/config.toml` acepta únicamente las 3 tablas raíz `[scope]`, `[commands]` (`url_display`, `[commands.search]`, `[commands.new]`, `[commands.attachments]`, `[commands.mcp]`) y `[runtime]` (`[runtime.logging]`, `[runtime.lock]`). Cualquier sección heredada de primer nivel (`[search]`, `[new]`, `[attachments]`, `[content]`, `[logging]`, `[lock]`) falla con `E_CONFIG_INVALID` (exit 2) y un `hint` que indica la nueva ubicación.

**AC-177.** `mailquery config list/get/set` gestiona las 19 claves escalares con sus rutas nuevas (incluidas `commands.mcp.max_bytes` y `commands.url_display`), rechaza claves heredadas (p. ej. `search.max_age`, `content.url_display`) con `E_CONFIG_INVALID` (exit 2) y `hint` de migración, y `mailquery init` (incluido `--advanced`) lee, preserva y escribe el esquema de 3 raíces.

**AC-178.** Todas las ayudas `--help`, `SERVER_INSTRUCTIONS` y esquema de `mcp serve`, `skills/mailquery/SKILL.md` (y copia embebida), `docs/config.example.toml` (y copia embebida), `README.md`, `README.es.md`, `docs/INTERFACES.md`, `docs/recipes/`, `docs/security/threat-model.md`, el catálogo `docs/tests/` (incluidos los TCs existentes afectados y los 10 escenarios nuevos de paginación) y la suite `tests/` quedan actualizados y en verde. `mailquery.__version__` en `src/mailquery/__init__.py` refleja el incremento de la pre-release alpha vigente, visible en `mailquery --version`, `doctor` y `serverInfo.version` de `mcp serve`, sin repetir el número de pre-release en el PRD ni en la documentación (§22.3).

- Los 10 escenarios de paginación stateless con `--cursor` tienen TCs dedicados en `docs/tests/search.md` y pruebas automatizadas en `tests/`.
- Los TCs afectados por la retirada de `_retreat_to_second` (AC-110/AC-111), el límite `500`/`200` de `search`, el tope de `100` grupos, `search --count` en MCP y la reorganización de `config.toml` quedan actualizados en `docs/tests/` y `tests/`.

## IDs

- Crea: RF-108, RF-109, RF-110, RF-111, ADR-57, ADR-58, AC-166, AC-167, AC-168, AC-169, AC-170, AC-171, AC-172, AC-173, AC-174, AC-175, AC-176, AC-177, AC-178
- Elimina: —

## Dependencias

Ninguna

## Decisiones

- **¿Cómo debe paginar `search` sin depender de ids nativos ni compresión?** (2026-12-08) Se adopta un cursor stateless opaco `mqc1_<base64url>` con corte por ancla siempre en `same_second`, `seen` acotado a `MAX_SEEN = 5` (no configurable) y `E_USAGE` si `same_second` no está vacío pero ningún ancla sobrevive; se descarta comparar `native_order_key` entre llamadas y se descarta `zlib`.
- **¿Se mantiene `_retreat_to_second` en `search --max-bytes`?** (2026-12-08) Se retira `_retreat_to_second` y el desbordamiento del bloque del primer segundo; el corte en `search --max-bytes` pasa a ser siempre fila a fila (mínimo 1 fila) con continuación vía `next_cursor`.
- **¿Debe incluirse `next_cursor` cuando `truncated: false` o repetirse dentro de `hint`?** (2026-12-08) `next_cursor` se omite cuando `truncated: false` y nunca se duplica dentro de `hint`.
- **¿Cuáles son los nuevos topes de `search` y `--group-by`?** (2026-12-08) `500` filas en búsquedas solo de metadatos, `200` filas cuando se escanea o lee el cuerpo, y `100` grupos máximos (`GROUP_MAX_GROUPS = 100`) en `--group-by`.
- **¿Dónde aplica el valor por defecto de `--max-bytes` y cómo se configura?** (2026-12-08) Aplica automáticamente solo en `mcp serve` (salvo `search --count`) mediante `[commands.mcp].max_bytes = 40000` (configurable en `config.toml` y `mailquery config`); la CLI directa mantiene ausencia de default y `SKILL.md` recomienda `--max-bytes 32768` en invocaciones por shell.
- **¿Cómo se organiza `config.toml` en `3.0.0` para evitar proliferación de tablas raíz?** (2026-12-08) Se consolida en 3 raíces de dominio (`[scope]`, `[commands]` con `url_display` y subtablas por comando, y `[runtime]` con `logging` y `lock`) con corte limpio: las secciones heredadas fallan con `E_CONFIG_INVALID` y `hint` de migración.

## Glosario

- **Cursor opaco (`next_cursor` / `--cursor`):** token stateless `mqc1_<base64url>` emitido por `search` cuando `truncated: true` que codifica la frontera de paginación (`v`, `d`, `seen`, `q`, `s`) para continuar en una llamada posterior sin mantener estado en disco.
- **Corte por ancla (`same_second` / `seen`):** mecanismo de paginación que recorta la partición del mismo segundo `d` después de la última aparición de cualquiera de los últimos `MAX_SEEN = 5` `uid`s entregados, sin comparar identificadores nativos.

## Conciliación con el PRD

**Tabla: Conciliación con el PRD**

| ID | Contrato | Archivo | Ancla | Qué cambia | Estado |
|---|---|---|---|---|---|
| RC-01 | Resumen de capacidades y rutas de configuración | `01-resumen.md` | `9. **Tope de bytes por respuesta:**` | Añadir paginación stateless con `--cursor`/`next_cursor`, default `commands.mcp.max_bytes` en `mcp serve`, límites `500`/`200`/`100` y rutas `[commands.*]` / `[runtime.*]` (RF-108–RF-111). | conciliado |
| RC-02 | Objetivos con rutas de configuración | `03-objetivos.md` | O22 | Actualizar `[attachments].timeout_seconds` a `[commands.attachments].timeout_seconds` (RF-111). | conciliado |
| RC-03 | Requisitos funcionales existentes afectados y nuevos requisitos | `06-requisitos-funcionales.md` | RF-11; RF-14; RF-15; RF-18; RF-40; RF-47; RF-48; RF-49; RF-54; RF-63; RF-70; RF-71; RF-75; RF-76; RF-84; RF-85; RF-86; RF-87; RF-88; RF-89; RF-94; RF-95; RF-96; RF-97; RF-98; RF-101; RF-105; RF-106; RF-107; después de RF-107 | Actualizar límites `500`/`200` y `next_cursor` en RF-14, `100` grupos en RF-70, incompatibilidad `--count`+`--cursor`/`--raw-cursor` en RF-71, `commands.mcp.max_bytes` (excluyendo `search --count`) y ocultación de `raw_cursor` en RF-84–RF-87, retirada de retroceso por segundo en RF-94, y rutas `[commands.*]`/`[runtime.*]` en todos los RF citados; añadir RF-108, RF-109, RF-110 y RF-111. | conciliado |
| RC-04 | Requisitos no funcionales con rutas de configuración | `07-requisitos-no-funcionales.md` | `## 7. Requisitos no funcionales` | Actualizar referencias de secciones heredadas de `config.toml` a `[commands.*]` / `[runtime.*]` (RF-111). | conciliado |
| RC-05 | Decisiones de arquitectura | `08-adr.md` | después de ADR-56 | Añadir ADR-57 (paginación stateless por corte de ancla) y ADR-58 (reorganización en 3 raíces y `commands.mcp.max_bytes = 40000`), y actualizar rutas heredadas en ADRs vigentes. | conciliado |
| RC-06 | Arquitectura con rutas de configuración | `09-arquitectura.md` | `## 9. Arquitectura` | Actualizar menciones de secciones heredadas de `config.toml` a `[commands.*]` / `[runtime.*]` (RF-111). | conciliado |
| RC-07 | Carpetas y caché con rutas de configuración | `10-carpetas-y-cache.md` | `## 10. Estructura de carpetas` | Actualizar menciones de `[attachments]` / `[logging]` a `[commands.attachments]` / `[runtime.logging]` (RF-111). | conciliado |
| RC-08 | Opciones y límites de `search` | `12.02-search.md` | `### 12.2` | Añadir filas `--cursor TOKEN` y `--raw-cursor`; actualizar límites (`500`/`200`, `100` grupos) y rutas `[commands.search].*` y `[commands].url_display` (RF-108, RF-109, RF-111). | conciliado |
| RC-09 | Opciones y rutas de configuración en `new` | `12.03-new.md` | `### 12.3` | Actualizar rutas a `[commands.new].*`, `[commands].url_display` y anotar `commands.mcp.max_bytes` en MCP (RF-110, RF-111). | conciliado |
| RC-10 | Opciones y rutas de configuración en `show` | `12.04-show.md` | `### 12.4` | Actualizar ruta a `[commands].url_display` y anotar `commands.mcp.max_bytes` en MCP (RF-110, RF-111). | conciliado |
| RC-11 | Contrato JSON de `search` | `12.05-1-contrato-json.md` | `### 12.5 Contrato de salida (JSON)` | Documentar `next_cursor` (omitido si `truncated: false`), `hint` unificado sin `--until`, y `hint: null` en página vacía con `--cursor` (RF-108). | conciliado |
| RC-12 | Ejemplos de contenido con rutas de configuración | `12.05-3-ejemplos-contenido-salida.md` | `#### Ejemplos de contenido no confiable y de salida a medida` | Actualizar referencias a `[content].url_display` por `[commands].url_display` (RF-111). | conciliado |
| RC-13 | Ejemplo de `--max-bytes` en `search` | `12.05-5-ejemplos-tope-bytes.md` | `#### Ejemplo de tope de bytes por respuesta` | Sustituir `hint` con `--until` por `next_cursor` y `hint` unificado; retirar explicación de retroceso por segundo y bloque del primer segundo; describir corte fila a fila (RF-108, RF-110). | conciliado |
| RC-14 | Diccionario de errores | `12.06-errores.md` | `### 12.6 Códigos de salida y diccionario de errores` | Documentar `E_USAGE` de `--cursor`/`--raw-cursor`, `E_TIME_OUT_OF_RANGE` para `cursor.s`, `E_CONFIG_INVALID` para secciones y claves heredadas, y actualizar todas las rutas de `config.toml` (RF-108, RF-111). | conciliado |
| RC-15 | Ayuda CLI raíz y subcomandos | `12.07-ayuda.md` | `### 12.7 Ayuda` | Actualizar rutas `[runtime.logging]` y `[runtime.lock]` en ayuda raíz y comandos base (RF-111). | conciliado |
| RC-16 | Ayuda CLI de `search`, `mcp`, `init` y `config` | `12.07-2-ayuda.md` | `Cada subcomando añade sus secciones`; `usage: mailquery mcp [-h]` | Reflejar `--cursor`, `--raw-cursor`, límites `500`/`200`/`100`, `commands.mcp.max_bytes = 40000` en `mcp`, y claves de 3 raíces en `search`, `init --advanced` y `config` (RF-108–RF-111). | conciliado |
| RC-17 | Diagnóstico `doctor` con rutas nuevas y versión | `12.08-doctor.md` | `### 12.8` | Actualizar menciones de `[lock]` y secciones de `config.toml` a `[runtime.lock]` y 3 raíces (RF-111); añadir la clave `version` del payload de `doctor --json` (valor de `mailquery.__version__`, situada tras `generated_at`, presente con y sin `--failures`). | conciliado |
| RC-18 | Catálogo de warnings | `12.10-warnings.md` | `### 12.10 Catálogo de warnings` | Cambiar `50 grupos` a `100 grupos` y `[search].allow_include_mailbox` a `[commands.search].allow_include_mailbox` (RF-109, RF-111). | conciliado |
| RC-19 | Comando `attachment` con rutas nuevas | `12.11-attachment.md` | `### 12.11` | Actualizar menciones de `[attachments].*` a `[commands.attachments].*` (RF-111). | conciliado |
| RC-20 | Precedencia y orden de validación | `12.12-precedencia.md` | `1. La configuración`; `2. Modo de URL`; `### 12.12 Precedencia` | Actualizar `[content]`/`[search]` a `[commands]`/`[commands.search]`, añadir orden de validación previa de `--cursor`/`--raw-cursor` y `--limit` (`500`/`200`), y validación de `cursor.s` contra `max_age` (RF-108, RF-109, RF-111). | conciliado |
| RC-21 | Logs con rutas nuevas | `14-logs.md` | `## 14. Logs` | Actualizar `[logging].*` a `[runtime.logging].*` (RF-111). | conciliado |
| RC-22 | Esquema de configuración de 3 raíces y valores fijos | `15-configuracion.md` | `### 15.1 Tabla de propiedades configurables`; `### 15.3 Validación y errores`; `### 15.5 Archivo completo (todas las propiedades)`; `### 15.6 Valores fijos (no configurables)` | Reorganizar toda la tabla y el ejemplo completo en 3 raíces (`[scope]`, `[commands]`, `[runtime]`), añadir `commands.mcp.max_bytes = 40000`, documentar rechazo de secciones heredadas en §15.3 y actualizar §15.6 (`MAX_SEEN = 5`, `100` grupos, `500`/`200` filas, default MCP `40000`) (RF-108–RF-111). | conciliado |
| RC-23 | Comportamiento ante errores con rutas nuevas | `17-comportamiento-errores.md` | `## 17. Comportamiento ante errores` | Actualizar referencias de secciones heredadas a `[commands.*]` / `[runtime.*]` (RF-111). | conciliado |
| RC-24 | Procesamiento único y lock con rutas nuevas | `18-procesamiento-unico.md` | `## 18. Procesamiento único e idempotencia` | Actualizar referencias de `[lock]` / `[new]` a `[runtime.lock]` / `[commands.new]` (RF-111). | conciliado |
| RC-25 | Criterios de aceptación (parte 1) | `20-criterios-aceptacion.md` | AC-17; AC-28; AC-34; AC-43; AC-45; AC-52; AC-77; AC-79; AC-80; AC-110; AC-111; AC-112; AC-120; AC-123; AC-124; AC-125; AC-126; AC-127; AC-128; AC-132; AC-137; AC-141 | Actualizar `AC-110`/`AC-111`/`AC-112` (corte fila a fila, `next_cursor`, `100` grupos) y actualizar rutas de `config.toml` y límite `500`/`200` en los ACs citados (RF-108–RF-111). | conciliado |
| RC-26 | Criterios de aceptación (parte 2) y nuevos ACs | `20-2-criterios-aceptacion.md` | AC-157; AC-162; AC-163; AC-164; AC-165; después de AC-165 | Actualizar rutas de `config.toml` en `AC-157` y `AC-162`–`AC-165`; añadir `AC-166`–`AC-178`. | conciliado |
| RC-27 | Operación con el harness y servidor MCP | `21-harness.md` | `### 21.4 Servidor MCP` | Documentar `commands.mcp.max_bytes = 40000` automático (excluido en `search --count`), paginación con `cursor`/`next_cursor`, exclusión de `raw_cursor` y `[runtime.lock]` (RF-108, RF-110, RF-111). | conciliado |
| RC-28 | Cambios visibles en 3.0.0 | `22-versiones.md` | `### 22.4 Cambios visibles en 3.0.0 (amplían §22.2)` | Añadir filas para paginación stateless `--cursor`, límites `500`/`200`/`100`, default `commands.mcp.max_bytes = 40000` en MCP y reorganización de `config.toml` en 3 raíces (RF-108–RF-111). | conciliado |
| RC-29 | Riesgos con rutas de configuración | `23-riesgos.md` | `## 23. Riesgos y mitigaciones` | Actualizar menciones de secciones heredadas de `config.toml` a `[commands.*]` / `[runtime.*]` (RF-111). | conciliado |
| RC-30 | Anexo B con rutas de configuración | `anexos/B-hechos-macos.md` | `### Anexo B — Hechos verificados en macOS` | Actualizar referencia heredada de `config.toml` a `[commands.*]` / `[runtime.*]` (RF-111). | conciliado |
| RC-31 | Ejemplos de invocación | `anexos/E-ejemplos-invocacion.md` | `### Anexo E — Ejemplos de invocación` | Actualizar ejemplos de `search` (`--cursor`), `config` (3 raíces) y `mcp` (RF-108–RF-111). | conciliado |
| RC-32 | Contrato de drivers para filas sin fecha bajo `until` | `12.02-search.md` | `### 12.2` | Junto con las opciones de `--cursor`, dejar constancia del contrato de drivers: un driver no debe descartar filas con `date_received` nula cuando recibe `until` si las conserva cuando recibe `since`; la continuación con cursor vuelve a consultar con `until`, y esas filas nunca se entregarían. | conciliado |
| RC-33 | Nota de configuración en `attachment --help` | `12.07-2-ayuda.md` | `usage: mailquery attachment [-h] (--index N` | Añadir a la ayuda de `attachment` la misma frase que muestra `mailquery attachment --help`: «The command is gated by [commands.attachments].enabled and bounded by the limits of the [commands.attachments] section in ~/.mailquery/config.toml.» | conciliado |

## Documentos consumidores

- README.md: actualizado
- README.es.md: actualizado
- docs/config.example.toml: actualizado
- src/mailquery/data/config.example.toml: actualizado
- skills/mailquery/SKILL.md: actualizado
- src/mailquery/data/SKILL.md: actualizado
- docs/INTERFACES.md: actualizado
- docs/recipes/01-new-mail-digest.md: actualizado
- docs/recipes/02-search-invoices.md: actualizado
- docs/security/threat-model.md: actualizado
- docs/tests/TEST-CATALOG.md: actualizado
- docs/tests/acceptance-matrix.md: actualizado
- docs/tests/search.md: actualizado
- docs/tests/groups.md: actualizado
- docs/tests/cli-config.md: actualizado
- docs/tests/mcp-server.md: actualizado
- docs/tests/content-wiring.md: actualizado
- docs/tests/attachments-command.md: actualizado
- docs/tests/log-output.md: actualizado
- docs/tests/docs-packaging.md: actualizado
- docs/tests/outlook-data.md: actualizado
- docs/tests/plugin-runtime.md: actualizado
- docs/tests/plugins.md: actualizado
- docs/tests/smoke.md: actualizado
- docs/tests/state-backends.md: actualizado
- docs/ROADMAP.md: actualizado
- docs/PERFORMANCE-BACKLOG.md: actualizado
- docs/KNOWN-DEFECTS.md: actualizado

## Checklist de conciliación

**Tabla: Checklist de conciliación**

| ID | Ítem | Cómo se verifica | Estado |
|---|---|---|---|
| CL-01 | Cada fila de "Conciliación con el PRD" está aplicada en su archivo | Revisión fila por fila | cumplido |
| CL-02 | El resto del PRD no cambia | Diff del PRD limitado a los archivos de la tabla, el glosario, el Anexo D, la portada y el historial | cumplido |
| CL-03 | Los IDs de la unidad están creados y eliminados en el PRD, sin huecos ni referencias rotas | `doc_14` | cumplido |
| CL-04 | Las decisiones están en el Anexo D y el glosario está aplicado | Revisión de "Decisiones" y "Glosario" | cumplido |
| CL-05 | Los documentos consumidores están actualizados | Ninguno está `pendiente` | cumplido |
| CL-06 | No quedan textos obsoletos en el PRD ni en los documentos consumidores: `pass --until`, `retrocede hasta antes de ese segundo`, `primer segundo de la página`, `máx. 200 en search`, `max 200`, `50 grupos`, `por encima de 50`, `sin valor por defecto ni clave en config.toml`, `[search]`, `[new]`, `[attachments]`, `[content]`, `[logging]`, `[lock]`, `search.max_age`, `search.default_limit`, `search.max_scan`, `search.allow_include_mailbox`, `new.default_limit`, `new.lookback`, `attachments.enabled`, `attachments.timeout_seconds`, `content.url_display`, `logging.level`, `logging.max_size_mb`, `logging.json`, `lock.retries`. Excepción: los nombres heredados se conservan en los TCs de rechazo y de pista de migración de `docs/tests/cli-config.md` y en los registros fechados de `docs/KNOWN-DEFECTS.md` (correcciones y deuda documental registradas el 2026-12-01, y la descripción de una captura real con `50 grupos`) | Búsqueda de cada texto | cumplido |
| CL-07 | El defecto registrado está cerrado | Su entrada de `docs/KNOWN-DEFECTS.md` | no aplica |
| CL-08 | La versión del documento, el historial y los próximos IDs libres están al día | Portada e `HISTORIAL.md` | cumplido |
| CL-09 | La suite pasa | Suite completa, con `doc_14` y `doc_15` | cumplido |
| CL-10 | Copias embebidas (`src/mailquery/data/config.example.toml` y `src/mailquery/data/SKILL.md`) idénticas a `docs/config.example.toml` y `skills/mailquery/SKILL.md` | Comparación directa / tests de empaquetado | cumplido |
| CL-11 | `tools/list` de `mcp serve` expone `cursor` en `search`, oculta `raw_cursor`, refleja `commands.mcp.max_bytes` en `SERVER_INSTRUCTIONS` y no inyecta `--max-bytes` en `search --count` | Tests de `mcp-server` | cumplido |
| CL-12 | `mailquery.__version__` en `src/mailquery/__init__.py` incrementado a la siguiente pre-release alpha (§22.3), reflejado en `--version`, `doctor` y `serverInfo.version`, sin repetir el número alpha en PRD ni documentación | `mailquery --version` y búsqueda en `docs/` | cumplido |

## Desviaciones aprobadas

Ninguna
