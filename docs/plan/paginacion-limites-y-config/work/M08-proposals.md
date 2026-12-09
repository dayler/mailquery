# Propuestas de M08 a documentos compartidos

Documento de propuestas para el orquestador; no editar `docs/tests/` en esta rama. Cada bloque indica el reemplazo exacto.

## 1. `docs/tests/search.md`

### 1.1 Actualizar `UT-SR-21`

Reemplazar el encabezado de requisitos y las filas `.01`, `.02`, `.05`, `.06` y `.07` por:

```markdown
#### UT-SR-21 — Tope de bytes en `search` y `new`

Requisitos: RF-94, RF-14, RF-72, RF-82, RF-108, AC-110, AC-111, AC-113, AC-115, AC-166, AC-167 · Archivo: `tests/test_search.py`

**Tabla: Casos de UT-SR-21**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --max-bytes N` con acentos y emojis, sin `--compact` y con `--compact`: JSON válido, bytes UTF-8 en `stdout` con el LF final `≤ N`, filas completas, `truncated: true`, `count` igual a las filas entregadas, `W_RESULTS_TRUNCATED: <n> more message(s) omitted by --max-bytes` y `hint` literal `pass --cursor with next_cursor to continue, or narrow the filters / raise --max-bytes`; con el mismo `N`, `--compact` entrega al menos tantas filas como la salida indentada. |
| .02 | P | Repetir `search` con el `next_cursor` del `hint` entrega la página siguiente sin duplicados ni omisiones hasta agotar las coincidencias; la última página no incluye `next_cursor`. |
| .05 | B | Varios mensajes con el mismo `date_received`: el corte por `--max-bytes` es fila a fila, sin retroceder al segundo anterior, y la página pedida con `--cursor` entrega las filas restantes sin omisiones ni duplicados. |
| .06 | B | Corte dentro de un segundo con varias filas: la página entrega solo las filas que caben en `N` (prefijo del orden total) y no el bloque completo del segundo. |
| .07 | B | Corte sobre filas con `date_received: null`: corta fila a fila (al menos 1) y el `hint` es el literal de `--max-bytes` de RF-108. |
```

Las filas `.03`, `.04` y `.08`–`.13` se mantienen sin cambios.

### 1.2 Añadir `UT-SR-32`

Insertar después de `UT-SR-31` (o al final del bloque `UT-SR`) la sección completa:

```markdown
#### UT-SR-32 — Cursor stateless en `search` (`--cursor` / `next_cursor`)

Requisitos: RF-108, RF-110, AC-166, AC-167, AC-168, AC-169, AC-170, AC-171, AC-172 · Archivo: `tests/test_search_cursor.py`

