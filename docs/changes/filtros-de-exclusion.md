---
aliases: ["Filtros de exclusión en search"]
tags: [cambio]
---

# Filtros de exclusión en search

**Tipo:** funcionalidad
**Base:** PRD 2.9
**Fecha:** 2026-11-28
**Aprobación:** Ariel Salazar Hinojosa, 2026-11-28
**Paquete:** 3.0.0 (menor)

## Estado

conciliado (2026-11-29)

## Contexto

### Problema

`search` solo tiene filtros positivos: cada filtro deja los mensajes que coinciden. Para resumir los pendientes de un periodo, el harness recibe también las notificaciones automáticas (sistemas de tickets, CRM, páginas de estado, herramientas de auditoría), que no se pueden quitar con un filtro. Esas filas ocupan el tope de 200 de `--limit`, inflan `--count` y los grupos de `--group-by` y obligan al harness a descartarlas a mano después de recibirlas.

### Solución elegida

- Dos opciones nuevas de `search`, `--not-from` y `--not-subject`, que descartan los mensajes cuyo remitente o cuyo asunto coincide con el patrón.
- El mismo comparador que `--from` y `--subject`: subcadena o comodines, sin distinguir mayúsculas ni acentos y con A2 aplicado al patrón y al valor.
- Repetir una opción de exclusión suma exclusiones: se descarta el mensaje que coincide con cualquiera de sus valores.
- Las exclusiones se aplican con los demás filtros de metadatos, antes de `--limit`, `--group-by`, `--count`, `--max-bytes` y de la lectura de cuerpos de `--text`.

### Alternativas descartadas

- **Exclusiones en `new`.** Un mensaje excluido no se entregaría y el cursor lo saltaría, así que no volvería a salir en ninguna corrida. Es el mismo motivo por el que `new` no acepta `--group-by` ni `--count`.
- **`--not-to`, `--not-cc` y `--not-text`.** Las dos primeras obligan a leer los destinatarios (en Windows, a abrir cada item) y la tercera a leer el cuerpo de cada candidato, sin acotar la lectura. Si hacen falta, irán en otra unidad.
- **Prefijo de negación dentro del patrón (`--from '!jira'`).** Cambiaría el significado de valores que hoy son válidos y no se puede escribir un remitente que empiece por `!`.
- **Lista separada por comas dentro de un valor.** En `--from` el valor entero es un solo patrón y un nombre visible puede llevar comas (`Salazar, Ariel`); las exclusiones siguen la misma regla y se suman repitiendo la opción.
- **Valor vacío como error.** Un filtro vacío no filtra ni acota (RF-15); una exclusión vacía tampoco excluye, en lugar de dar `E_USAGE`.

### Preguntas abiertas

Ninguna.

## Requerimiento

### Lo que no cambia

- Los filtros positivos (RF-08–RF-12) y su semántica: repetir un filtro positivo sigue siendo AND.
- `new`, `show`, `attachment`, `mailboxes` y `doctor`: no aceptan `--not-from` ni `--not-subject` (`E_USAGE`, exit 2).
- La forma de la salida de `search`: filas, grupos, `count`, `truncated`, `hint`, `warnings[]` y `scan` conservan sus campos; solo cambian los mensajes que cuentan.
- El orden total (§11.3), la deduplicación (RF-06), el `hint` de cero resultados (RF-76), el orden de validación previa de `search` y el contrato de plugins `plugin_api = 1` (RF-36).

### Requerimientos

**RF-95. Filtros de exclusión en `search`.** Prioridad S.

**Como** harness de agentes, **quiero** descartar de `search` los mensajes de ciertos remitentes o con ciertos asuntos, **para** que las notificaciones automáticas no ocupen el límite de resultados, los recuentos ni los grupos.

Condiciones:

- **Opciones.** `search` acepta `--not-from PATRÓN` y `--not-subject PATRÓN`. En el servidor MCP son los parámetros opcionales `not_from` y `not_subject` de la herramienta `search`, de tipo `array` de `string`, generados del parser (RF-85).
- **`--not-from`.** Descarta el mensaje cuyo remitente, nombre visible o dirección, coincide con el patrón, comparado igual que `--from` (RF-10) y con el mismo nombre y la misma dirección que `from` de la fila. El valor entero es un solo patrón; una coma no separa valores.
- **`--not-subject`.** Descarta el mensaje cuyo asunto coincide con el patrón, comparado igual que `--subject` (RF-08): los términos separados por espacios son AND, así que se descarta el mensaje cuyo asunto contiene todos los términos de ese valor.
- **Comparación.** Subcadena o comodines `*` y `?`, sin anclar, sin distinguir mayúsculas ni acentos y con la normalización de §12.2. A2 se aplica al patrón y al valor comparado, y A4 nunca (§12.12, punto 5).
- **Repetición.** Cada opción se puede repetir. Se descarta el mensaje que coincide con cualquier valor de `--not-from` o con cualquier valor de `--not-subject`.
- **Valor vacío.** Un valor que queda vacío al quitarle con A2 los caracteres invisibles y al quitarle los espacios no excluye nada y no da error, igual que un filtro positivo vacío.
- **Con filtros positivos.** Un mensaje sale si cumple todos los filtros positivos y no coincide con ninguna exclusión. Una exclusión que coincide con un mensaje que un filtro positivo pide lo descarta: `--from jira --not-from jira` no devuelve mensajes.
- **Orden.** Las exclusiones se aplican con los filtros de metadatos, antes de `--limit`, de `--group-by`, de `--count` y del corte de `--max-bytes`. `count`, el `<n>` de `W_RESULTS_TRUNCATED`, el `count` de cada grupo y el número de grupos no incluyen los mensajes excluidos.
- **Sin lectura de contenido.** Las exclusiones usan el asunto, el nombre y la dirección del remitente de la fila de metadatos: no leen el cuerpo ni los destinatarios. Un mensaje excluido nunca se abre: en Windows no se abre para evaluar `--to` o `--cc` ni para leer las cabeceras de los mensajes devueltos.
- **Candidatos.** Los mensajes excluidos no son candidatos de RF-15, con `--text` y sin él: no cuentan en `scan.candidates` ni en `scan.messages_read`, no cuentan para `[search].max_scan` y con `--text` no se lee su cuerpo.
- **Acotamiento.** Las exclusiones no son filtros de acotamiento: `search --text PATRÓN --not-from PATRÓN` sin otro filtro y con solo INBOX en el alcance da `E_UNBOUNDED_SCAN`.
- **Plataformas y plugins.** El núcleo aplica las exclusiones sobre las filas que entrega cada driver, igual en macOS, en Windows y con un plugin, sin capacidad nueva en el contrato de driver.

Se comprueba con AC-117, AC-118, AC-119, AC-120, AC-121 y AC-122.

### Decisión de arquitectura

**ADR-53. Filtros de exclusión en `search`, aplicados en el núcleo junto a los filtros de metadatos.**

`search` acepta `--not-from` y `--not-subject`; el comparador es el de `--from`/`--subject` (subcadena o comodines, sin mayúsculas ni acentos, A2) y repetir una opción descarta el mensaje que coincide con cualquiera de sus valores. Las exclusiones se aplican antes de contar candidatos, de `--limit`, `--group-by`, `--count` y `--max-bytes`, y un mensaje excluido nunca se abre ni se lee.

- **Motivo.** Un mensaje excluido no debe ocupar el tope de `--limit`, inflar `--count` ni los grupos, y aplicarlo antes de contar candidatos evita abrirlo o leerlo; en `new` un mensaje excluido no se entregaría y el cursor lo saltaría.
- **Alternativas descartadas.** Exclusiones en `new` (el cursor saltaría los mensajes); `--not-to`, `--not-cc` y `--not-text` (obligan a leer destinatarios o cuerpos); prefijo de negación dentro del patrón; lista separada por comas dentro de un valor; valor vacío como error.

### Ejemplos

**Figura: Resumen de pendientes sin notificaciones automáticas**

```bash
mailquery search --since 2w --not-from "*@jira.*" --not-from "*hubspot*" --not-subject "[statuspage]"
```

**Figura: Llamada MCP equivalente**

```json
{"name": "search", "arguments": {"since": "2w", "not_from": ["*@jira.*", "*hubspot*"], "not_subject": ["[statuspage]"]}}
```

Con `--not-subject "weekly report"` se descarta «Weekly report – Sales» y sale «Report of the week», que no contiene `weekly`.

### Ayuda

Cada texto es un solo `help` sin saltos de línea; aquí se parte solo para leerlo.

**Figura: Ayuda de `--not-from` en `search`**

```text
exclude messages whose sender name or address matches: substring or
wildcards; the whole value is one pattern; repeatable (a message matching
any value is excluded)
```

**Figura: Ayuda de `--not-subject` en `search`**

```text
exclude messages whose subject matches: substring or wildcards * and ?;
words separated by spaces are AND; repeatable (a message matching any value
is excluded)
```

### Elementos del PRD que cambian

