# Solicitudes de mejora (feature requests)

Estado: **9 solicitudes registradas** (FR-01 salida de errores, FR-02 payload verboso, FR-03 dónde se aplica `--limit`, FR-04 test frágil con el id de corrida, FR-05 test frágil por el home real compartido, FR-06 falta check automático de límites de código en gate/CI, FR-07 auditoría y refactor de archivos grandes, FR-08 rendimiento de `--text` en Outlook, FR-09 propiedades nulas y colecciones vacías en JSON). Ninguna es un defecto: el comportamiento actual es intencional, corregirlo cambiaría un contrato, o es una idea de mejora evaluada y documentada para no perderla. Todas esperan una decisión del dueño y ninguna está comprometida para implementación. Los defectos del producto viven en [KNOWN-DEFECTS](KNOWN-DEFECTS.md); este documento no cambia el PRD: [PRD](prd/00-indice.md) describe el comportamiento actual.

> **Nota de procedencia.** Estas entradas estaban registradas en `KNOWN-DEFECTS.md` bajo los prefijos `OBS-` (observaciones), `PROP-` (propuestas) y, en un caso, `BUG-37` (estado "Observado": una propuesta de cambio de contrato anotada como defecto). Eran lo mismo —mejoras que no son bugs— así que se unificaron bajo un solo prefijo `FR-` (feature request) y se separaron en este documento. La columna **Antes** de cada entrada conserva el identificador original para no perder la trazabilidad.

**Tabla: Índice de solicitudes**

| ID | Antes | Título | Estado | Registrado |
|----|-------|--------|--------|------------|
| FR-01 | OBS-01 | `stderr` repite el error que ya va en el JSON de `stdout` | Registrada, pendiente de decisión | 2026-11-16 |
| FR-02 | OBS-02 | JSON verboso por defecto: en mensajes cortos el sobre supera al contenido | Parcialmente resuelta (2026-12-04): #1–#4 resueltos; #5 y #7 pendientes | 2026-11-16 |
| FR-03 | OBS-03 | `--limit` se aplica en el núcleo después de recibir todas las filas de cada driver; un plugin remoto no recibe el límite | Verificada (2026-12-04), pendiente de decisión (prioridad baja) | 2026-11-18 |
| FR-04 | OBS-04 | `UT-ATC-08.02` falla cuando el id de corrida del log contiene el literal que prohíbe | Registrada, pendiente de corrección | 2026-11-29 |
| FR-05 | OBS-05 | `test_smoke` falla si otra suite escribe en el `~/.mailquery` real durante la corrida | Registrada, pendiente de decisión | 2026-11-29 |
| FR-06 | OBS-06 | Falta check automático en gate/CI para los límites de código fuente (`CLAUDE.md`) | Registrada, pendiente de implementación | 2026-12-01 |
| FR-07 | OBS-07 | Auditoría y refactor de archivos Python que superan los límites de `CLAUDE.md` | Registrada, pendiente de planificación | 2026-12-01 |
| FR-08 | PROP-01 | Optimización de rendimiento de `--text` en Outlook (propuesta 3) | Propuesta registrada (sin implementar) | 2026-12-01 |
| FR-09 | BUG-37 | Las respuestas JSON incluyen propiedades nulas y colecciones vacías | Registrada (antes "Observado"), pendiente de decisión | 2026-11-18 |

---

## FR-01 — `stderr` repite el error que ya va en el JSON de `stdout`

**Antes:** OBS-01. **Registrado:** 2026-11-16, por decisión del dueño.

**Comportamiento esperado:** el CLI documenta un JSON único en `stdout` y "un resumen corto
del error a `stderr`". Para una persona en una terminal es correcto: la línea legible es la
de `stderr` y el JSON queda para la tubería.

**Comportamiento observado (medido el 2026-11-16, `--count` con `--limit`):**

| Por fallo | Bytes |
|---|---|
| `stdout` (JSON de error) | 229 |
| `stderr` (`code: message` + `hint`) | 152 |
| **total** | **381** |

En un harness que captura ambos flujos y los entrega al modelo —como esta sesión— el mismo
texto entra dos veces: **40 % de sobre por error**, 1.143 bytes en las tres llamadas
fallidas de la tarea del 2026-11-15 (≈300 tokens, 1,2 % del total consumido). No afecta al
resultado, solo al coste.

