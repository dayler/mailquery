---
aliases: ["Límite de antigüedad en search y --since obligatorio"]
tags: [cambio]
---

# Límite de antigüedad en `search` y `--since` obligatorio

**Tipo:** funcionalidad
**Base:** PRD 2.16
**Fecha:** 2026-12-01
**Aprobación:** Ariel Salazar Hinojosa, 2026-12-01
**Paquete:** 3.0.0 (mayor)

## Estado

aprobado

## Contexto

Hoy `mailquery search` permite omitir `--since` y recorrer todo el historial de correo del usuario. Cuando un agente busca un mensaje sin acotar la fecha (o pidiendo varios años atrás por iniciativa propia), escanea años de correo innecesariamente y accede a correo antiguo sin que el usuario haya pedido revisar todo su historial.

Se necesita un mecanismo estricto en dos planos:

- **Obligatoriedad de `--since` en `search`:** toda búsqueda debe declarar explícitamente hasta dónde retrocede en el tiempo.
- **Techo estricto `[search].max_age` en `config.toml`:** garantiza que ningún `--since` (ni `--until`) pueda ir más atrás del límite configurado por el usuario, sin flag de anulación desde la CLI ni desde el servidor MCP. Su valor por defecto es `1y` (1 año), y puede desactivarse explícitamente con `"none"`.
- **Recomendación de 3 meses (`3mo`):** la documentación (`README.md`, `README.es.md`, `docs/config.example.toml`, `skills/mailquery/SKILL.md` y la ayuda de `search`) recomienda no pasar de `3mo` sin preguntar antes al usuario; es una guía de operación, no el tope duro.

Alternativas descartadas:

- **Aplicar `[search].max_age` como valor por defecto implícito cuando se omite `--since`:** descartada porque oculta al llamante la ventana real buscada; hacer `--since` obligatorio fuerza a explicitar la ventana y deja `[search].max_age` con una sola responsabilidad clara (garantía de techo).
- **Flag de anulación en CLI/MCP (p. ej. `--allow-older`):** descartada porque `mailquery` es una CLI/MCP no interactiva y no puede verificar si el flag lo decidió el usuario humano o un agente desobediente o bajo *prompt injection*; la única forma de ampliar el techo es que el usuario edite `~/.mailquery/config.toml`.
- **Recorte silencioso (*clamp*) con warning cuando `--since` supera `max_age`:** descartada por coherencia con el principio del producto de no devolver resultados parciales silenciosos; rechazar con error explícito (`E_TIME_OUT_OF_RANGE`, exit 4) evita hacer creer que no existen correos en el periodo pedido.
- **Aplicar el tope a `show`, `attachment` o `new`:** descartada porque `new` ya avanza desde un cursor reciente (`lookback` ≤ `1d`) y `show`/`attachment` operan sobre `uid` concretos ya conocidos.
- **Mantener `E_UNBOUNDED_SCAN` en RF-15:** al ser `--since` siempre obligatorio en `search`, toda consulta con `--text` (y con `--to`/`--cc` en Windows) llega ya acotada por fecha; el tope `[search].max_scan` (`E_SCAN_TOO_LARGE`, exit 4) sigue protegiendo el volumen de candidatos.

No quedan preguntas abiertas.

## Requerimiento

### Requerimientos

**RF-96. `--since` obligatorio y tope de antigüedad `[search].max_age` en `search`.** Prioridad M.

**Como** usuario humano y harness de agentes, **quiero** que `search` exija siempre `--since` y respete un tope estricto de antigüedad configurable en `config.toml`, **para** que ninguna búsqueda recorra todo el historial ni acceda a correo más antiguo de lo permitido sin que yo amplíe el límite en mi configuración.

Condiciones:

