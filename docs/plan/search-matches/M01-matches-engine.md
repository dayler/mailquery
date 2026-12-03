# M01 — Motor de contexto de coincidencia (`matches.py`) y rangos de cita (`output.py`)

- **Spec:** `docs/changes/search-matches.md` (contribuye sin completarla solo).
- **Ola / lote:** 1 / 1. **Rama del lote:** `feature/search-matches-batch-1`. **Rama del milestone:** `feature/search-matches-m01`, creada desde el tip de la rama del lote.
- **Commit base:** `7a7a282` (tip de `feature/search-matches-batch-1`). **Línea base de la suite:** 2050 tests, OK (skipped=8), exit 0; log `/tmp/mailquery-plan-logs/search-matches/baseline-suite.log`. Sin fallos conocidos; 8 saltos conocidos.
- **Depende de:** ninguno. **Usado por:** M02.
- **ACs:** AC-135 (comodines, mapeo NFKD/`casefold`, ventana ~80/~120, `hits`), AC-136 (clasificación `in: "body" | "quoted"` alineada con `strip_quoted_text`), AC-137 (modos de URL y bordes sin partir URLs en `matches[].text`).

## Objetivo

Implementar el módulo puro `src/mailquery/matches.py` con localización de coincidencias, mapeo de índices NFKD/`casefold`, conteo de `hits`, ventana de contexto de una línea y clasificación `"body"`/`"quoted"` compartida con `output.strip_quoted_text`, junto con su suite unitaria `UT-SR-26`.

## Alcance

- Añadir `quoted_spans(segments, *, reply_evidence, subject) -> tuple[str, list[tuple[int, int]]]` en `src/mailquery/output.py`, reutilizando la misma lógica de decisión que `strip_quoted_text(..., keep_quoted=False)` (prefijo `forward`, `_removal_flags`, `_carries_forward_mark`, cuerpo remanente no vacío y `_quote_regions`) para devolver el cuerpo completo saneado y los intervalos `(start, end)` de tramos que se omitirían sin `--keep-quoted`.
- Crear `src/mailquery/matches.py` (≤ 800 líneas, ≤ 120 caracteres por línea, ≤ 4 niveles de anidamiento) con:
  - Plegado con mapa de índices carácter a carácter (`fold_with_map(text) -> tuple[str, list[int]]`): aplica NFKD, elimina marcas combinantes (`unicodedata.combining`) y aplica `casefold()`, preservando el índice de origen para cada carácter plegado (incluidos `ß` → `ss`, `ﬁ` → `fi`, diacríticos compuestos/descompuestos).
  - Primitivas compartidas de comodines (`wildcard_to_regex`, `matches`, `fold_text`) que M02 re-exportará desde `search.py`, más `match_regex(pattern)` que recorta `*` iniciales/finales y traduce `*` internos a `.*?` y `?` a `.`.
  - Localización de primera coincidencia y conteo de apariciones no solapadas (`hits >= 1`) sobre el cuerpo completo saneado; manejo seguro del caso borde de patrón compuesto solo por `*` (`D-05`: posición 0, `hits = 1`).
  - Extracción de ventana de contexto: hasta 80 caracteres antes del inicio y hasta 120 después del fin de la primera coincidencia, colapsando saltos de línea y secuencias de espacios a un solo espacio (como `make_snippet`), ajustando extremos a límites de palabra sin recortar la coincidencia ni partir una URL detectada por `output.find_urls`, añadiendo `…` (`U+2026`) solo en extremos omitidos.
  - `build_matches(patterns, full_text, quote_segments, *, reply_evidence, subject, url_mode, internal) -> tuple[list[dict], list[str]]`: devuelve la lista de objetos `{"pattern", "in", "text", "hits"}` (en ese orden de claves y con `text` pasado por `output.render_urls(..., url_mode)`) y la lista de textos crudos de cada ventana antes de A4 (para que M02 los inyecte en `output.count_url_signals`).
- Crear `tests/test_matches_engine.py` con el grupo `UT-SR-26`.

## Fuera de alcance

- Cableado en `search.py`, `cli.py`, validación previa `E_USAGE`, `--group-by`, `--max-bytes`, `W_HIDDEN_CONTENT` y pruebas multi-driver (M02).
- Pruebas del servidor MCP (M03) y documentación (`README.md`, `README.es.md`, `SKILL.md`, `DOC-28`) (M04).

## Ámbito de escritura