- **RF-15.** Los candidatos excluyen los mensajes descartados por `--not-from` y `--not-subject`, que no cuentan en `scan.candidates`, en `scan.messages_read` ni para `[search].max_scan`, y las exclusiones no son filtros de acotamiento (RF-95).
- **RF-73.** `search --help` describe `--not-from` y `--not-subject`; la skill y `README.md`/`README.es.md` explican las exclusiones, su repetición (se descarta el mensaje que coincide con cualquier valor), que solo existen en `search` y que conviene usar patrones de dominio o de dirección completos (RF-95).
- **§12.2.** La tabla de opciones añade `--not-from` y `--not-subject`; el párrafo de términos dice que en las exclusiones repetir una opción descarta lo que coincide con cualquiera de sus valores; el párrafo del orden de `messages[]` dice que las exclusiones se aplican antes de `--limit`, `--group-by`, `--count` y `--max-bytes` (RF-95).
- **§12.12, punto 5.** A2 se aplica también a los patrones de `--not-from` y `--not-subject`.
- **ADR-53.** Nueva, en `08-adr.md`, con su motivo y sus alternativas descartadas.
- **§1, §20, §22.4, §23 y Anexo E,** según la tabla de conciliación.

### Lo que se elimina

Ninguno.

### Cambios visibles

- En la tabla "Cambios visibles de 3.0.0 en ambas plataformas" (§22.4): la fila de opciones de `search`, `new` y `show` añade `--not-from` y `--not-subject` en `search` (RF-95).

### Riesgos

- **Exclusión demasiado amplia.** Un patrón corto (`--not-from a`) descarta casi todo y el harness puede no notarlo. Probabilidad baja, impacto medio. Mitigación: la skill y los README recomiendan patrones de dominio o de dirección completos. Se acepta que la salida no diga cuántos mensajes se excluyeron.

## Criterios de aceptación

**AC-117.** En macOS, en Windows y con un plugin, `search --not-from PATRÓN` descarta los mensajes cuyo nombre visible o dirección del remitente coincide con el patrón, como subcadena o con comodines y sin distinguir mayúsculas ni acentos (`--not-from JIRA` descarta `jira@example.com` y `--not-from "*@hubspot.*"` descarta `no-reply@hubspot.com`); con `--not-from a --not-from b` se descartan los que coinciden con `a` y los que coinciden con `b`; `--not-from "Salazar, Ariel"` es un solo patrón; `--from example --not-from jira` devuelve los mensajes de `example` cuyo remitente no coincide con `jira`.

**AC-118.** `search --not-subject "weekly report"` descarta los mensajes cuyo asunto contiene `weekly` y `report` y devuelve los que solo contienen uno de los dos; `--not-subject "jira*" --not-subject statuspage` descarta los que coinciden con cualquiera de los dos valores; un asunto con un carácter invisible entre las letras de `statuspage` también se descarta (A2).

**AC-119.** Con 10 mensajes que cumplen los filtros, de los que 4 coinciden con `--not-from`: `search --limit 3 --not-from …` devuelve 3 mensajes no excluidos; `search --not-from …` devuelve 6 con `count: 6`; `search --count --not-from …` devuelve `count: 6`; con `--group-by from` ningún grupo es de un remitente excluido y la suma de los `count` es 6; con `--limit` menor que 6, `W_RESULTS_TRUNCATED` cuenta solo los no excluidos que faltan; con `--max-bytes`, el corte se hace sobre las filas no excluidas. Si todas las filas quedan excluidas, `count: 0` lleva el `hint` de RF-76 y exit 0.

**AC-120.** `search --text factura --not-from jira` sin otro filtro y con solo INBOX en el alcance da `E_UNBOUNDED_SCAN`; `search --text factura --since 2w --not-from jira` no lee el cuerpo de los mensajes de `jira`, y `scan.candidates` y `scan.messages_read` no los cuentan; con un `[search].max_scan` menor que los candidatos sin la exclusión y no menor que los que quedan con ella, esa búsqueda no da `E_SCAN_TOO_LARGE`. En Windows, `search --since 2w --to ana --not-from jira` no abre los mensajes de `jira`: `scan.candidates` y `scan.messages_read` no los cuentan.

**AC-121.** `search --not-from ""`, `search --not-subject "   "` y `search --not-from` con un valor formado solo por un carácter invisible (U+200B) devuelven los mismos mensajes que sin esas opciones, con exit 0.