- **`--since` obligatorio.** `mailquery search` (también con `--count` y `--group-by`) exige siempre la opción `--since TIEMPO`, incluso cuando `[search].max_age` es `"none"`. Si falta `--since`, la llamada falla en la validación de argumentos (antes de crear `~/.mailquery`, leer `config.toml` o abrir el cliente de correo) con `E_USAGE` (exit 2), con un `hint` en inglés que sugiere pasar `--since` (p. ej. `--since 3mo`).
- **Alcance de comandos.** Solo aplica a `search` (incluido `--count` y `--group-by`). `new`, `show`, `attachment`, `mailboxes`, `doctor` y `--version` no cambian.
- **Propiedad `[search].max_age`.** Clave opcional en la tabla `[search]` de `~/.mailquery/config.toml`, de tipo `string`, con valor por defecto `"1y"` (cuando falta la clave o no existe `config.toml`).
- **Valores válidos de `[search].max_age`.** Acepta `"none"` (sin distinguir mayúsculas, desactiva el tope y permite cualquier fecha en `--since`/`--until`) o una duración `<N><unidad>` con `N` entero ≥ 1 y unidad `d` (1 día = 86.400 s), `w` (7 días), `mo` (30 días) o `y` (365 días), sin distinguir mayúsculas, con equivalencia total entre `1d` (86.400 s) y `100y` (36.500 días), ambos inclusive. Cualquier otro tipo, formato, unidad (como `min` o `h`) o valor fuera de rango (como `0d` o `101y`) produce `E_CONFIG_INVALID` (exit 2) con el formato y rango válidos en `hint`.
- **Sin anulación por CLI ni MCP.** No existe ninguna opción de CLI ni parámetro MCP para saltar `[search].max_age`; la única forma de permitir búsquedas más antiguas es cambiar `[search].max_age` en `~/.mailquery/config.toml`.
- **Evaluación contra el techo.** Cuando `[search].max_age` no es `"none"`, el instante de corte es `now - max_age`, calculado con el mismo instante `now` que resuelve `--since` y `--until` relativos en esa ejecución (de modo que `--since 1y` con `max_age = "1y"` cumple `since == now - max_age` y es válido). Si `--since` resuelto es estrictamente anterior a `now - max_age`, o si `--until` resuelto es estrictamente anterior a `now - max_age`, `search` falla tras validar `config.toml` y antes de abrir el store o cualquier driver, con `E_TIME_OUT_OF_RANGE` (exit 4).
- **Mensaje y `hint` de `E_TIME_OUT_OF_RANGE`.** El mensaje indica la opción que excedió el límite (`--since` o `--until`) y el límite activo (`[search].max_age = "<valor>"`); el `hint` en inglés indica usar una ventana dentro del último `<valor>` (recomendando `3mo`) o ampliar `[search].max_age` en `~/.mailquery/config.toml`.
- **Servidor MCP.** Al generarse el esquema de herramientas desde el parser de la CLI (RF-85), `since` pasa a ser un parámetro **obligatorio** (`required`) de tipo `string` en la herramienta `search`. Una llamada MCP a `search` sin `since` falla en la validación de esquema con `E_USAGE` (exit 2) sin lanzar proceso hijo.
- **Recomendación de 3 meses en documentación y ayuda.** `mailquery search --help`, `docs/config.example.toml`, `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan `--since` como obligatorio, `[search].max_age` (valor por defecto `"1y"`, `"none"` para desactivar) y la recomendación de empezar con `--since 3mo` y no superar los 3 meses sin consultar antes al usuario.
- **Plataformas y plugins.** La validación ocurre en el núcleo antes de consultar cualquier driver: es idéntica en macOS (Apple Mail), Windows (Outlook clásico) y plugins externos, sin cambios en el protocolo de drivers.

Se comprueba con AC-123, AC-124, AC-125, AC-126, AC-127 y AC-128.

### Configuración (`[search].max_age`)

- Sección `[search]` de `config.toml` (§15.1): añade `max_age` junto a `default_limit` y `max_scan`.
- Tipo: `string`, opcional, default `"1y"`.
- Valores válidos: `"none"` o `<N>(d|w|mo|y)` (case-insensitive), con duración equivalente entre `1d` y `100y` inclusive (`w` = 7 d, `mo` = 30 d, `y` = 365 d, mismas equivalencias que RF-11).
- Validación en `doctor`: el chequeo `config` valida `[search].max_age` junto al resto de `config.toml`; un valor inválido hace fallar `config` con `E_CONFIG_INVALID` (§12.8, §15.3).
- `docs/config.example.toml` incluye `max_age = "1y"` comentado en `[search]` con su rango, `"none"` y una nota que recomienda usar `--since 3mo` en el día a día.

### Validación, precedencia y errores

- **Orden de validación en `search` (§12.12):** antes de crear `~/.mailquery`, leer `config.toml` o abrir el cliente, se valida la presencia de `--since` (`E_USAGE`, exit 2) y el formato de `--since` y `--until` (`E_BAD_TIME`, exit 2) junto con el resto de argumentos (`--fields`, `--group-by`, `--count`, `--limit`, `--max-bytes`). Después se carga y valida `config.toml` (`E_CONFIG_INVALID`, exit 2). A continuación, antes de tomar el lock o abrir cualquier driver, se comprueban `--since` y `--until` contra `[search].max_age` (`E_TIME_OUT_OF_RANGE`, exit 4).
- **Código de error nuevo (§12.6):** `E_TIME_OUT_OF_RANGE` con código de salida `4` (consulta rechazada), en la misma categoría que `E_SCAN_TOO_LARGE`.
- **Relación con RF-15 (`--text` y `--to`/`--cc` en Windows):** al ser `--since` siempre obligatorio en `search`, toda consulta llega acotada por fecha. Se retira la comprobación de acotamiento mínimo y el código `E_UNBOUNDED_SCAN`; RF-15 conserva el límite de candidatos `[search].max_scan` (`E_SCAN_TOO_LARGE`, exit 4) y el conteo en `scan.candidates` y `scan.messages_read`.

### Elementos del PRD que cambian

- **§1 (`01-resumen.md`):** añade en F3 el punto de `--since` obligatorio y tope `[search].max_age` (RF-96).
- **§6 (`06-requisitos-funcionales.md`):**
  - **RF-11:** refleja que `--since` es obligatorio en `search` y está sujeto a `[search].max_age` (RF-96).
  - **RF-15:** elimina la exigencia de filtro de acotamiento adicional y el error `E_UNBOUNDED_SCAN`; conserva `[search].max_scan` (`E_SCAN_TOO_LARGE`), la definición de candidatos y la extensión a `--to`/`--cc` en Windows.
  - **RF-85:** señala que `since` de la herramienta MCP `search` es obligatorio al derivarse del parser de la CLI (RF-96).
  - **RF-95:** elimina el punto (11) sobre `E_UNBOUNDED_SCAN` (las exclusiones siguen sin contar como candidatos en RF-15).
  - Añade **RF-96**.
- **§12.2 (`12.02-search.md`):** indica en la tabla de opciones que `--since TIEMPO` es obligatorio y sujeto a `[search].max_age` (RF-96).
- **§12.5 (`12.05-2-ejemplos-show-attachment.md`):** sustituye el ejemplo genérico de error `E_UNBOUNDED_SCAN` por `E_TIME_OUT_OF_RANGE`.
- **§12.6 (`12.06-errores.md`):** retira `E_UNBOUNDED_SCAN` de la fila de exit 4 y añade `E_TIME_OUT_OF_RANGE`.
- **§12.7 (`12.07-ayuda.md`):** refleja que `mailquery search --help` documenta `--since` obligatorio, `[search].max_age` (default `1y`) y la recomendación de `3mo`, en lugar del acotamiento obligatorio de `--text`.
- **§12.12 (`12.12-precedencia.md`):** incorpora la validación de `--since` obligatorio y de `[search].max_age` (`E_TIME_OUT_OF_RANGE`) antes de abrir el store.
- **§15 (`15-configuracion.md`):** añade `search.max_age` a la tabla 15.1 y al ejemplo completo de §15.5.
- **§20 (`20-criterios-aceptacion.md`):** actualiza `AC-120` para retirar la cláusula de `E_UNBOUNDED_SCAN` y añade `AC-123`…`AC-128`.
- **§22 (`22-versiones.md`):** añade en §22.4 el cambio visible de `3.0.0` (`--since` obligatorio, `[search].max_age`, `E_TIME_OUT_OF_RANGE` y retiro de `E_UNBOUNDED_SCAN`).

### Lo que se elimina

- El código de error `E_UNBOUNDED_SCAN` y la regla de acotamiento mínimo previo de RF-15 (sustituidos en la práctica por `--since` obligatorio y `[search].max_age`, manteniendo `[search].max_scan` y `E_SCAN_TOO_LARGE`).
- La posibilidad de invocar `mailquery search` sin `--since`.

## Criterios de aceptación

**AC-123.** `mailquery search` sin `--since` (con o sin otros filtros, incluido `--count`, `--group-by` o `--text`, y aunque `[search].max_age = "none"`) falla con `E_USAGE` (exit 2) en la validación previa, sin crear `~/.mailquery`, sin leer `config.toml` y sin abrir el cliente de correo, con un `hint` en inglés que sugiere pasar `--since` (p. ej. `--since 3mo`).

**AC-124.** Sin `config.toml` o sin la clave `[search].max_age`, el tope efectivo es `"1y"`: `search --since 3mo` y `search --since 1y` se ejecutan normalmente; `search --since 366d`, `search --since 2y` y `search --since 2020-01-01` fallan con `E_TIME_OUT_OF_RANGE` (exit 4) antes de abrir el cliente de correo, con el límite activo y `~/.mailquery/config.toml` en el `hint`. Si `--until` es anterior a `now - max_age`, también falla con `E_TIME_OUT_OF_RANGE` (exit 4).

**AC-125.** Con `[search].max_age = "3mo"`, `search --since 90d` y `search --since 3mo` pasan y `search --since 91d` o `search --since 4mo` fallan con `E_TIME_OUT_OF_RANGE` (exit 4). Con `[search].max_age = "none"` (o `"NONE"`), `search --since 10y` y `search --since 2000-01-01` pasan sin error de rango temporal.

**AC-126.** Valores inválidos de `[search].max_age` en `config.toml` (`"0d"`, `"10min"`, `"2h"`, `"101y"`, `""`, `"abc"`, `90`, `false`) producen `E_CONFIG_INVALID` (exit 2) en los comandos de datos y hacen fallar el chequeo `config` de `doctor`, con el formato y rango válidos en el `hint`.

**AC-127.** En el servidor MCP (`tools/list`), el parámetro `since` de la herramienta `search` figura en `required` y es de tipo `string`; una llamada `tools/call` a `search` sin `since` devuelve `E_USAGE` sin lanzar proceso hijo, y una llamada con `since` anterior a `[search].max_age` devuelve `E_TIME_OUT_OF_RANGE`. No existe ninguna opción de CLI ni parámetro MCP para saltar `[search].max_age`.

**AC-128.** `mailquery search --help`, `docs/config.example.toml`, `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan `--since` como obligatorio, `[search].max_age` (valor por defecto `"1y"` y `"none"` para desactivar), `E_TIME_OUT_OF_RANGE` y la recomendación de no superar `3mo` sin preguntar antes al usuario; todos los ejemplos de `search` en documentación llevan `--since`. `E_UNBOUNDED_SCAN` no se emite en ningún caso y `search --text PATRÓN --since 2w` sigue protegido por `[search].max_scan` (`E_SCAN_TOO_LARGE`, exit 4).

