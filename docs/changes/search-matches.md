---
aliases: ["Contexto de coincidencia --matches en search"]
tags: [cambio]
---

# Contexto de coincidencia `--matches` en `search`

**Tipo:** funcionalidad
**Base:** PRD 2.17
**Fecha:** 2026-12-01
**Aprobación:** Ariel Salazar Hinojosa, 2026-12-02
**Paquete:** 3.0.0 (menor)

## Estado

conciliado (2026-12-02)

## Contexto

Hoy `--fields snippet` devuelve los primeros 200 caracteres del cuerpo sin el texto citado. Cuando `mailquery search --text` encuentra mensajes cuyo texto coincidente está más allá de los primeros 200 caracteres o dentro del texto citado (respuestas o hilos reenviados), `snippet` no muestra por qué coincidió cada correo.

Para inspeccionar los resultados, el harness se ve obligado a llamar a `show` sobre cada candidato o a repetir `search --text` con patrones más específicos; cada repetición vuelve a leer todos los cuerpos candidatos (en Outlook clásico, varios segundos por escaneo).

Añadir la bandera booleana `--matches` en `search` devuelve, junto a cada mensaje entregado, una ventana de contexto alrededor de la primera coincidencia de cada `--text` y el número de apariciones (`hits`), reutilizando el cuerpo ya leído durante el escaneo de `--text` sin lecturas adicionales.

Alternativas descartadas:

- **`--fields match`:** descartada porque `SEARCH_ROW_FIELDS` se comparte entre `search` y `new` (donde no existe `--text`), introduce una interacción artificial con `--fields all` y requería un warning (`W_MATCH_WITHOUT_TEXT`) al pedirse sin `--text`. Una bandera booleana propia de `search` (`--matches`) evita colisiones y valida de forma explícita con `E_USAGE`.
- **`--snippet`:** descartada porque colisiona conceptualmente con `--fields snippet`, que tiene un significado distinto (inicio del cuerpo sin texto citado).
- **Redacción heurística de secretos (`[redacted]`) dentro de la ventana:** descartada en esta versión porque `snippet`, `body` y `show` no redactan secretos (generaría una asimetría de contrato y una falsa garantía de seguridad) y porque patrones genéricos como `code` o `token` producen falsos positivos frecuentes.

No quedan preguntas abiertas.

## Requerimiento

### Requerimientos

**RF-98. Contexto de coincidencia `--matches` en `search`.** Prioridad M.

**Como** harness de agentes, **quiero** recibir junto a cada resultado de `search --text` un recorte del texto que rodea cada coincidencia y su conteo de apariciones, **para** identificar de inmediato por qué coincidió cada correo sin abrir cada mensaje con `show` ni repetir búsquedas de cuerpo.

Condiciones:

