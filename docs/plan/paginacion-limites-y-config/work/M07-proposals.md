# Propuestas M07 — catálogo de pruebas y matriz de aceptación

Cambios para que el orquestador aplique en documentos compartidos. Ninguno se ha escrito fuera de `work/`.

## 1. `docs/tests/search.md` — UT-SR-31

Retirar la marca `[pendiente]` de los siete casos; las definiciones ya se cumplen en `tests/test_search_limits.py`.

**Tabla: UT-SR-31 propuesto**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | B | `search` solo de metadatos con `--limit 500` ⇒ exit `0` y devuelve hasta 500 filas. |
| .02 | B | `search` solo de metadatos con `--limit 501` ⇒ `E_USAGE` (exit `2`) en la validación previa, sin crear `~/.mailquery` ni abrir el store, nombrando `500` en `message` (`(max 500)`) y en `hint` (`1..500`). |
| .03 | B | `--text foo --limit 200` y `--text foo --limit 201` ⇒ 200 OK; 201 `E_USAGE` nombrando `200` en `message` (`(max 200)`) y en `hint` (`1..200`). |
| .04 | B | `--text-any a,b --limit 201` ⇒ `E_USAGE` nombrando `200` en `message` y en `hint`. |
| .05 | B | `--fields snippet`, `--fields body` y `--fields all` con `--limit 200` ⇒ exit `0`; con `--limit 201` ⇒ `E_USAGE` nombrando `200` en `message` y en `hint`. |
| .06 | B | `--text ""`, `--text-any "   "` o `--text "\u200b"` (sin términos efectivos) con `--limit 500` ⇒ permitido (`500`). |
| .07 | N | `commands.search.default_limit = 201` en `config.toml` sigue rechazándose con `E_CONFIG_INVALID` (`1..200`). |

## 2. `docs/tests/groups.md`

### UT-GRP-04

Título: `#### UT-GRP-04 — Más de 100 grupos`. Requisitos y archivo sin cambio.

**Tabla: UT-GRP-04 propuesto**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Con 103 remitentes: 100 grupos, `truncated: true`, hint `3 more group(s); refine the filters`, warning `W_RESULTS_TRUNCATED: 3 more group(s); refine the filters`; `count` es el total de mensajes de los 103 grupos. |
| .02 | B | Exactamente 100 remitentes: 100 grupos, `truncated: false`, sin `W_RESULTS_TRUNCATED`. |
| .03 | B | 101 remitentes: 100 grupos, `truncated: true`, `1 more group(s); refine the filters`. |

### UT-GRP-11.06

Reemplazar el texto por: «Más de 100 conversaciones trunca a 100 grupos con `truncated: true`, `W_RESULTS_TRUNCATED` y el `hint` de RF-70.»

### UT-GRP-13.02

Reemplazar el texto por: «Con más de 100 grupos y `--max-bytes N` que recorta a menos de 100, `<n>` cuenta todos los grupos no entregados, incluidos los que superaban 100.»

### UT-GRP-14

Retirar la marca `[pendiente]` de `.01`–`.04`.

**Tabla: UT-GRP-14 propuesto**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | B | 100 grupos distintos en `--group-by from` ⇒ todos entregados y `truncated: false`. |
| .02 | B | 101 grupos distintos ⇒ entrega 100, `truncated: true` y `W_RESULTS_TRUNCATED: 1 more group(s); refine the filters`. |
| .03 | B | `--group-by from --limit 50` (máximo por grupo) OK; `--limit 51` ⇒ `E_USAGE` (sin cambio). |
| .04 | B | 101 grupos con un `--max-bytes` pequeño cuentan todos los grupos omitidos en `W_RESULTS_TRUNCATED`. |

## 3. `docs/tests/plugin-runtime.md`

Reemplazar `UT-MD-08.04` por: «`search --group-by thread` con un plugin respeta `--limit`, el tope de 100 grupos y la omisión de `conversation_id` en las filas de grupo.»

## 4. `docs/tests/cli-config.md`

`LimitValidationTests` no tiene grupo propio; se propone añadir un caso a UT-CLI-20 (validación previa de opciones), cuyo `.02` ya menciona el error de `--limit`:

**Tabla: UT-CLI-20.06 propuesto**

| Caso | Tipo | Verifica |
|---|---|---|
| .06 | N | `search --limit` sin `--group-by` acepta `1..500` cuando solo lee metadatos y `1..200` cuando hay términos efectivos en `--text`/`--text-any` o `--fields` con `snippet`/`body`/`all`; `0`, `501`, `-3` (metadatos) y `201` (cuerpo) devuelven `E_USAGE` (exit 2) antes de crear `~/.mailquery`, con `(max 500)`/`(max 200)` en `message` y `1..500`/`1..200` en `hint`. Implementado por `tests/test_cli.py::LimitValidationTests.test_search_limit_out_of_range`. |

## 5. `docs/tests/TEST-CATALOG.md`

- Fila `UT-GRP` (línea 33): dejar `tests/test_group_count.py`, `tests/test_search_limits.py` sin la marca `(`[pendiente]`)` final.
- Fila `UT-SR` (línea 42): mantener la marca `(`[pendiente]`)` porque `tests/test_search_cursor.py` sigue pendiente (M08); `tests/test_search_limits.py` ya está implementado y no debe leerse como pendiente.

## 6. `docs/tests/acceptance-matrix.md`

**Tabla: Filas de aceptación propuestas**

| AC | Fila propuesta |
|---|---|
| AC-51 | `Con más de 100 grupos, la respuesta trae 100, truncated: true, el hint de RF-70 y W_RESULTS_TRUNCATED; count es el total de mensajes de todos los grupos` · `UT-GRP-04` |
| AC-83 | `search --group-by thread agrupa … y tope de 100 grupos …` · `UT-GRP-11, OL-38.01, UT-MD-08.03, UT-MD-08.04` |
| AC-112 | `search --group-by from --max-bytes N: corte por grupo completo, count total, W_RESULTS_TRUNCATED contando los grupos por encima de 100, hint sin --until …` · `UT-GRP-13` |
| AC-173 | Sin `[pendiente]`; referencias `UT-SR-31.01–.07, UT-CLI-20.06` |
| AC-174 | Sin `[pendiente]`; referencias `UT-GRP-14.01–.04, UT-GRP-04, UT-GRP-11.06, UT-GRP-13, UT-MD-08.04` |