**Origen (re-auditoría 2026-12-04):** `_report_error` en `src/mailquery/cli.py:3177-3182`: escribe el payload con
`write_json` y después repite `code`, `message` y `hint` en `stderr`, sin comprobar `isatty()` y sin bandera para silenciarlo. Es deliberado
(docstring: "Write the error JSON and the human summary"), no un descuido.

**Opciones de remediación (el dueño decide):**

1. **No cambiar el código y documentarlo** en el skill: "los errores salen dos veces: JSON en `stdout` y resumen en `stderr`; ignora el resumen si ya leíste el JSON". Coste cero, pero el 40 % permanece.
2. **Silenciar el resumen cuando `stdout` no es un TTY** (`sys.stdout.isatty()`): conserva la experiencia humana y elimina la duplicación en el harness. Riesgo bajo, pero cambia el contrato para scripts que hoy leen solo `stderr`.
3. **Bandera `--quiet-errors` o variable de entorno**: control explícito, a costa de ampliar la superficie del CLI.

Recomendación: opción 2, con un caso `UT-ERR-…` que verifique que con `stdout` redirigido
`stderr` queda vacío y que con TTY conserva el resumen.

**Criterios de aceptación (condicionales a la opción que elija el dueño).** Mientras no se
elija una opción, esta entrada no tiene AC única: hoy el comportamiento coincide con el
contrato declarado (terminal). Al decidir, se activa la fila correspondiente y la entrada se
cierra con su prueba.

| AC | Opción elegida | Criterio verificable | Prueba |
|----|----------------|----------------------|--------|
| AC-FR-01.1 | 1 — solo documentar | `SKILL.md` advierte que el error sale dos veces (JSON en `stdout`, resumen en `stderr`) y que el agente lea solo uno | `DOC-11.06` |
| AC-FR-01.2 | 2 — silenciar sin TTY | Con `stdout` redirigido a archivo, `stderr` = 0 bytes y el JSON íntegro en `stdout` (229 bytes, misma clave `error.code`); con TTY, `stderr` conserva las dos líneas (`code: message` y `hint`) | `UT-ERR-01`, `UT-ERR-02` |
| AC-FR-01.3 | 3 — `--quiet-errors` / env | La bandera elimina `stderr` por completo, `stdout` mantiene el JSON único, y `search -h` … `show -h` documentan la bandera | `UT-ERR-03`, `DOC-11.07` |
| AC-FR-01.4 | cualquiera | La opción elegida queda anotada en esta entrada (estado "Cerrada" + fecha) y `pytest -k "DOC_10 or DOC_11 or ERR"` sigue en verde | suite |

Nota: no se recomienda la opción 3 para este caso; amplía el contrato para ahorrar 152 bytes
por error, cuando la opción 2 resuelve lo mismo sin superficie nueva.

**Nota de alcance:** la otra observación de la revisión —`--include-mailbox` con una carpeta
existente pero vacía, que se suma en silencio— ya quedó registrada como
[BUG-03](KNOWN-DEFECTS.md) Síntoma 3 (decisión pendiente entre documentarla o avisar) y no se
duplica aquí.

---

## FR-02 — JSON verboso por defecto: en mensajes cortos el sobre supera al contenido

**Antes:** OBS-02. **Registrado:** 2026-11-16, por decisión del dueño, tras auditar los
payloads de la tarea del 2026-11-15 (10 `show` + 1 `search`).

**Comportamiento esperado:** el payload está dimensionado para su uso real. Un mensaje corto
—un OTP, un aviso de dos líneas— no debería costar más de veinte veces su contenido en
caracteres, ni pagar en cada respuesta campos que solo sirven para depurar.