- **Opción de CLI y parámetro MCP.** `mailquery search` acepta la bandera booleana `--matches`. En el servidor MCP (RF-85), la herramienta `search` expone el parámetro opcional `matches` de tipo `boolean`, derivado del parser de la CLI. No existe en `new`, `show`, `attachment`, `mailboxes` ni `doctor` (pasarla a otro subcomando da `E_USAGE`, exit 2).
- **Combinaciones inválidas.** Pasar `--matches` sin al menos un patrón efectivo en `--text` (incluyendo cuando todos los valores de `--text` son vacíos o solo caracteres invisibles eliminados por A2) falla con `E_USAGE` (exit 2) en la validación previa, antes de abrir el store. Combinar `--matches` con `--count` falla con `E_USAGE` (exit 2).
- **Campo de salida JSON.** Con `--matches`, cada fila de `messages[]` (y cada fila de `groups[].messages[]` con `--group-by`) añade la clave `matches` al final de la fila (después de los campos entregados por la fila por defecto y `--fields`). Sin `--matches`, la clave `matches` no aparece. `matches` no es un valor de `--fields` y `--fields all` no lo incluye.
- **Elementos de `matches[]`.** `matches` es una lista con un objeto por cada valor efectivo de `--text`, en el orden en que se pasaron. Cada objeto tiene las claves en este orden: `pattern` (`string`, el patrón recibido saneado con A2), `in` (`"body"` o `"quoted"`), `text` (`string`, ventana de contexto de una sola línea) y `hits` (`int`, número total de apariciones no solapadas del patrón en el cuerpo completo, mínimo `1`).
- **Localización, comodines y mapeo de índices.** La búsqueda de posiciones y el conteo de `hits` aplican la misma normalización que `--text` (A2, NFKD sin diacríticos, `casefold`, sobre el cuerpo completo con A3 y texto citado incluido), mapeando cada índice del texto normalizado al índice correspondiente en el texto original saneado. Para evitar que un comodín `*` absorba la línea entera al centrar la ventana o contar apariciones, se recortan los `*` iniciales y finales del patrón y los `*` internos se evalúan de forma no codiciosa (`*?`). Se reporta la primera coincidencia en orden de aparición en el cuerpo completo.
- **Ventana de contexto.** `text` toma hasta 80 caracteres antes del inicio de la primera coincidencia y hasta 120 caracteres después de su fin, colapsando saltos de línea y secuencias de espacios en un solo espacio (como `make_snippet`). Los extremos se ajustan a límites de palabra cuando es posible sin recortar la coincidencia ni partir una URL por la mitad, y añaden `…` (`U+2026`) al inicio y/o al final cuando se omitió texto en ese extremo.
- **Clasificación `in` (`"body"` | `"quoted"`).** Alineada con `strip_quoted_text` (RF-91): `in` vale `"quoted"` cuando el inicio de la primera coincidencia cae dentro de un tramo que `strip_quoted_text` omitiría sin `--keep-quoted`, y `"body"` en caso contrario (incluyendo mensajes reenviados con prefijo `FW:`/`Fwd:` o marca de reenvío, donde `strip_quoted_text` conserva el cuerpo íntegro).
- **URLs y señales de seguridad (A4 y A5).** Cada `matches[].text` aplica el modo de URL activo (`--strip-links` > `[content].url_display` > `neutralize`). Pedir `--matches` cuenta como entrega de contenido del cuerpo para `W_HIDDEN_CONTENT`, y los textos de `matches[].text` (antes de A4) se incluyen en los conteos de señales de enlaces (A5), de modo que los warnings de enlaces cubren también coincidencias ubicadas en texto citado.
- **Interacción con `--keep-quoted`, `--group-by`, `--limit`, `--max-bytes` y deduplicación.** `--matches` siempre opera sobre el cuerpo completo (con o sin `--keep-quoted`), no altera qué mensajes coinciden ni su orden, funciona junto a `--group-by` y respeta `--max-bytes` (los bytes de `matches[]` cuentan en el presupuesto UTF-8 de la respuesta).
- **Sin lecturas adicionales.** Reutiliza el cuerpo y los segmentos de cita ya cargados durante el escaneo de `--text`; el cálculo de ventanas y `hits` se ejecuta únicamente sobre las filas efectivamente entregadas (tras deduplicación, `--limit` o límite por grupo).
- **Plataformas y plugins.** Se implementa en el núcleo (`search.py` y `output.py`), con comportamiento idéntico en macOS (Apple Mail), Windows (Outlook clásico) y plugins externos, sin cambios en el protocolo de drivers.

Se comprueba con AC-134, AC-135, AC-136, AC-137, AC-138 y AC-139.

### Contrato de salida y ayuda

Ejemplo de fila entregada por `mailquery search --text "*admin.webcasts.com*" --since 2mo --matches`:

```json
{
  "uid": "outlook:4qf9p5qvyv",
  "subject": "FW: Your Webcast Administrator Username - Production",
  "from": {"name": "Sarah", "address": "sarah@example.com"},
  "date_received": "2026-11-15T10:12:00-04:00",
  "is_read": true,
  "has_attachments": false,
  "matches": [
    {
      "pattern": "*admin.webcasts.com*",
      "in": "body",
      "text": "…login at any time to begin creating presentations. Administrative portal: hxxps://admin.webcasts.com/admin/ Username: asalazar…",
      "hits": 1
    }
  ]
}
```

Texto de ayuda de `--matches` en `mailquery search --help` (y descripción del parámetro `matches` en `tools/list` de MCP):
`include a context snippet and hit count for each --text match (requires --text; not valid with --count)`