**Tabla: Casos de UT-SR-32**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --limit` truncado: `next_cursor` (`mqc1_` + base64url sin `=`) entre `truncated` y `hint`, `hint` literal de `--limit` sin duplicar el token; última página sin `next_cursor` y `hint: null`; página 1 con `count: 0` también omite `next_cursor`. |
| .02 | P | Página posterior con `--cursor` que devuelve `count: 0`: `truncated: false`, sin `next_cursor` y `hint: null`. |
| .03 | P | `--count` y `--group-by` (truncado a más de 100 grupos y no truncado) nunca incluyen `next_cursor`; combinarlos con `--cursor` o `--raw-cursor` devuelve `E_USAGE` (exit 2) en la validación previa. |
| .04 | P | `--max-bytes` corta fila a fila con `hint` literal de bytes; una primera fila mayor que `N` se entrega completa; una página que cabe entera no se trunca. |
| .05 | P | 12 mensajes en el mismo segundo con `--limit 3`: 4 páginas, `len(seen) <= 5` en todos los tokens, sin duplicados ni omisiones y sin `next_cursor` al final. |
| .06 | P | Pérdida parcial de ancla: sin `seen[-1]` pero con `seen[-2]` en `d`, la página siguiente recupera el corte desde `seen[-2]`. |
| .07 | P | `same_second` vacío: la página siguiente continúa limpiamente en `< d` sin error. |
| .08 | N | `same_second` no vacío sin ningún `uid` de `seen`: `E_USAGE` (exit 2). |
| .09 | P | Más de 5 filas con `date_received: null` paginan en varias páginas sin duplicados ni omisiones. |
| .10 | P | Empate multi-driver en el mismo segundo: el orden total `(date_received DESC, driver ASC, native_order_key DESC)` se conserva entre páginas. |
| .11 | P | `--max-bytes` + `--cursor` recorre varias páginas hasta agotar resultados sin duplicados ni omisiones. |
| .12 | N | Token mal formado, versión `2`, booleanos en `v`/`d`/`s`, `seen` vacío o con claves extra, JSON crudo sin `--raw-cursor` y `q` distinto ⇒ `E_USAGE` (exit 2); `q` es invariante ante `--fields`, `--limit`, `--max-bytes` y `--compact`. |
| .13 | P/N | `--since` relativo anclado por `s = int(since)` desde la página 1 aunque avance el reloj; `cursor.s` anterior a `now - max_age` ⇒ `E_TIME_OUT_OF_RANGE` (exit 4); `--raw-cursor` emite y acepta el JSON compacto. |
```

## 2. `docs/tests/outlook-data.md`

### 2.1 Actualizar `OL-43`

```markdown
#### OL-43 — Tope de bytes en `search` sobre Outlook

Requisitos: RF-94, RF-108, AC-110, AC-166, AC-167 · Archivo: `tests/test_outlook.py`

**Tabla: Casos de OL-43**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --max-bytes N` sobre el doble de Outlook con acentos y emojis, sin `--compact` y con `--compact`: JSON válido, bytes UTF-8 en `stdout` con el LF final `≤ N`, `truncated: true`, `next_cursor` presente, `W_RESULTS_TRUNCATED` y `hint` literal de `--max-bytes`; `--compact` entrega al menos tantas filas como la salida indentada. |
| .02 | P | Paginación en Outlook encadenando `--cursor` con el `next_cursor` entrega todas las páginas sin duplicados ni omisiones. |
```

## 3. `docs/tests/TEST-CATALOG.md`

En la fila `UT-SR` de la tabla de grupos, quitar la marca `[pendiente]` del archivo nuevo:

```markdown
| UT-SR | `search`, `new`, `show` y `mailboxes` sobre Apple Mail | `tests/test_search.py`, `tests/test_search_text_any.py`, `tests/test_matches_engine.py`, `tests/test_search_matches.py`, `tests/test_warnings_search.py`, `tests/test_search_limits.py`, `tests/test_search_cursor.py` | [`search.md`](search.md) |
```

## 4. `docs/tests/acceptance-matrix.md`

Quitar el prefijo `[pendiente]` de los casos ya implementados y conservar pendientes solo los de MCP:

```markdown
| AC-166 | … | UT-SR-32.01–.03, UT-SR-21 | — |
| AC-167 | … | UT-SR-32.04, UT-SR-32.11, UT-SR-21, OL-43.01, [pendiente] UT-MCP-27.07 | — |
| AC-168 | … | UT-SR-32.05 | — |
| AC-169 | … | UT-SR-32.06, UT-SR-32.07 | — |
| AC-170 | … | UT-SR-32.08 | — |
| AC-171 | … | UT-SR-32.09–.11, OL-43.02 | — |
| AC-172 | … | UT-SR-32.12, UT-SR-32.13, [pendiente] UT-MCP-27.08 | — |
```

## 5. `docs/tests/content-wiring.md`

### 5.1 Actualizar `UT-CW-06.01`

Añadir a la fila `UT-CW-06.01` que, cuando la respuesta de `search` queda truncada, la lista de claves incluye `next_cursor` entre `truncated` y `hint`; las listas de `new` y de `show` no cambian.