## IDs

- Crea: RF-96, AC-123…AC-128
- Elimina: —

## Dependencias

Ninguna

## Decisiones

- **¿Cómo debe comportarse el límite de antigüedad en `search` y cuál es su valor por defecto?** (2026-12-01) `[search].max_age` es un tope duro en `config.toml` con valor por defecto `"1y"` (y `"none"` para desactivarlo), sin flag de anulación en CLI ni MCP; la recomendación de no superar `3mo` antes de preguntar al usuario va en la documentación, no como límite estricto.
- **¿Qué comandos quedan sujetos al límite y cómo interactúa con `--since`?** (2026-12-01) Aplica solo a `search` (incluido `--count` y `--group-by`). `--since` pasa a ser siempre obligatorio en `search` (incluso con `max_age = "none"`), y `[search].max_age` actúa únicamente como garantía de que `--since` y `--until` no sobrepasen el límite; si lo sobrepasan, falla con `E_TIME_OUT_OF_RANGE` (exit 4).
- **¿Qué ocurre con `E_UNBOUNDED_SCAN` en RF-15 al ser `--since` obligatorio?** (2026-12-01) Se retira `E_UNBOUNDED_SCAN` de RF-15; toda consulta con `--text` (y `--to`/`--cc` en Windows) queda acotada por `--since` y protegida por `[search].max_age` y `[search].max_scan` (`E_SCAN_TOO_LARGE`).