`search --help`, `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan `--matches` (`matches` en MCP) y la pauta de usarlo con `--text` para ver por qué coincidió cada resultado en la misma llamada en lugar de ejecutar `show` sobre cada fila o repetir la búsqueda.

### Elementos del PRD que cambian

- **§1 (`01-resumen.md`):** añade en F3 el punto de `--matches` en `search` (RF-98).
- **§6 (`06-requisitos-funcionales.md`):** añade **RF-98** en la tabla de requisitos funcionales.
- **§12.2 (`12.02-search.md`):** añade `--matches` en la tabla de opciones de `search`.
- **§12.5 (`12.05-1-contrato-json.md` y `12.05-6-ejemplos-matches.md`):** documenta la clave `matches[]` en filas de `search --matches` y añade el ejemplo de salida JSON.
- **§12.7 (`12.07-ayuda.md`):** refleja que `mailquery search --help` documenta `--matches`.
- **§12.12 (`12.12-precedencia.md`):** incluye `--matches` en los puntos 3 (construcción de `matches[].text` con A4 y señales A5 sobre texto citado), 7 (validación previa de `--matches` sin `--text` y con `--count`) y 9 (entrega de contenido del cuerpo).
- **§20 (`20-criterios-aceptacion.md`):** añade `AC-134`…`AC-139`.
- **§22 (`22-versiones.md`):** añade en §22.4 el cambio visible de `3.0.0` (`--matches` en `search` y `matches` en MCP).

## Criterios de aceptación

**AC-134.** En macOS, en Windows y con un plugin, `search --since 2mo --text "admin.webcasts.com" --matches` devuelve en cada fila de `messages[]` el campo `matches` (al final de la fila) con un elemento por cada `--text` efectivo (`pattern`, `in`, `text`, `hits`), sin leer cuerpos adicionales respecto al mismo `search --text` sin `--matches`. Con varios `--text`, `matches[]` conserva su orden y cada entrada tiene su propia ventana y conteo `hits`.

**AC-135.** Un patrón con comodines envolventes (`--text "*admin.webcasts.com*" --matches`) o comodines internos (`--text "portal*webcasts" --matches`) centra la ventana en la coincidencia real (~80 caracteres antes y ~120 después, en una sola línea, cortando en límites de palabra con `…` en los extremos omitidos) y reporta en `hits` el número exacto de apariciones no solapadas en el cuerpo completo, incluso cuando el texto contiene acentos, caracteres combinantes o secuencias cuya longitud cambia bajo NFKD/`casefold` (`ß`, `ﬁ`).

**AC-136.** En una respuesta donde el patrón solo aparece en el historial citado que `strip_quoted_text` omite, `matches[0].in` vale `"quoted"` y `matches[0].text` muestra el contexto de esa coincidencia; en texto propio o en un mensaje reenviado (`FW:`) donde `strip_quoted_text` conserva el cuerpo íntegro, `matches[0].in` vale `"body"`. El resultado de `matches` es el mismo con o sin `--keep-quoted`.

**AC-137.** Las URLs dentro de `matches[].text` respetan `--strip-links` y `[content].url_display` (`neutralize` por defecto, `keep`, `strip`) y no se parten a la mitad en los bordes de la ventana. Pedir `--matches` activa `W_HIDDEN_CONTENT` cuando el cuerpo tiene contenido oculto y emite los warnings de enlaces (A5) por URLs presentes en las ventanas entregadas, incluidas las que provienen de texto citado.

**AC-138.** `search --since 1w --matches` (sin `--text`), `search --since 1w --text "" --matches` (solo patrones vacíos o invisibles) y `search --since 1w --text foo --matches --count` fallan con `E_USAGE` (exit 2) en la validación previa, sin abrir el store. Pasar `--matches` a `new`, `show`, `attachment`, `mailboxes` o `doctor` falla con `E_USAGE` (exit 2). `--fields match` o `--fields matches` falla con `E_USAGE` (exit 2), y `search --since 1w --fields all` no incluye `matches`.

**AC-139.** `--matches` funciona junto con `--group-by` (añadiendo `matches` a cada fila de `groups[].messages[]`) y respeta `--max-bytes`. En `tools/list` del servidor MCP, `search` expone `matches` de tipo `boolean` y ninguna otra herramienta lo expone; `tools/call` a `search` con `{"since": "2mo", "text": ["admin.webcasts.com"], "matches": true}` equivale a `mailquery search --since=2mo --text=admin.webcasts.com --matches`. `search --help`, `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan `--matches` (`matches` en MCP) y su uso para evitar `show` por fila o búsquedas repetidas.

## IDs

- Crea: RF-98, AC-134…AC-139
- Elimina: —

## Dependencias

Ninguna

## Decisiones

- **¿Cómo pedir el contexto de coincidencia en `search` (`--fields match`, `--snippet`, `--matches` o `--context`)?** (2026-12-01) Se adopta la bandera booleana `--matches` exclusiva de `search` (clave JSON `matches`), evitando colisiones con `--fields snippet`, con `new` y con `--fields all`, y fallando con `E_USAGE` si se usa sin `--text` o con `--count`.
- **¿Cómo clasificar `in: "quoted"` en mensajes reenviados (`FW:`)?** (2026-12-01) Alineado con `strip_quoted_text`: `"quoted"` solo cuando el tramo sería omitido sin `--keep-quoted`; en mensajes reenviados que `strip_quoted_text` conserva íntegros se clasifica como `"body"`.
- **¿Redactar secretos con `[redacted]` dentro de `matches[].text`?** (2026-12-01) Omitido en esta versión para mantener consistencia con `snippet`, `body` y `show` y evitar falsos positivos/negativos de heurísticas parciales.