**Evidencia medida (2026-11-16, `mailquery` 3.0.0).** Reparto de los 10 `show` (26.279 chars). **Nota de re-auditoría (2026-12-04):** esta medición corresponde a los defaults de `show` previos a la salida compacta; con la fila mínima actual, `headers`, `source`, `to`, `cc` y `message_id` ya no se entregan sin `--fields` (hallazgos #1–#4 resueltos).

| Campo | chars | % |
|---|---|---|
| `body_text` | 10.544 | 40,1 % |
| `mailbox` (cuenta + carpeta + url) | 2.555 | 9,7 % |
| `headers` | 2.406 | 9,2 % |
| `source` (ruta absoluta `.emlx`) | 1.889 | 7,2 % |
| `content_notice` | 1.580 | 6,0 % |
| `to` | 765 | 2,9 % |
| `message_id` | 557 | 2,1 % |
| `from` | 512 | 1,9 % |
| resto (fechas, flags, wrapper) | 5.471 | 20,9 % |

En `search` (24 filas, 16.993 chars), `mailbox` ocupa **5.681 (33 %)**: repite `account.uuid`,
`label` y `email` en cada fila, y el `url` repite el uuid otra vez.

**Curva del sobre** (mismo `show` real, `body_text` sustituido por un OTP de 83 chars):

| Cuerpo | Payload | Sobre | Ahorro con T1 |
|---|---|---|---|
| 83 | 1.935 | **95 %** | −53 % |
| 300 | 2.152 | 83 % | −47 % |
| 1.050 | 2.902 | 59 % | −35 % |
| 20.000 | 21.852 | 7 % | −5 % |

Descomposición de ese payload de 1.935 chars: valores 1.097 + nombres de claves 221 +
formato/estructura 420 + cabecera (`ok`, `command`, `generated_at`, `content_notice`,
`warnings`) 197. El contenido útil son 83 chars (4,3 %).

**Hallazgos y remediación:**

| # | Hallazgo | Ahorro medido | Remediación |
|---|---|---|---|
| 1 | Indentación de 2 espacios | 21 % en `search`, 18 % en un `show` corto | **Resuelto (2026-11-29):** `--compact` (RF-93) deja el JSON en una sola línea; pretty-print solo cuando `stdout` es TTY queda descartado |
| 2 | `headers` duplica `from`/`to`/`cc`/`subject`/`date_sent`/`message_id` (253 vs 259 chars) | 9,2 % | **Resuelto (verificado 2026-12-04):** `show` sin `--fields` ya no entrega `headers`; la fila mínima es `uid, subject, from, date_received, body_text, body_truncated, quoted_chars, attachments` (`SHOW_DEFAULT_FIELDS`, `search.py:196-206`) |
| 3 | `source` publica la ruta absoluta del `.emlx` | 7,2 % | **Resuelto (verificado 2026-12-04):** `source` tampoco está en la fila mínima de `show`; solo se entrega con `--fields source` |
| 4 | `mailbox` repite la cuenta en cada fila | 33 % de las filas de `search` | **Resuelto (2026-11-29):** `mailbox` como cadena `"<etiqueta>/<path>"` (RF-92); el mapa `mailboxes` por respuesta queda descartado |
| 5 | `content_notice` de 156 chars fijos (re-medido el 2026-12-04) | 8,2 % de un payload corto | recortar a ≤80 chars sin cambiar el mensaje |
| 6 | Flags en su valor por defecto (`is_flagged`, `partial`, `readable`, `body_truncated`, `attachments: []`) | ~1 % | **no compensa**: rompe la lectura directa y gana poco |
| 7 | Bloque `scan` (~120 chars) | — | `--stats` opt-in |

**Descartado a propósito:** el nivel "defaults dispersos" (omitir todo campo en su valor por
defecto) aporta +1 % sobre el nivel 1 y obliga a cada consumidor a asumir "ausente = default".
El nivel "fila mínima en `show`" **ya existe** (`--fields body_text`); el problema es que no se
usa, y su causa está en [BUG-02](KNOWN-DEFECTS.md), no en el esquema.

**Impacto:** la tarea del 2026-11-15 pagó ~14.400 tokens en 11 payloads, de los que ~8.600 eran
sobre; con el nivel 1 habría pagado ~8.800. Con 20 OTP al día el sobre solo son ~20.400 chars
(~5.700 tokens) que no aportan nada.

**Nota de seguridad:** `source` no es solo peso: incluye `/Users/<usuario>/Library/Mail/V10/<uuid>/…`
en cada respuesta, es decir, expone el nombre de la cuenta del sistema, el home y la estructura
del store. El argumento de privacidad es independiente del de tamaño.

**Criterios de aceptación (nivel 1; el dueño decide si aplica parte o todo):**

| AC | Criterio verificable | Prueba |
|----|----------------------|--------|
| AC-FR-02.1 | **Cumplido (2026-11-29, RF-93):** `--compact` deja el JSON en una sola línea, semánticamente idéntico (`json.loads` igual); en un `search` de 20 filas ahorra ≥15 % | `UT-JSON-01`, `UT-JSON-02` |
| AC-FR-02.2 | **Cumplido (verificado 2026-12-04):** `headers` ausente por defecto; `--fields headers` devuelve el bloque | `UT-JSON-03` |
| AC-FR-02.3 | **Cumplido (verificado 2026-12-04):** `source` ausente por defecto; solo `--fields source` lo devuelve | `UT-JSON-04` |
| AC-FR-02.4 | **Descartado (2026-11-29):** resuelto por RF-92 con `mailbox` como cadena `"<etiqueta>/<path>"`; el mapa por respuesta quedó descartado (contradecía el hallazgo #4) | `UT-JSON-05` |
| AC-FR-02.5 | `content_notice` ≤80 chars, sigue apareciendo en `search`/`new`/`show`/`attachment` y sigue ausente en `errors`, `doctor` y `mailboxes` | `DOC-12.01`, `UT-JSON-06` |
| AC-FR-02.6 | `scan` solo aparece con `--stats` (si se aprueba el punto 7) | `UT-JSON-07` |
| AC-FR-02.7 | El cambio de contrato queda en `INTERFACES.md` y el PRD con nota de versión, y `pytest -k "FLD or DOC or JSON"` en verde | suite |

---

## FR-03 — `--limit` se aplica en el núcleo después de recibir todas las filas de cada driver; un plugin remoto no recibe el límite

**Antes:** OBS-03. **Registrado:** 2026-11-18, por decisión del dueño. **Prioridad:** baja.
**Estado:** **verificada el 2026-12-04** —la pregunta de la entrada está respondida; queda
pendiente solo la decisión del dueño (documentar el comportamiento o pasar el límite al driver).

**Pregunta (respondida):** si `search`/`new` aplican `--limit` sobre lo que ya devolvió cada
driver (el driver entrega todas las coincidencias y el núcleo recorta), o si el núcleo pasa el
límite al driver para que corte en el origen.

**Confirmado (re-auditoría 2026-12-04):**

- `MailBackend.query()` (`src/mailquery/backends/base.py:250-260`) no recibe `limit`: solo `mailbox_ids`, filtros y `order`.
- `src/mailquery/search.py:740` (`search`) y `932-934` (`new`): `page = merged[:limit]`, sobre la lista ya mezclada de todos los drivers.
- `src/mailquery/plugins/api.py` no menciona ningún parámetro de límite.
- `scan` de una captura real en Outlook (`--since 1w --limit 5`): `candidates: 101`,
  `messages_read: 5`. El filtrado por metadatos recorre todos los candidatos y solo se abren los
  mensajes devueltos. Con `--text`, 1.829 cuerpos leídos en 14,6 s con `--limit 20`: el límite no
  corta el escaneo.

**Por qué importa:**

- Drivers locales (`apple_mail`, `outlook`): recorrer todos los candidatos es barato en modo
  metadatos (SQLite / `GetTable`), y el total ya está calculado (lo usa `W_RESULTS_TRUNCATED`).
  En `--text` el coste es real (~8 ms por cuerpo).
- Plugins remotos (p. ej. un conector Graph): si el contrato exige devolver todas las
  coincidencias, el plugin pagina el origen completo (una petición HTTP por página) para que el
  núcleo se quede con `N`. `--limit` no ahorraría nada.
- La ordenación global entre varios drivers necesita los candidatos de todos, pero bastan los
  `N` primeros de cada uno (orden descendente por `date_received`), no todos.

**Qué quedó por medir:** solo el punto 3 original —la medición con un driver de prueba que
cuente filas entregadas frente a filas emitidas—, y solo si la decisión va por la opción 2. Los
puntos 1 y 2 (recorrido y firmas) quedaron cubiertos por la confirmación de arriba.

**Opciones, si se confirma (el dueño decide):**

1. Documentar el comportamiento en `INTERFACES.md` y no cambiar nada.
2. Pasar `limit + 1` y el orden al driver para que corte en el origen; el núcleo sigue mezclando
   y recortando. `truncated` se mantiene (basta con una fila de más) y el total exacto deja de
   ser gratis: solo se informa cuando el driver lo conoce sin coste adicional.

**Relación:** propuesta descartada de exponer el total de una lista como campo `total`, porque
dejaría de ser gratis con la opción 2.

---

## FR-04 — `UT-ATC-08.02` falla cuando el id de corrida del log contiene el literal que prohíbe

**Antes:** OBS-04. **Registrado:** 2026-11-29, durante la implementación de `tope-de-bytes`
(ajeno a esa unidad).

**Síntoma:** `UT-ATC-08.02` (`tests/test_cli.py:3470-3484`) comprueba que el log de `attachment` no contiene datos del usuario y
prohíbe literales como `83143`, cotejándolos contra el texto completo del log **sin filtrar el campo `run=`** (verificado el 2026-12-04). El formato del log incluye `run=%(run_id)s`, y `logging_setup`
genera ese id con `uuid.uuid4().hex[:12]`, así que una corrida cuyo id contenga el literal
prohibido falla sin ningún defecto en el código. Ocurrió una vez en la matriz de Windows
(Python 3.11) del PR #26 con el id `7e83143e5d04`; la re-ejecución del job pasó.

**Por qué no se corrige en esa unidad:** el test y el formato del log no son de su alcance; el
fallo es probabilístico (del orden de 10⁻⁴ por corrida) y no afecta al producto.

**Opciones de remediación (el dueño decide):**

1. **Filtrar el id de corrida antes de comprobar:** quitar del texto la línea o el campo `run=`
   (o `run=\S+`) y después buscar los literales prohibidos. Cambio de tres líneas en el test.
2. **Buscar con un patrón que no cruce el campo:** comprobar los literales solo fuera del valor
   de `run=`.
3. **Fijar el id de corrida en el test** por inyección, para que sea determinista.

Recomendación: opción 1.

---

## FR-05 — `test_smoke` falla cuando otra suite escribe en el `~/.mailquery` real durante la corrida

**Antes:** OBS-05. **Registrado:** 2026-11-29, durante la implementación de `filtros-de-exclusion`
(ajeno a esa unidad).

**Síntoma:** `test_smoke_new_07_within_p95_budget` y `test_smoke_new_10_doctor_failures` comparan
instantáneas del `~/.mailquery` real y fallan cuando el `mtime` de `~/.mailquery/tmp` cambia entre
dos lecturas. Ocurrió dos veces al correr dos suites del lote en paralelo (15:05, 15:06:20 y
15:08:23); con los demás worktrees inactivos la misma suite da `OK (skipped=8)`.

**Causa:** los grupos SMOKE usan el home real del usuario y otro proceso (otra suite o un
`mailquery` en curso) escribe en `~/.mailquery/tmp` mientras el test compara la instantánea.
`_snapshot` (`tests/test_smoke.py:112-123`) recorre `rglob("*")` registrando tamaño y `mtime`
de cada archivo, **sin excluir `tmp/`**, y la comparación contra el home real está en
`test_smoke.py:150` y `:393` (verificado el 2026-12-04).

**Instrucción operativa:** ejecutar la suite completa en serie, sin otras suites ni comandos
`mailquery` en paralelo; una corrida aislada es la referencia válida.

**Opciones de fondo (el dueño decide):**

1. Ignorar `tmp/` en la instantánea de `_snapshot`: no es estado del producto.
2. Comparar hashes del contenido en lugar de `mtime`.

**Relación con otras entradas:** misma familia que FR-04: un test frágil por un valor que cambia
entre corridas, no por un defecto del producto.

---

## FR-06 — Falta check automático en gate/CI para los límites de código fuente (`CLAUDE.md`)

**Antes:** OBS-06. **Registrado:** 2026-12-01, por decisión del dueño.

**Observación:** `CLAUDE.md` (§`Source code limits`) fija límites duros para archivos `*.py` en
`src/` (`800` / `1.050` líneas) y `tests/` (`1.050` / `2.100` líneas), máximo `120` caracteres por
línea y máximo `4` niveles de anidamiento. Mientras exista solo como regla textual, los agentes
pueden incumplir límites numéricos por descuido (especialmente longitud de línea y conteo final
de archivos).

**Pendiente:** hace falta un check automático en el gate/CI (un script Python chico que valide
líneas por archivo, 120 caracteres y profundidad AST sobre los archivos tocados en el diff).

**Relación con otras entradas:** complementa FR-07 (auditoría y refactor de los archivos que hoy
superan los límites).

---

## FR-07 — Auditoría y refactor de archivos Python que superan los límites de `CLAUDE.md`

**Antes:** OBS-07. **Registrado:** 2026-12-01, por decisión del dueño.

**Observación:** Al incorporar `CLAUDE.md` (§`Source code limits`), existen **11 archivos en `src/`** sobre el tope de 800 líneas (5 por encima de 1.050) y **18 archivos en `tests/`** sobre el tope de 1.050 líneas (7 por encima de 2.100).

**Tabla: Archivos que superan el límite duro (medido el 2026-12-01; re-medido el 2026-12-04)**

| Ámbito | Archivos sobre el límite | Principales casos (líneas, 2026-12-04) |
|---|---|---|
| `src/` (>800) | 11 | `search.py` (3.386), `cli.py` (3.328), `backends/outlook.py` (2.408), `output.py` (1.915), `config.py` (1.240), `backends/apple_mail.py` (1.026), `attachments/engine.py` (975), `emlx.py` (958), `backends/outlook_com.py` (892), `plugins/api.py` (876), `store.py` (855) |
| `tests/` (>1.050) | 18 | `test_outlook.py` (7.774), `test_cli.py` (4.567), `test_search.py` (3.878), `test_integration.py` (2.928), `fakes/outlook.py` (2.580), `test_content_wiring.py` (2.173), `test_attachments.py` (2.130), `test_mcp_server.py` (1.989), `test_group_count.py` (1.833), `test_plugins.py` (1.802), `test_config.py` (1.699), `test_multidriver.py` (1.596), `fixtures/make_fixtures.py` (1.523), `test_fields.py` (1.483), `test_smoke.py` (1.317), `test_content.py` (1.210), `test_state.py` (1.176), `test_changes_structure.py` (1.057) |

**Pendiente:** auditar estos archivos (código muerto, duplicación, longitud de línea >120 y anidamiento >4) y refactorizarlos por responsabilidad en módulos/subpaquetes más pequeños.

**Relación con otras entradas:** complementa FR-06 (check automático en gate/CI).

---

## FR-08 — Optimización de rendimiento de `--text` en Outlook (propuesta 3)

**Antes:** PROP-01. **Registrado:** 2026-12-01, por decisión del dueño. **Estado:** propuesta
registrada, pendiente de cerrar [BUG-40](KNOWN-DEFECTS.md) (que absorbió BUG-27) antes de
evaluar implementación.

**Alcance e impacto:**

- Optimización exclusiva de **latencia** en `search --text` sobre Outlook clásico (Windows). **Ahorro directo de tokens: 0** (el JSON devuelto no cambia).
- En Apple Mail (macOS), `search --text` ya tarda ~133 ms desde disco local, por lo que el Paso 2 no aporta valor relevante allí.

**Tabla: Impacto estimado en latencia (Outlook clásico, ~500–644 candidatos)**

| Etapa | 1ª corrida | 2ª+ corrida (misma ventana) | Ahorro de tokens |
|-------|------------|-----------------------------|------------------|
| Base actual (antes de BUG-40) | ~13 s | ~13 s | 0 |
| Tras cerrar BUG-40 | ~6–7 s | ~6–7 s | 0 |
| + Paso 1 (sin caché) | ~4–5 s | ~4–5 s | 0 |
| + Paso 2 (`cache_body_text` en SQLite) | ~4–5 s (+10–30 ms escritura) | ~1,5–2 s | 0 |

**Orden de ejecución acordado (secuencial):**

1. Cerrar BUG-40 (incluye el ex BUG-27) primero.
2. Implementar **Paso 1** (coordinado con BUG-29) y medir en condiciones reales.
3. Con números reales, decidir si vale la pena implementar **Paso 2**.

**Paso 1 — Optimizaciones sin estado (prioridad inmediata si se decide abordar; funciones verificadas el 2026-12-04):**

- Diferir `_transport_headers` (`PR_TRANSPORT_MESSAGE_HEADERS` + `HeaderParser`, `outlook.py:2260`) y `_reply_evidence(item)` (`outlook.py:2233`) en `OutlookBackend.load_snippet` (`outlook.py:1370`) / `_load_body(row, details=False)` (`outlook.py:1292`), ejecutándolos solo para los mensajes ganadores en `_build_messages` (`src/mailquery/search.py`) vía `load_headers`.
- Saltar `_build_segments` durante el escaneo `--text` usando `_HtmlTextExtractor.text()` (`src/mailquery/output.py:693` y `846`), recomputando segmentos solo para los ganadores cuando se solicita `snippet` o `body`.

**Paso 2 — Caché de cuerpos `cache_body_text` en `~/.mailquery/db/cache.db` (condicional a mediciones del Paso 1):**

- **Propiedad y clave:** el núcleo gestiona `cache.db` para todos los drivers (sin SQLite en Apple Mail ni plugins). Clave `(driver, short_id, seq)` con `FOREIGN KEY (driver, short_id, seq) REFERENCES cache_native_ids (driver, short_id, seq) ON DELETE CASCADE`; antes de insertar, el núcleo asegura la existencia de la fila en `cache_native_ids`.
- **Versionado de esquema:** política pre-release sin migraciones — subir `FORMAT_VERSION`, borrar y recrear `cache.db`.
- **Esquema:**

```sql
CREATE TABLE cache_body_text (
    driver TEXT NOT NULL,
    short_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    cached_at INTEGER NOT NULL,      -- timestamp para caducidad por TTL
    date_received INTEGER NOT NULL,  -- para poda por antigüedad
    body_text TEXT NOT NULL,         -- texto sanitizado (truncado a MAX_CACHE_BODY_CHARS)
    PRIMARY KEY (driver, short_id, seq),
    FOREIGN KEY (driver, short_id, seq)
        REFERENCES cache_native_ids (driver, short_id, seq)
        ON DELETE CASCADE
);
CREATE INDEX cache_body_text_received ON cache_body_text (date_received);
```

- **Caducidad / invalidación:** TTL sobre `cached_at` (sin `LastModificationTime` ni cambios al protocolo de drivers); si expiró, se relee en vivo y se sobrescribe. Valor exacto del TTL (≥24 h, probablemente días/semanas) por evaluar y medir. Solo cachear mensajes con `readable=True` (nunca items solo-cabecera / `W_BODY_NOT_LOCAL`).
- **Contenido y límite de tamaño (recomendado):** guardar `body_text` sanitizado (no `folded_text`; `_fold()` se aplica en memoria durante `--text`), truncado al guardar por encima de `MAX_CACHE_BODY_CHARS` (tope por definir, p. ej. 64 KB / 100 KB) para acotar memoria y disco.
- **Métricas y configuración:** `scan.messages_read` conserva su semántica actual (lecturas en vivo al cliente); sin nuevos campos JSON. Configurable mediante `body_cache` en `config.toml`, habilitado (`true`) por defecto. Poda vía `mailquery cache prune --older-than <duración>` y reporte de tamaño en `doctor`.

**Relación con otras entradas:** depende de [BUG-40](KNOWN-DEFECTS.md) (incluye el ex BUG-27); el Paso 1 se coordina con [BUG-29](KNOWN-DEFECTS.md).

---

## FR-09 — Las respuestas JSON incluyen propiedades nulas y colecciones vacías

**Antes:** BUG-37 (estado "Observado" en `KNOWN-DEFECTS.md`). **Registrado:** 2026-11-18, por decisión del dueño. **Reclasificada el 2026-12-04:** es una propuesta de cambio de contrato, no un defecto —la serialización actual es deliberada—, así que vive aquí y no en el registro de defectos. **Estado:** pendiente de decisión; hasta entonces no se implementa ni cambia el contrato.

**Propuesta:** en toda la aplicación, ninguna respuesta JSON incluye una propiedad cuyo valor sea `null`, una lista vacía (`[]`), un objeto vacío (`{}`) o una cadena vacía (`""`). La regla se aplica a cualquier nivel: raíz, objetos anidados y elementos de listas. Una propiedad ausente significa "sin valor" o "vacía".

**Comportamiento actual (2026-11-18, `mailquery` 3.0.0a1, Windows/Outlook):** en 35 capturas reales, las propiedades nulas o vacías aparecen así:

**Tabla: Propiedades nulas o vacías en 35 capturas reales**

| Propiedad | Valor | Apariciones | Comandos |
|---|---|---|---|
| `warnings` | `[]` | 13 | todos los de éxito |
| `hint` | `null` | 6 | `search`, `new` |
| `excluded_stores[].path` | `null` | 4 | `mailboxes` |
| `plugins` | `[]` | 2 | `doctor` |
| `cursor.previous`, `cursor.current` | `null` | 2 cada una | `new --peek` (primera corrida) |
| `message.attachments[].cached_path` | `null` | 2 | `show` |
| `message.source.emlx_path` | `null` | 2 | `show` (siempre `null` en Windows) |
| `checks`, `not_evaluated` | `[]` | 1 cada una | `doctor --json --failures` sin fallos |
| `messages` | `[]` | 1 | `search` sin resultados |

`cc: []` y `attachments: []` aparecen en las mismas condiciones en mensajes sin copia o sin adjuntos. `command` nunca está vacío: el ejemplo `command: ""` no ocurre.

**Impacto medido:** omitirlas reduce el JSON minificado un 0,5 % en el total de las capturas, pero en respuestas cortas la reducción es mayor: 44 % en `doctor --json --failures` sin fallos (131 → 73 B), 6 % en `new --peek` y 5 % en `search` sin resultados. El valor principal es de forma: el consumidor no recibe claves que no aportan información.

**Origen (verificado el 2026-12-04):** `src/mailquery/output.py:1907-1910` (`write_json` → `serialize_json_line` → `dumps_json`): serializa el payload tal como lo construye cada comando, sin filtrar valores vacíos.

**Alcance:** no cubre `false` ni `0`, que siguen siendo valores (`truncated: false`, `count: 0`).

**Ejemplo:** `doctor --json --failures` sin fallos hoy entrega `checks`, `not_evaluated`, `plugins` y `warnings` vacíos (131 B minificado). Con la regla queda `{"ok":true,"command":"doctor","generated_at":"…"}` (73 B). El dueño observó que, aun así, es demasiado texto para "todo bien". Quitar también `command` y `generated_at` dejaría `{"ok":true}` (11 B), pero eso cambia la envoltura común de todas las respuestas y queda fuera de esta solicitud.

**Riesgos:**

- **Contrato de salida:** es un cambio incompatible. Un consumidor que hoy lee `payload["warnings"]` o `payload["messages"]` sin valor por defecto falla con `KeyError`. Afecta al skill, a scripts de terceros y a los plugins que comparan la salida.
- **Ausencia ambigua:** hoy "ausente" puede significar "no pedido con `--fields`" (por ejemplo `cc` fuera de la fila mínima). Con la regla, `cc` ausente también significa "sin copia". El consumidor ya no distingue "no lo pedí" de "está vacío" sin recordar qué pidió. Lo mismo con `headers` o `attachments` en `show --fields`.
- **`null` con significado:** algunos `null` son información, no vacío: `cursor.previous: null` es "primera corrida" y `cached_path: null` es "todavía no extraído". Omitirlos obliga a documentar qué significa cada ausencia, propiedad por propiedad.
- **Esquema y validación:** cada propiedad pasa a ser opcional en `INTERFACES.md`, el PRD y en cualquier esquema JSON; el contrato pierde la garantía de forma fija que hoy permite leer la salida sin comprobaciones.
- **Pruebas:** todos los goldens de `tests/fixtures/expected/` (macOS y Outlook) cambian; las pruebas que comparan claves exactas deben reescribirse.
- **Plugins:** la regla debe aplicarse en el núcleo al serializar (`write_json`), no en cada driver, para que un plugin externo no pueda saltársela.

**Conflictos con otras entradas:**

- **FR-02 hallazgo 6** descartó omitir valores por defecto (≈1 % de ahorro y "obliga a cada consumidor a asumir ausente = default"). Esta solicitud lo contradice para `null`, colecciones y cadenas vacías; si se aprueba, FR-02 #6 debe actualizarse.
- **[BUG-05](KNOWN-DEFECTS.md)** añade `recipients_truncated` y `to_count` solo cuando hay recorte; es coherente con esta regla.
- **[BUG-07](KNOWN-DEFECTS.md)** (forma de `--count` y `--group-by`): si `messages` puede omitirse, la forma de cada modo debe quedar definida por las claves presentes, no por `messages: []`.
- **[BUG-33](KNOWN-DEFECTS.md)** (avisos de contenido en `warnings[]`): con la regla, `warnings` desaparece en la mayoría de las respuestas; la decisión sobre dónde van los avisos de cada mensaje debe tomarse junto con esta.

**Alternativas a evaluar:** (1) aplicar la regla completa; (2) aplicarla solo a las colecciones de la envoltura (`warnings`, `plugins`, `checks`, `not_evaluated`) y conservar los `null` con significado; (3) no aplicarla y reducir el sobre con salida minificada sin TTY (FR-02 #1), que ahorra más (10–44 %) sin cambiar el contrato.