## Glosario

Sin cambios

## Conciliación con el PRD

**Tabla: Conciliación con el PRD**

| ID | Contrato | Archivo | Ancla | Qué cambia | Estado |
|---|---|---|---|---|---|
| RC-01 | Resumen de F3 | `01-resumen.md` | después de `11. **Filtros de exclusión en` | Añade el punto 12 con `--since` obligatorio y `[search].max_age` (RF-96). | pendiente |
| RC-02 | Fechas relativas y `--since` obligatorio | `06-requisitos-funcionales.md` | RF-11 | Indica que `--since` es obligatorio en `search` y está sujeto a `[search].max_age` (RF-96). | pendiente |
| RC-03 | Protección de `--text` sin `E_UNBOUNDED_SCAN` | `06-requisitos-funcionales.md` | RF-15 | Retira el requisito de acotamiento adicional y `E_UNBOUNDED_SCAN`; mantiene `[search].max_scan` (`E_SCAN_TOO_LARGE`) y el conteo de candidatos. | implementado |
| RC-04 | Parámetro `since` obligatorio en MCP | `06-requisitos-funcionales.md` | RF-85 | Refleja que `since` en la herramienta `search` es obligatorio al derivarse del parser de la CLI (RF-96). | implementado |
| RC-05 | Exclusiones sin cláusula de `E_UNBOUNDED_SCAN` | `06-requisitos-funcionales.md` | RF-95 | Retira el punto (11) sobre `E_UNBOUNDED_SCAN`; las exclusiones siguen sin contar como candidatos de RF-15. | implementado |
| RC-06 | Requisito nuevo de `--since` obligatorio y `[search].max_age` | `06-requisitos-funcionales.md` | después de RF-95 | Añade la fila de RF-96 en la tabla de requisitos funcionales. | pendiente |
| RC-07 | Opciones de `search` | `12.02-search.md` | `` `--since TIEMPO`, `--until TIEMPO` `` | Indica que `--since` es obligatorio y que `--since`/`--until` no pueden ser anteriores a `[search].max_age` (RF-96). | pendiente |
| RC-08 | Ejemplo de error de consulta rechazada | `12.05-2-ejemplos-show-attachment.md` | `{"ok": false, "command": "search", "error": {"code": "E_UNBOUNDED_SCAN"` | Sustituye el ejemplo de `E_UNBOUNDED_SCAN` por `E_TIME_OUT_OF_RANGE`. | pendiente |
| RC-09 | Catálogo de errores (exit 4) | `12.06-errores.md` | `**Tabla: Códigos de salida**` | Retira `E_UNBOUNDED_SCAN` y añade `E_TIME_OUT_OF_RANGE` en la fila de exit 4. | implementado |
| RC-10 | Ayuda de `search` | `12.07-ayuda.md` | `Cada subcomando añade sus secciones` | Sustituye la mención al acotamiento obligatorio de `--text` por `--since` obligatorio, `[search].max_age` y la recomendación de `3mo`. | implementado |
| RC-11 | Orden de validación en `search` | `12.12-precedencia.md` | `7. ` | Incluye la validación previa de `--since` obligatorio y la comprobación contra `[search].max_age` (`E_TIME_OUT_OF_RANGE`) antes de abrir el store. | implementado |
| RC-12 | Propiedad `[search].max_age` en configuración | `15-configuracion.md` | después de `` `search.max_scan` ``; después de `max_scan = 5000` | Añade `search.max_age` (default `"1y"`, rango `1d`–`100y` o `"none"`) a la tabla 15.1 y al ejemplo completo de §15.5. | implementado |
| RC-13 | Criterio `AC-120` y criterios nuevos | `20-criterios-aceptacion.md` | AC-120; después de AC-122 | Retira la cláusula de `E_UNBOUNDED_SCAN` de `AC-120` y añade `AC-123`…`AC-128`. | implementado |
| RC-14 | Cambios visibles de 3.0.0 | `22-versiones.md` | después de `` `config.toml` y logs `` | Añade la fila de `--since` obligatorio, `[search].max_age` (default `"1y"`), `E_TIME_OUT_OF_RANGE` y retiro de `E_UNBOUNDED_SCAN` en la tabla de §22.4. | pendiente |