**AC-122.** `new --not-from x`, `new --not-subject x`, `show --not-from x <uid>`, `attachment <uid> --all --not-from x`, `mailboxes --not-from x` y `doctor --not-from x` devuelven `E_USAGE` (exit 2). En `tools/list`, `search` tiene los parámetros `not_from` y `not_subject` de tipo `array` de `string` con los textos de "Ayuda", y `new` no los tiene; la llamada `search` con `{"since": "2w", "not_from": ["jira"], "not_subject": ["weekly report"]}` equivale a `mailquery search --since=2w --not-from=jira --not-subject="weekly report"`.

- `search --help` muestra los textos de "Ayuda" de `--not-from` y `--not-subject`.
- `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan `--not-from` y `--not-subject` (`not_from` y `not_subject` en MCP), su repetición (se descarta el mensaje que coincide con cualquier valor), que solo existen en `search` y que conviene usar patrones de dominio o de dirección completos.
- La suite completa pasa.

## IDs

- Crea: RF-95, ADR-53, AC-117…AC-122
- Elimina: —

## Dependencias

- show-varios-uid
- cuerpo-sin-citas
- salida-compacta
- tope-de-bytes
- agrupar-por-conversacion

## Decisiones

- **¿Qué comandos aceptan las exclusiones?** (2026-11-28) Solo `search`: en `new`, el cursor saltaría los mensajes excluidos.
- **¿Qué exclusiones se añaden?** (2026-11-28) `--not-from` y `--not-subject`; `--not-to`, `--not-cc` y `--not-text` quedan fuera.
- **¿Dónde se aplican?** (2026-11-28) Con los filtros de metadatos, antes de `--limit`, `--group-by`, `--count` y `--max-bytes`.

## Glosario

- **Filtro de exclusión** (término nuevo, en "Términos generales"): opción de `search` que descarta los mensajes que coinciden con su patrón (`--not-from`, `--not-subject`). Repetirla descarta los que coinciden con cualquiera de sus valores.
- **Filtro positivo** (término nuevo, en "Términos generales"): filtro que deja solo los mensajes que coinciden con él (`--subject`, `--text`, `--from`, `--to`, `--cc`). Repetirlo es AND.

## Conciliación con el PRD

**Tabla: Conciliación con el PRD**

| ID | Contrato | Archivo | Ancla | Qué cambia | Estado |
|---|---|---|---|---|---|
| RC-01 | Modelo de salida de F3 | `01-resumen.md` | después de `` 8. **Plugins en `doctor`:** `` | Punto nuevo, después de los que añaden las unidades de las que depende: `search` descarta mensajes por remitente o por asunto con `--not-from` y `--not-subject` (RF-95). | conciliado |
| RC-02 | Candidatos y acotamiento de `--text` | `06-requisitos-funcionales.md` | RF-15 | Los candidatos excluyen los mensajes descartados por `--not-from` y `--not-subject`, que no cuentan en `scan.candidates`, en `scan.messages_read` ni para `[search].max_scan`, y las exclusiones no son filtros de acotamiento (RF-95). | conciliado |
| RC-03 | Ayuda, skill y README | `06-requisitos-funcionales.md` | RF-73 | `search --help` describe `--not-from` y `--not-subject`; la skill y los README explican las exclusiones, su repetición (se descarta el mensaje que coincide con cualquier valor), que solo existen en `search` y que conviene usar patrones de dominio o de dirección completos (RF-95). | conciliado |
| RC-04 | Filtros de exclusión | `06-requisitos-funcionales.md` | después de RF-89 | RF-95, después de los requisitos que añaden las unidades de las que depende. | conciliado |
| RC-05 | Opciones de `search` | `12.02-search.md` | después de `` `--from PATRÓN` `` | Filas `--not-from PATRÓN` y `--not-subject PATRÓN`: descartan los mensajes cuyo remitente o asunto coincide; repetibles (RF-95). | conciliado |
| RC-06 | Términos de los filtros | `12.02-search.md` | `Términos: en` | En `--not-subject` los términos son AND como en `--subject`, en `--not-from` el valor entero es un patrón; repetir un filtro positivo es AND y repetir una exclusión descarta lo que coincide con cualquiera de sus valores (RF-95). | conciliado |
| RC-07 | Orden de aplicación | `12.02-search.md` | `` Orden de `messages[]`: `` | Las exclusiones se aplican, como la deduplicación, antes de `--limit`, `--group-by`, `--count` y `--max-bytes` (RF-95). | conciliado |
| RC-08 | A2 en la búsqueda | `12.12-precedencia.md` | `5. Búsqueda:` | A2 se aplica también al patrón y al valor de `--not-from` y `--not-subject`, y A4 nunca (RF-95). | conciliado |
| RC-09 | Alcance de los criterios | `20-criterios-aceptacion.md` | `3. **Plugins, adjuntos` | El punto 3 añade los filtros de exclusión a su enumeración y su rango incluye AC-117…AC-122. | conciliado |
| RC-10 | Criterios nuevos | `20-criterios-aceptacion.md` | después de AC-81 | AC-117…AC-122, después de los criterios que añaden las unidades de las que depende. | conciliado |
| RC-11 | Cambios visibles de `3.0.0` | `22-versiones.md` | `` Opciones de `search`, `new` y `show` `` | Añade `--not-from` y `--not-subject` en `search` (RF-95). | conciliado |
| RC-12 | Riesgo de exclusión demasiado amplia | `23-riesgos.md` | después de `Config mal escrita o sin cuentas declaradas` | Fila nueva: un patrón corto de `--not-from` o `--not-subject` descarta casi todo sin que el harness lo note; probabilidad baja, impacto medio; mitigación: la skill y los README recomiendan patrones de dominio o de dirección completos; se acepta que la salida no diga cuántos mensajes se excluyeron (RF-95). | conciliado |
| RC-13 | Ejemplos de invocación | `anexos/E-ejemplos-invocacion.md` | después de `mailquery search --subject "*factura*" --since 2w` | Ejemplo `mailquery search --since 2w --not-from "*@jira.*" --not-subject "[statuspage]"` (RF-95). | conciliado |
| RC-14 | Decisión de arquitectura de los filtros de exclusión | `08-adr.md` | después de ADR-52 | ADR-53, con su motivo y sus alternativas descartadas. | conciliado |

## Documentos consumidores

- README.md: actualizado
- README.es.md: actualizado
- skills/mailquery/SKILL.md: actualizado
- docs/INTERFACES.md: actualizado
- docs/config.example.toml: sin cambio
- docs/recipes/: sin cambio
- docs/security/threat-model.md: sin cambio
- docs/tests/TEST-CATALOG.md: sin cambio
- docs/tests/acceptance-matrix.md: actualizado
- docs/tests/docs-packaging.md: actualizado
- docs/tests/mcp-server.md: actualizado
- docs/tests/outlook-data.md: actualizado
- docs/tests/search.md: actualizado
- docs/tests/cli-config.md: actualizado
- docs/tests/plugin-runtime.md: actualizado

## Checklist de conciliación

**Tabla: Checklist de conciliación**

| ID | Ítem | Cómo se verifica | Estado |
|---|---|---|---|
| CL-01 | Cada fila de "Conciliación con el PRD" está aplicada en su archivo | Revisión fila por fila | cumplido |
| CL-02 | El resto del PRD no cambia | Diff del PRD limitado a los archivos de la tabla (incluido `08-adr.md`), el glosario, el Anexo D, la portada y el historial | cumplido |
| CL-03 | Los IDs de la unidad están creados y eliminados en el PRD, sin huecos ni referencias rotas | `doc_14` | cumplido |
| CL-04 | Las decisiones están en el Anexo D y el glosario está aplicado | Revisión de "Decisiones" y "Glosario" | cumplido |
| CL-05 | Los documentos consumidores están actualizados | Ninguno está `pendiente` | cumplido |
| CL-06 | No quedan textos obsoletos en el PRD ni en los documentos consumidores: "Repetir un flag también es AND" (§12.2 y `docs/INTERFACES.md`); "repeatable flags are AND" (`skills/mailquery/SKILL.md`) | Búsqueda de cada texto | cumplido |
| CL-07 | El defecto registrado está cerrado | Su entrada de `docs/KNOWN-DEFECTS.md` | no aplica |
| CL-08 | La versión del documento, el historial y los próximos IDs libres están al día | Portada e `HISTORIAL.md` | cumplido |
| CL-09 | La suite pasa | Suite completa, con `doc_14` y `doc_15` | cumplido |

## Desviaciones aprobadas

- **DV-01. Vehículo de prueba de `UT-SR-23`.** El núcleo se prueba con el doble de plugin con filas a medida, igual que `UT-SR-21` del plan anterior, y AC-117 y AC-118 se ejercitan además sobre el fixture nativo de Apple Mail con `UT-SR-23.15`; el fixture nativo no tiene jira/hubspot/statuspage ni U+200B. Aprobada por el lead el 2026-11-29 con esa condición.
- **DV-02. Orden del argv del servidor MCP.** `build_argv` emite las opciones en el orden en que el parser las declara, no en el del ejemplo del AC-122; la equivalencia con el CLI se cumple y no se toca `cli.py`. Aprobada por el lead el 2026-11-29.