- `src/mailquery/matches.py` (nuevo)
- `src/mailquery/output.py` (saldo neto ≤ 0 líneas totales respecto a línea base de 1.931 líneas)
- `tests/test_matches_engine.py` (nuevo, ≤ 1.050 líneas)
- `docs/plan/search-matches/M01-matches-engine.md`
- `docs/plan/search-matches/evidence/M01.md`
- `docs/plan/search-matches/work/M01-handoff.md`
- `docs/plan/search-matches/work/M01-proposals.md`

## Especificación

Rangos de `docs/changes/search-matches.md` en commit `527b0e1`:

- `## Requerimiento` / `### Requerimientos` (`RF-98`, condiciones de elementos, localización/comodines/mapeo, ventana, clasificación `in`, URLs A4/A5): líneas 34–56.
- `## Criterios de aceptación` (`AC-135`, `AC-136`, `AC-137`): líneas 97–106.
- `## Decisiones`: líneas 120–125.

## Puntos de entrada en el código

Commit `527b0e1` (si alguna línea se movió, búscala por nombre):

- `src/mailquery/output.py`: `sanitize_text` (L61), `QuoteSegment` (L167), `plain_text_quotes` (L990), `strip_quoted_text` (L1065), `_removal_flags` (L1101), `_carries_forward_mark` (L1119), `_quote_chars` (L1144), `quoted_marker` (L1226), `_marker_safe_cut` (L1231), `truncate_body` (L1239), `make_snippet` (L1250), `find_urls` (L1464), `render_urls` (L1615).
- `src/mailquery/search.py` (solo lectura de referencia): `wildcard_to_regex` (L314), `matches` (L332), `_fold` (L3313).

## Refactors previos

- **Extracción preservando comportamiento en `src/mailquery/output.py` (`D-03`):** mover `quoted_marker`, `_marker_safe_cut`, `truncate_body` y `make_snippet` (L1226–L1266, ~41 líneas) a `src/mailquery/matches.py` y re-exportarlos en `src/mailquery/output.py` (sin cambiar su firma ni comportamiento), para que añadir `quoted_spans` (~15 líneas) deje `output.py` con ≤ 1.931 líneas totales. Para evitar importaciones circulares, `matches.py` importa el módulo (`from mailquery import output`) y resuelve sus atributos en tiempo de llamada, y `output.py` coloca el `from mailquery.matches import ...` de re-exportación al final del archivo (después de definir `sanitize_text`, `SNIPPET_CHARS`, `_MULTI_SPACE` y `quoted_spans`).

## Decisiones aplicables

- **D-02:** toda la lógica nueva vive en `src/mailquery/matches.py` respetando los límites de `CLAUDE.md`.
- **D-03:** `src/mailquery/output.py` no puede superar su línea base (1.931 líneas totales).
- **D-05:** un patrón compuesto solo por `*` se maneja de forma determinista sin bucles infinitos (posición 0, `hits: 1`).

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Añadir `quoted_spans` en `output.py` con extracción preservando comportamiento (saldo ≤ 0 líneas) | ✅ |
| 2 | Implementar `src/mailquery/matches.py` (plegado con mapa, comodines no codiciosos, `hits`, ventana, bordes URL, A4/A5) | ✅ |
| 3 | Escribir y pasar `UT-SR-26` en `tests/test_matches_engine.py`, ejecutar suite completa, cobertura y escribir evidencia y propuestas | ✅ |

## Tests

Nuevo grupo en `tests/test_matches_engine.py` (próximo ID libre `UT-SR-26`, archivo nuevo ≤ 1.050 líneas):

