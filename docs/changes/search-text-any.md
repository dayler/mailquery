---
aliases: ["Filtro disyuntivo de cuerpo --text-any en search"]
tags: [cambio]
---

# Filtro disyuntivo de cuerpo `--text-any` en `search`

**Tipo:** funcionalidad
**Base:** PRD 2.17
**Fecha:** 2026-12-01
**Aprobación:** Ariel Salazar Hinojosa, 2026-12-02
**Paquete:** 3.0.0 (menor)

## Estado

implementado

## Contexto

Hoy `mailquery search --text` solo soporta conjunción (`AND`): repetir `--text` exige que el cuerpo contenga todos los patrones. Cuando un harness busca un concepto expresable con sinónimos o variantes idiomáticas (por ejemplo, `password`, `contrase`, `pwd`, `credential`, `passw`, `login` sobre un mismo dominio), se ve obligado a lanzar una llamada `search --text` separada por cada variante o a hacer primero una búsqueda amplia con `--limit` alto (p. ej. 100 resultados, ~35 KB de JSON).

En un trazado real de Outlook clásico sobre 645 mensajes candidatos (ventana de 2 meses), esta limitación provocó 10 llamadas consecutivas, >40 KB de respuestas JSON inyectadas en el contexto del agente y ~97 s de tiempo total (leyendo los mismos 645 cuerpos 6 veces).

Añadir `--text-any` (`OR` sobre el cuerpo) junto con guía explícita en la ayuda, el esquema MCP y la skill permite resolver la misma consulta en una sola pasada de `search` (`--text` para términos obligatorios y `--text-any` para sinónimos), reduciendo drásticamente los turnos del agente, el consumo de tokens de contexto y el número de lecturas de cuerpo sin cambiar el formato JSON ni el comportamiento por backend.

Alternativas descartadas:

- **Prefiltro con el índice de búsqueda de Outlook (DASL `ci_phrasematch`/`ci_startswith`):** descartada porque no resuelve la economía de tokens (las mismas 10 llamadas y el mismo volumen JSON seguirían entrando al contexto), introduce riesgo de falsos negativos frente a la semántica actual de `matches()` (subcadenas internas frente a prefijos de palabra, diferencias entre `HTMLBody` y `PR_BODY`/`textdescription`, normalización NFKD y caracteres invisibles) y puede violar `capabilities["network"] = False` en cuentas Exchange online no cacheadas. Queda como posible optimización independiente de latencia si se requiere en el futuro.
- **Operador `OR` o separador `|` dentro de `--text`:** descartada porque rompe la regla de que el valor entero de `--text` es un único patrón literal con comodines `*`/`?` (RF-09, §12.2) y obligaría a introducir escapes incompatibles con cadenas que contienen `|`.

No quedan preguntas abiertas.

## Requerimiento

### Requerimientos

**RF-97. Filtro disyuntivo de cuerpo `--text-any` en `search`.** Prioridad M.

**Como** harness de agentes, **quiero** filtrar mensajes cuyo cuerpo coincida con al menos uno de varios patrones en una sola llamada de `search`, **para** buscar sinónimos o variantes idiomáticas sin repetir búsquedas ni sobrecargar el contexto con volcados amplios.

Condiciones:

- **Opción de CLI y parámetro MCP.** `mailquery search` (también con `--count` y `--group-by`) acepta `--text-any PATRÓN`, repetible. En el servidor MCP (RF-85), la herramienta `search` expone el parámetro opcional `text_any` de tipo `array` de `string`, derivado del parser de la CLI. No existe en `new`, `show`, `attachment`, `mailboxes` ni `doctor` (pasarlo a otro subcomando da `E_USAGE`, exit 2).
- **Semántica de coincidencia.** Cada valor de `--text-any` es un único patrón completo (espacios incluidos), evaluado con la misma función de coincidencia que `--text` (RF-09, §12.2 y §12.12 punto 5): subcadena o comodines `*`/`?`, sin anclar, insensible a mayúsculas y acentos (NFKD), con A2 sobre patrón y cuerpo, sobre el cuerpo completo de RF-53 con A3 y texto citado incluido, y sin A4.
- **Disyunción (`OR`) y combinación con `--text` (`AND`).** Si se pasan uno o más valores no vacíos en `--text-any`, un mensaje coincide si su cuerpo legible coincide con **al menos uno** de ellos. Si se combinan `--text` y `--text-any`, el mensaje debe cumplir **todos** los valores de `--text` (`AND`) **y al menos uno** de los de `--text-any` (`OR`).
- **Valores vacíos o invisibles.** Un valor vacío, solo espacios o formado únicamente por caracteres invisibles (que A2 reduce a vacío) en `--text-any` se ignora; si todos los valores pasados a `--text-any` quedan vacíos (y no hay `--text` válido), no se fuerza lectura de cuerpo (`scan.mode` queda `"metadata"`).
- **Una sola pasada y protección de escaneo (RF-15).** `--text-any` se evalúa en la misma pasada de escaneo de cuerpos que `--text`: cada candidato se lee como mucho una vez. Cuando hay al menos un valor efectivo en `--text-any`, la consulta activa `scan.mode = "text"`, queda sujeta al límite `[search].max_scan` (`E_SCAN_TOO_LARGE`, exit 4, nombrando `--text-any` en el mensaje si aplica) y excluye de candidatos los mensajes descartados por filtros de metadatos y exclusiones (`--not-from`, `--not-subject`, RF-95). Un mensaje sin cuerpo disponible o legible no coincide con `--text-any`.
- **Interacción con `--limit`, `--group-by`, `--count`, `--max-bytes` y deduplicación.** Igual que `--text` (§12.12 punto 8): `--text-any` se aplica antes de la deduplicación, `--limit`, `--group-by`, `--count` y `--max-bytes`.
- **Plataformas y plugins.** La evaluación ocurre en el núcleo (`search.py`) usando la misma carga de cuerpo que `--text`: es idéntica en macOS (Apple Mail), Windows (Outlook clásico) y plugins externos, sin cambios en el protocolo de drivers ni en la salida JSON.
- **Guía anti-inflado de contexto.** La ayuda de `search` (`--help`), el esquema MCP (`text` y `text_any`), `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan `--text-any` (`text_any` en MCP) para agrupar sinónimos o variantes idiomáticas en una sola llamada, junto con la pauta de no ampliar `--limit` en búsquedas exploratorias (usar `--count`, `--group-by` o `text` + `text_any`) y de inspeccionar con `show` cuando el conjunto de candidatos ya es pequeño.

Se comprueba con AC-129, AC-130, AC-131, AC-132 y AC-133.

### Ayuda y contrato MCP

- Texto de ayuda de `--text-any` en `mailquery search --help` (y descripción del parámetro `text_any` en `tools/list` de MCP):
  `body text filter (OR): substring or wildcards; the whole value is one pattern; repeatable (matches any value); use for synonyms in one call instead of running separate searches`
- `search --help` incluye en `Examples` una invocación combinando `--text` y `--text-any` (p. ej. `mailquery search --since 2mo --text "*example.com*" --text-any password --text-any contrase`), y en `Notes` recuerda usar `--text-any` para sinónimos, mantener `--limit` acotado (o usar `--count`/`--group-by` para explorar) y pasar a `show` cuando ya hay pocos candidatos.

### Elementos del PRD que cambian

- **§1 (`01-resumen.md`):** añade en F3 el punto de `--text-any` (OR en cuerpo) para evitar búsquedas repetidas de sinónimos (RF-97).
- **§6 (`06-requisitos-funcionales.md`):**
  - **RF-09:** referencia RF-97 para la variante disyuntiva `--text-any`.
  - **RF-15:** extiende el escaneo de contenido acotado por `[search].max_scan` y `scan.mode = "text"` a `--text-any` junto con `--text` (y `--to`/`--cc` en Windows).
  - Añade **RF-97**.
- **§12.2 (`12.02-search.md`):** añade `--text-any PATRÓN` en la tabla de opciones de `search` y aclara en el párrafo de términos que repetir `--text-any` es OR y se combina con `--text` (AND).
- **§12.7 (`12.07-ayuda.md`):** refleja que `mailquery search --help` documenta `--text-any` y la pauta de agrupar sinónimos en una sola llamada.
- **§12.12 (`12.12-precedencia.md`):** incluye `--text-any` junto a `--text` en los puntos 3 (matching sobre el cuerpo completo), 5 (A2, NFKD, cuerpo con A3 y texto citado) y 8 (aplicación antes de deduplicación, `--group-by` y `--count`).
- **§20 (`20-criterios-aceptacion.md`):** añade `AC-129`…`AC-133`.
- **§22 (`22-versiones.md`):** añade en §22.4 el cambio visible de `3.0.0` (`--text-any` en `search` y `text_any` en MCP).

## Criterios de aceptación

**AC-129.** En macOS, en Windows y con un plugin, `search --since 2mo --text-any password --text-any contrase` devuelve los mensajes cuyo cuerpo contiene `password` o `contrase` (o ambos), en una sola pasada de lectura (`scan.mode == "text"` y cada candidato leído como mucho una vez), con subcadena/comodines, sin distinguir mayúsculas ni acentos y aplicando A2 y A3 igual que `--text`.

**AC-130.** `search --since 2mo --text "admin.webcasts.com" --text-any password --text-any contrase --text-any login` devuelve únicamente los mensajes cuyo cuerpo contiene `admin.webcasts.com` **y** al menos uno de `password`, `contrase` o `login`; un mensaje que solo contiene `admin.webcasts.com` o solo `password` no aparece. Funciona de forma coherente con `--count`, `--group-by`, `--limit` y `--max-bytes`.

**AC-131.** `search --since 2mo --text-any ""` y `search --since 2mo --text-any "   "` (y valores formados solo por caracteres invisibles como U+200B) se ignoran sin leer cuerpos (`scan.mode == "metadata"`). Si se combina un valor vacío con uno válido (`--text-any "" --text-any login`), filtra por el valor válido. Un mensaje cuyo cuerpo no está disponible o no es legible no coincide con `--text-any`.

**AC-132.** `--text-any` respeta `[search].max_scan`: cuando el número de candidatos tras los filtros de metadatos y exclusiones (`--not-from`, `--not-subject`) supera `[search].max_scan`, falla con `E_SCAN_TOO_LARGE` (exit 4) mencionando `--text-any` (y `--text`/`--to`/`--cc` si también se pasaron) sin leer cuerpos; los mensajes descartados por `--not-from` o `--not-subject` no cuentan como candidatos ni se leen.

**AC-133.** `new --text-any x`, `show --text-any x <uid>`, `attachment <uid> --all --text-any x`, `mailboxes --text-any x` y `doctor --text-any x` devuelven `E_USAGE` (exit 2). En `tools/list` del servidor MCP, `search` expone `text_any` de tipo `array` de `string` con el texto de ayuda de `--text-any`, y ninguna otra herramienta lo expone; `tools/call` a `search` con `{"since": "2mo", "text": ["admin.webcasts.com"], "text_any": ["password", "contrase"]}` equivale a `mailquery search --since=2mo --text=admin.webcasts.com --text-any=password --text-any=contrase`. `search --help`, `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan `--text-any` (`text_any` en MCP) y la pauta anti-inflado de contexto.

