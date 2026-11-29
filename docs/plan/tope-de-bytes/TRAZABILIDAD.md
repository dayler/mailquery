# Trazabilidad — tope-de-bytes

Solo lo escribe el orquestador. La leyenda de los semáforos es la de `MASTER-PLAN.md`. Los IDs de grupo se reconfirmaron en la fase 0 sobre `develop` `e2b87e5`: los provisionales (`UT-SR-18`, `UT-SR-19`, `UT-GRP-11`, `UT-CLI-16`, `OL-37`, `UT-MCP-14`, `DOC-20`) ya estaban tomados por las unidades conciliadas, así que se reasignó el siguiente libre de cada prefijo (D-11).

**Tabla: AC → milestone → tests → estado**

| AC | Parte | Milestone | Tests | Estado |
|---|---|---|---|---|
| AC-110 | `search --max-bytes N` en macOS (UTF-8 multibyte, con y sin `--compact`, tamaño exacto `≤ N` con LF, `truncated`, `count`, `W_RESULTS_TRUNCATED` en posición y `<n>` incluyendo excedentes de `--limit`, `hint` con `--until`, paginación sin duplicados ni omisiones, `printed_messages`, warnings de omitidos) | M01 | UT-SR-21.01, UT-SR-21.02, UT-SR-21.03, UT-SR-21.04 | 🟢 |
| AC-110 | `search --max-bytes N` en Windows (Outlook, UTF-8 multibyte, con y sin `--compact`, paginación con `--until`) | M03 | OL-43.01, OL-43.02 | 🟢 |
| AC-110 | `search` con `max_bytes` a través de `mcp serve` (`content[0].text` sin LF ocupa `≤ N − 1` bytes y entrega al menos tantas filas como la salida indentada) | M03 | UT-MCP-18.03 | 🟢 |
| AC-111 | Empates de segundo en `search --max-bytes`: retroceso antes de 3 filas del mismo segundo, bloque del primer segundo entero aunque supere `N`, y filas con `date_received: null` fila a fila con su `hint` | M01 | UT-SR-21.05, UT-SR-21.06, UT-SR-21.07 | 🟢 |
| AC-112 | `search --group-by from --max-bytes N`: corte por grupo completo, `count` total, `W_RESULTS_TRUNCATED` contando grupos > 50, `hint` sin `--until`, y preservación de RF-70 si no omite ningún grupo | M01 | UT-GRP-13.01, UT-GRP-13.02, UT-GRP-13.03 | 🟢 |
| AC-113 | `new --max-bytes N`: corrida con cursor (más antiguos, avance parcial del cursor y del anillo sin `--peek`, `printed_messages` y warnings de omitidos, continuación sin duplicados ni omisiones), primera corrida (más recientes en orden ascendente, `W_RESULTS_TRUNCATED` antes de `W_FIRST_RUN`, `<n>` incluye excedentes de `--limit`) y preservación de RF-14 si no omite nada | M01 | UT-SR-21.08, UT-SR-21.09, UT-SR-21.10, UT-SR-21.11 | 🟢 |
| AC-114 | `show` con varios uids y `--max-bytes N`: corte en bytes sin warning nuevo, `not_delivered[]` sin leer posteriores ni emitir warnings del que desborda, convivencia con tope de 60.000 caracteres y con `--fields headers`, paso de fallo posterior a `not_delivered[]` en lugar de `failed[]` si desborda `N`, y recuento de los warnings de llamada del candidato | M02 | UT-SR-22.01, UT-SR-22.02, UT-SR-22.03, UT-SR-22.04, UT-SR-22.05, UT-SR-22.07 | 🟢 |
| AC-115 | Primer elemento mayor que `--max-bytes` se entrega completo en `search`, `search --group-by` y `new` (primera fila de `search` y primera corrida de `new`) | M01 | UT-SR-21.12, UT-SR-21.13, UT-GRP-13.04 | 🟢 |
| AC-115 | Primer mensaje legible mayor que `--max-bytes` se entrega completo en `show` (y fallos previos se acumulan en `failed[]`) | M02 | UT-SR-22.06 | 🟢 |
| AC-116 | Validación CLI previa sin crear `~/.mailquery` ni abrir el cliente: rango (`4095`, `10000001`, `0`, `-1`, `abc`, límites inclusivos `4096`/`10000000`), `search --count --max-bytes 4096`, orden de validación en `search`/`new`/`show`, rechazo en `mailboxes`/`attachment`/`doctor`, textos literales de `--help` | M01 | UT-CLI-20.01, UT-CLI-20.02, UT-CLI-20.03, UT-CLI-20.04, UT-CLI-20.05 | 🟢 |
| AC-116 | MCP `tools/list` (`max_bytes` `integer` con texto literal en `search`/`new`/`show`, ausente en `mailboxes`/`attachment`/`doctor`) y `max_bytes` no entero ⇒ `E_USAGE` sin proceso hijo | M03 | UT-MCP-18.01, UT-MCP-18.02 | 🟢 |
| AC-52 | Exclusión de `--count` actualizada a `--fields`, `--group-by`, `--limit` o `--max-bytes` | M01 | UT-GRP-05.04 | 🟢 |
| RF-73 / RF-94 | `search --help`, `new --help`, `show --help`, `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` actualizados y sin textos obsoletos de CL-06 | M04 | DOC-24.01, DOC-24.02, DOC-24.03 | 🟢 |