- `UT-SR-26.01` (P): coincidencia simple y orden exacto de claves `("pattern", "in", "text", "hits")`; `pattern` saneado con A2.
- `UT-SR-26.02` (P): comodines envolventes (`*admin.webcasts.com*`) centran la ventana en la coincidencia real sin absorber la línea.
- `UT-SR-26.03` (P): comodines internos (`portal*webcasts`, `?`) se evalúan de forma no codiciosa (`*?`) y cuentan apariciones no solapadas exactas en `hits`.
- `UT-SR-26.04` (B): mapeo de índices con acentos, diacríticos combinantes y expansiones NFKD/`casefold` (`ß`, `ﬁ`) ubica la ventana en el texto original saneado y cuenta `hits` exactos.
- `UT-SR-26.05` (B): ventana ~80 caracteres antes y ~120 después, colapsando saltos de línea y espacios múltiples en un solo espacio, cortando en límites de palabra sin recortar la coincidencia y con `…` solo en los extremos omitidos (cuerpo corto sin `…`, inicio sin `…` inicial, fin sin `…` final).
- `UT-SR-26.06` (P): múltiples patrones preservan orden, cada uno con su propia ventana y `hits`.
- `UT-SR-26.07` (B): patrón solo de comodines `*` / `**` termina de forma determinista con `hits: 1` sin bucle infinito (`D-05`).
- `UT-SR-26.08` (B): coincidencia en cuerpo con caracteres invisibles (A2) dentro del texto y del patrón se localiza correctamente.
- `UT-SR-26.09` (P): `in: "quoted"` cuando la primera coincidencia cae en un tramo omitido por `strip_quoted_text` (respuesta con cita).
- `UT-SR-26.10` (P): `in: "body"` cuando la coincidencia aparece en texto propio (incluso si también aparece en texto citado posterior).
- `UT-SR-26.11` (P): `in: "body"` en mensaje reenviado (`FW:`/`Fwd:`) y en cuerpo con marca de reenvío donde `strip_quoted_text` conserva el cuerpo íntegro.
- `UT-SR-26.12` (P): `in: "body"`/`"quoted"` en texto plano de driver externo (`internal=False`, `plain_text_quotes`).
- `UT-SR-26.13` (P): modos de URL `neutralize` (defecto), `keep` y `strip` aplicados a `matches[].text`, devolviendo además los textos crudos previos a A4 para señales A5.
- `UT-SR-26.14` (B): una URL que cruza el borde izquierdo o derecho de la ventana no se parte a la mitad.
- `UT-SR-26.15` (P): regresión de `output.strip_quoted_text`, `output.make_snippet` y `output.truncate_body` tras la extracción preservando comportamiento.

Comando unitario: `tests.test_matches_engine` (ver formas por shell en `RULES.md`).

## Documentación

Ninguna (la documentación se actualiza en M04).

## Actualizaciones de spec

En `work/M01-proposals.md`: proponer quitar la marca `[pendiente]` de `UT-SR-26` en `docs/tests/search.md` (registrado en Fase 0), añadir `tests/test_matches_engine.py` en la fila `UT-SR` de `docs/tests/TEST-CATALOG.md` y actualizar `docs/tests/acceptance-matrix.md` para `AC-135`, `AC-136` y `AC-137`.

## Gates

Ver `RULES.md` (formas POSIX y Windows):

- Grupo en solitario: `tests.test_matches_engine` y `tests.test_output` y `tests.test_content`.
- Suite completa dirigida a log (sin nuevos fallos respecto a la línea base).
- Cobertura de `src/mailquery/matches.py,src/mailquery/output.py` ≥ 85 %.
- `git diff --check feature/search-matches-batch-1...HEAD && git diff --stat feature/search-matches-batch-1...HEAD`.
- Conteo de líneas totales de `src/mailquery/output.py` ≤ 1.931 y `src/mailquery/matches.py` ≤ 800.

## Evidencia

La de la sección "Evidencia" de `RULES.md`, más: conteo exacto de líneas totales de `src/mailquery/output.py` antes/después y de `src/mailquery/matches.py`.

## Definition of Done

- `src/mailquery/matches.py` implementado respetando límites de `CLAUDE.md` (≤ 800 líneas, ≤ 120 chars, ≤ 4 anidamiento) y sin citas a documentos/IDs en comentarios.
- `src/mailquery/output.py` ≤ 1.931 líneas totales y todos los tests existentes de `output`/`content` en verde.
- `UT-SR-26.01`…`UT-SR-26.15` en verde; suite completa sin regresiones; cobertura ≥ 85 %.
- `evidence/M01.md` y `work/M01-proposals.md` comprometidos en `feature/search-matches-m01`.

## Registro de progreso

**Tabla: Registro de progreso de M01**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-02 | 1 | `quoted_spans` añadido; `output.py` 1.931 → 1.915 líneas; `make_snippet`, `truncate_body`, `quoted_marker` movidos a `matches.py` y re-exportados. |
| 2026-12-02 | 2 | `matches.py` (335 líneas) con plegado con mapa, comodines no codiciosos, `hits`, ventana y bordes URL. |
| 2026-12-02 | 3 | `UT-SR-26.01`–`.15` en verde; suite `Ran 2065 OK`, cobertura 95,0 % (matches 86,6 %, output 96,1 %); evidencia, propuestas y relevo escritos. Transición propuesta: integrar en lote 1. |