## Glosario

Sin cambios

## Conciliación con el PRD

**Tabla: Conciliación con el PRD**

| ID | Contrato | Archivo | Ancla | Qué cambia | Estado |
|---|---|---|---|---|---|
| RC-01 | Resumen de F3 | `01-resumen.md` | después de `` 13. **`--text-any` (OR en cuerpo):** `` | Añade el punto de `--matches` en `search` para obtener contexto y conteo de cada coincidencia de `--text` (RF-98). | conciliado |
| RC-02 | Requisito nuevo de `--matches` | `06-requisitos-funcionales.md` | después de RF-97 | Añade la fila de RF-98 en la tabla de requisitos funcionales. | conciliado |
| RC-03 | Opción `--matches` en `search` | `12.02-search.md` | después de `` `--keep-quoted` `` | Añade `--matches` en la tabla de opciones de `search` (RF-98). | conciliado |
| RC-04 | Campo `matches[]` en el contrato JSON | `12.05-1-contrato-json.md` | después de `Diferencias de valor por plataforma:` | Documenta el campo `matches[]` (`pattern`, `in`, `text`, `hits`) cuando se usa `search --matches` (RF-98). | conciliado |
| RC-05 | Ejemplo JSON de `search --matches` | `12.05-6-ejemplos-matches.md` (nuevo) | — | Añade el ejemplo completo de respuesta de `mailquery search --text ... --matches` y su enlace en `00-indice.md` (RF-98). | conciliado |
| RC-06 | Ayuda de `search` | `12.07-ayuda.md` | `Cada subcomando añade sus secciones` | Refleja que `mailquery search --help` documenta `--matches` y su uso junto a `--text` (RF-98). | conciliado |
| RC-07 | Precedencia e interacciones de `--matches` | `12.12-precedencia.md` | `3. `; `7. `; `9. ` | Incluye `--matches` en el flujo de cuerpo/A4/A5 (punto 3), en la validación previa de combinaciones inválidas (punto 7) y en la entrega de contenido (punto 9). | conciliado |
| RC-08 | Criterios de aceptación nuevos | `20-criterios-aceptacion.md` | después de AC-133 | Añade `AC-134`…`AC-139`. | conciliado |
| RC-09 | Cambios visibles de 3.0.0 | `22-versiones.md` | después de `` Filtro disyuntivo de cuerpo `--text-any` `` | Añade la fila de `--matches` en `search` (`matches` en MCP) en la tabla de §22.4 (RF-98). | conciliado |
| RC-10 | Hallazgo: señales del cuerpo entregado en `search` | `23-riesgos.md` | ``Sin `snippet`, el triaje no ve`` | Actualiza el riesgo de que las señales del cuerpo no lleguen al triaje: también salen con `--matches` (RF-98). | conciliado |

## Documentos consumidores

- `README.md`: actualizado
- `README.es.md`: actualizado
- `skills/mailquery/SKILL.md`: actualizado
- `docs/tests/TEST-CATALOG.md`: actualizado
- `docs/tests/acceptance-matrix.md`: actualizado
- `docs/tests/search.md`: actualizado
- `docs/tests/mcp-server.md`: actualizado
- `docs/tests/docs-packaging.md`: actualizado

## Checklist de conciliación

**Tabla: Checklist de conciliación**

| ID | Ítem | Cómo se verifica | Estado |
|---|---|---|---|
| CL-01 | Cada fila de "Conciliación con el PRD" está aplicada en su archivo | Revisión fila por fila | cumplido |
| CL-02 | El resto del PRD no cambia | Diff del PRD limitado a los archivos de la tabla, el glosario, el Anexo D, la portada y el historial | cumplido |
| CL-03 | Los IDs de la unidad están creados y eliminados en el PRD, sin huecos ni referencias rotas | `doc_14` | cumplido |
| CL-04 | Las decisiones están en el Anexo D y el glosario está aplicado | Revisión de "Decisiones" y "Glosario" | cumplido |
| CL-05 | Los documentos consumidores están actualizados | Ninguno está `pendiente` | cumplido |
| CL-06 | No quedan textos obsoletos en el PRD ni en los documentos consumidores: afirmaciones de que `snippet` es la única vista previa de cuerpo en `search` | Búsqueda de cada texto | cumplido |
| CL-07 | El defecto registrado está cerrado | Su entrada de `docs/KNOWN-DEFECTS.md` | no aplica |
| CL-08 | La versión del documento, el historial y los próximos IDs libres están al día | Portada e `HISTORIAL.md` | cumplido |
| CL-09 | La suite pasa | Suite completa, con `doc_14` y `doc_15` | cumplido |

## Desviaciones aprobadas

Ninguna
