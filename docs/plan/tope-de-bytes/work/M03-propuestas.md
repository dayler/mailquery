# Propuestas de M03 para documentos compartidos

Solo el orquestador escribe los documentos compartidos; estas son las ediciones que M03
necesita al integrar.

## `docs/changes/tope-de-bytes.md`

**Tabla: Propuestas sobre la unidad de cambio**

| Sección | Cambio propuesto |
|---|---|
| `## Documentos consumidores` | Añadir `- docs/tests/outlook-data.md: actualizado` entre `- docs/tests/mcp-server.md: pendiente` y `- docs/tests/output-shape.md: pendiente`. |
| Fila RC-16 de la tabla de conciliación | M03 contribuye a RC-16 (AC-110 en Windows y `mcp serve`; AC-116 en MCP) con la paridad de Outlook sobre el doble y la verificación de `tools/list`, la validación previa sin hijo y el tamaño exacto de `content[0].text`. La fila no pasa a conciliada: siguen pendientes AC-111 a AC-115 y la conciliación del PRD. |

## `docs/tests/outlook-data.md`

Quitar `[pendiente] ` de los dos casos de `OL-43`; el texto queda:

```text
| .01 | P | `search --max-bytes N` sobre el doble de Outlook con acentos y emojis, sin `--compact` y con `--compact`: JSON válido, bytes UTF-8 en `stdout` con el LF final `≤ N`, `truncated: true`, `W_RESULTS_TRUNCATED`, `hint` con `--until` y `--compact` entrega al menos tantas filas como la salida indentada. |
| .02 | P | Paginación en Outlook repitiendo `search` con el `--until` del `hint` entrega la página siguiente sin duplicados ni omisiones. |
```

## `docs/tests/mcp-server.md`

Quitar `[pendiente] ` de los tres casos de `UT-MCP-18`; el texto queda:

```text
| .01 | P | `tools/list` expone `max_bytes` de tipo `integer` con la descripción literal de "Ayuda" en `search`, `new` y `show`, y no lo expone en `mailboxes`, `attachment` ni `doctor`. |
| .02 | N | `tools/call` con `max_bytes` no entero (`"4096"`, `true`, `4096.5`) devuelve `E_USAGE` en JSON compacto sin lanzar proceso hijo. |
| .03 | P | `tools/call` a `search` con `max_bytes: N` y contenido UTF-8 multibyte sobre el servidor real devuelve JSON compacto válido en `content[0].text`, de tamaño `≤ N − 1` bytes UTF-8, y entrega al menos tantas filas como la CLI indentada con el mismo `N`. |
```

No se propone ningún cambio en `src/mailquery/mcp_server.py`: el generador de esquemas ya
produce `integer` para `--max-bytes` (`type=int` en el parser) y `_validate_parameter`
rechaza enteros, booleanos y flotantes no válidos antes de lanzar el hijo.