## IDs

- Crea: RF-97, AC-129…AC-133
- Elimina: —

## Dependencias

Ninguna

## Decisiones

Ninguna

## Glosario

Sin cambios

## Conciliación con el PRD

**Tabla: Conciliación con el PRD**

| ID | Contrato | Archivo | Ancla | Qué cambia | Estado |
|---|---|---|---|---|---|
| RC-01 | Resumen de F3 | `01-resumen.md` | después de `` 12. **`--since` obligatorio `` | Añade el punto 13 con `--text-any` (OR en cuerpo) para agrupar sinónimos en una sola llamada (RF-97). | implementado |
| RC-02 | Referencia de `--text` a `--text-any` | `06-requisitos-funcionales.md` | RF-09 | Añade la referencia a RF-97 para el filtro disyuntivo `--text-any`. | implementado |
| RC-03 | Protección de escaneo con `--text-any` | `06-requisitos-funcionales.md` | RF-15 | Incluye `--text-any` junto a `--text` en el límite `[search].max_scan`, `E_SCAN_TOO_LARGE` y `scan.mode = "text"`. | implementado |
| RC-04 | Requisito nuevo de `--text-any` | `06-requisitos-funcionales.md` | después de RF-96 | Añade la fila de RF-97 en la tabla de requisitos funcionales. | implementado |
| RC-05 | Opciones y términos de `search` | `12.02-search.md` | después de `` `--text PATRÓN` ``; `Términos:` | Añade `--text-any PATRÓN` a la tabla de opciones y documenta en `Términos:` su semántica OR y combinación con `--text` (RF-97). | implementado |
| RC-06 | Ayuda de `search` | `12.07-ayuda.md` | `Cada subcomando añade sus secciones` | Añade la mención a `--text-any` y la pauta de agrupar sinónimos en una sola llamada en `mailquery search --help` (RF-97). | implementado |
| RC-07 | Precedencia e interacciones de `--text-any` | `12.12-precedencia.md` | `3. `; `5. `; `8. ` | Incluye `--text-any` junto a `--text` en los puntos 3, 5 y 8 (cuerpo completo con A2/A3 y orden antes de deduplicación, `--group-by` y `--count`). | implementado |
| RC-08 | Criterios de aceptación nuevos | `20-criterios-aceptacion.md` | después de AC-128 | Añade `AC-129`…`AC-133`. | implementado |
| RC-09 | Cambios visibles de 3.0.0 | `22-versiones.md` | después de `` `--since` obligatorio `` | Añade la fila de `--text-any` en `search` (`text_any` en MCP) en la tabla de §22.4 (RF-97). | implementado |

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
| CL-01 | Cada fila de "Conciliación con el PRD" está aplicada en su archivo | Revisión fila por fila | pendiente |
| CL-02 | El resto del PRD no cambia | Diff del PRD limitado a los archivos de la tabla, el glosario, el Anexo D, la portada y el historial | pendiente |
| CL-03 | Los IDs de la unidad están creados y eliminados en el PRD, sin huecos ni referencias rotas | `doc_14` | pendiente |
| CL-04 | Las decisiones están en el Anexo D y el glosario está aplicado | Revisión de "Decisiones" y "Glosario" | pendiente |
| CL-05 | Los documentos consumidores están actualizados | Ninguno está `pendiente` | cumplido |
| CL-06 | No quedan textos obsoletos en el PRD ni en los documentos consumidores: afirmaciones de que `--text` es el único filtro de cuerpo o de que los filtros de cuerpo en `search` solo admiten conjunción (`AND`) | Búsqueda de cada texto | pendiente |
| CL-07 | El defecto registrado está cerrado | Su entrada de `docs/KNOWN-DEFECTS.md` | no aplica |
| CL-08 | La versión del documento, el historial y los próximos IDs libres están al día | Portada e `HISTORIAL.md` | pendiente |
| CL-09 | La suite pasa | Suite completa, con `doc_14` y `doc_15` | cumplido |

## Desviaciones aprobadas

Ninguna