## Documentos consumidores

- `README.md`: actualizado
- `README.es.md`: actualizado
- `skills/mailquery/SKILL.md`: actualizado
- `docs/config.example.toml`: actualizado
- `docs/tests/TEST-CATALOG.md`: actualizado
- `docs/tests/acceptance-matrix.md`: actualizado
- `docs/tests/search.md`: actualizado
- `docs/tests/cli-config.md`: actualizado
- `docs/tests/mcp-server.md`: actualizado
- `docs/tests/docs-packaging.md`: actualizado
- `docs/tests/retired.md`: actualizado

## Checklist de conciliación

**Tabla: Checklist de conciliación**

| ID | Ítem | Cómo se verifica | Estado |
|---|---|---|---|
| CL-01 | Cada fila de "Conciliación con el PRD" está aplicada en su archivo | Revisión fila por fila | pendiente |
| CL-02 | El resto del PRD no cambia | Diff del PRD limitado a los archivos de la tabla, el glosario, el Anexo D, la portada y el historial | pendiente |
| CL-03 | Los IDs de la unidad están creados y eliminados en el PRD, sin huecos ni referencias rotas | `doc_14` | pendiente |
| CL-04 | Las decisiones están en el Anexo D y el glosario está aplicado | Revisión de "Decisiones" y "Glosario" | pendiente |
| CL-05 | Los documentos consumidores están actualizados | Ninguno está `pendiente` | pendiente |
| CL-06 | No quedan textos obsoletos en el PRD ni en los documentos consumidores: `E_UNBOUNDED_SCAN`, acotamiento obligatorio de `--text` sin `--since`, ejemplos de `mailquery search` sin `--since` | Búsqueda de cada texto | pendiente |
| CL-07 | El defecto registrado está cerrado | Su entrada de `docs/KNOWN-DEFECTS.md` | no aplica |
| CL-08 | La versión del documento, el historial y los próximos IDs libres están al día | Portada e `HISTORIAL.md` | pendiente |
| CL-09 | La suite pasa | Suite completa, con `doc_14` y `doc_15` | pendiente |

## Desviaciones aprobadas

Ninguna
