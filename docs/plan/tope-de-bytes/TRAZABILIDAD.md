# Trazabilidad — tope-de-bytes

Solo lo escribe el orquestador. La leyenda de los semáforos es la de `MASTER-PLAN.md`. Los IDs de grupo son los libres en `develop` (`cff21c8`) y se reconfirmarán en la fase 0 (R-02).

**Tabla: AC → milestone → tests → estado**

| AC | Parte | Milestone | Tests | Estado |
|---|---|---|---|---|
| AC-110 | `search --max-bytes N` en macOS (UTF-8 multibyte, con y sin `--compact`, tamaño exacto `≤ N` con LF, `truncated`, `count`, `W_RESULTS_TRUNCATED` en posición y `<n>` incluyendo excedentes de `--limit`, `hint` con `--until`, paginación sin duplicados ni omisiones, `printed_messages`, warnings de omitidos) | M01 | UT-SR-18.01, UT-SR-18.02, UT-SR-18.03, UT-SR-18.04 | ⚪ |
| AC-110 | `search --max-bytes N` en Windows (Outlook, UTF-8 multibyte, con y sin `--compact`, paginación con `--until`) | M03 | OL-37.01, OL-37.02 | ⚪ |
| AC-110 | `search` con `max_bytes` a través de `mcp serve` (`content[0].text` sin LF ocupa `≤ N − 1` bytes y entrega al menos tantas filas como la salida indentada) | M03 | UT-MCP-14.03 | ⚪ |
| AC-111 | Empates de segundo en `search --max-bytes`: retroceso antes de 3 filas del mismo segundo, bloque del primer segundo entero aunque supere `N`, y filas con `date_received: null` fila a fila con su `hint` | M01 | UT-SR-18.05, UT-SR-18.06, UT-SR-18.07 | ⚪ |
| AC-112 | `search --group-by from --max-bytes N`: corte por grupo completo, `count` total, `W_RESULTS_TRUNCATED` contando grupos > 50, `hint` sin `--until`, y preservación de RF-70 si no omite ningún grupo | M01 | UT-GRP-11.01, UT-GRP-11.02, UT-GRP-11.03 | ⚪ |
| AC-113 | `new --max-bytes N`: corrida con cursor (más antiguos, avance parcial del cursor y del anillo sin `--peek`, `printed_messages` y warnings de omitidos, continuación sin duplicados ni omisiones), primera corrida (más recientes en orden ascendente, `W_RESULTS_TRUNCATED` antes de `W_FIRST_RUN`, `<n>` incluye excedentes de `--limit`) y preservación de RF-14 si no omite nada | M01 | UT-SR-18.08, UT-SR-18.09, UT-SR-18.10, UT-SR-18.11 | ⚪ |
| AC-114 | `show` con varios uids y `--max-bytes N`: corte en bytes sin warning nuevo, `not_delivered[]` sin leer posteriores ni emitir warnings del que desborda, convivencia con tope de 60.000 caracteres y con `--fields headers`, y paso de fallo posterior a `not_delivered[]` en lugar de `failed[]` si desborda `N` | M02 | UT-SR-19.01, UT-SR-19.02, UT-SR-19.03, UT-SR-19.04, UT-SR-19.05 | ⚪ |
| AC-115 | Primer elemento mayor que `--max-bytes` se entrega completo en `search`, `search --group-by` y `new` | M01 | UT-SR-18.12, UT-GRP-11.04 | ⚪ |
| AC-115 | Primer mensaje legible mayor que `--max-bytes` se entrega completo en `show` (y fallos previos se acumulan en `failed[]`) | M02 | UT-SR-19.06 | ⚪ |
| AC-116 | Validación CLI previa sin crear `~/.mailquery` ni abrir el cliente: rango (`4095`, `10000001`, `0`, `-1`, `abc`, límites inclusivos `4096`/`10000000`), `search --count --max-bytes 4096`, orden de validación en `search`/`new`/`show`, rechazo en `mailboxes`/`attachment`/`doctor`, textos literales de `--help` | M01 | UT-CLI-16.01, UT-CLI-16.02, UT-CLI-16.03, UT-CLI-16.04 | ⚪ |
| AC-116 | MCP `tools/list` (`max_bytes` `integer` con texto literal en `search`/`new`/`show`, ausente en `mailboxes`/`attachment`/`doctor`) y `max_bytes` no entero ⇒ `E_USAGE` sin proceso hijo | M03 | UT-MCP-14.01, UT-MCP-14.02 | ⚪ |
| AC-52 | Exclusión de `--count` actualizada a `--fields`, `--group-by`, `--limit` o `--max-bytes` | M01 | UT-GRP-05.04 | ⚪ |
| RF-73 / RF-94 | `search --help`, `new --help`, `show --help`, `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` actualizados y sin textos obsoletos de CL-06 | M04 | DOC-20.01, DOC-20.02, DOC-20.03 | ⚪ |
