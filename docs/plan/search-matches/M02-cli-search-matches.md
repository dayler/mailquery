# M02 — Integración de `--matches` en CLI y núcleo de `search`

- **Spec:** `docs/changes/search-matches.md` (contribuye sin completarla solo).
- **Ola / lote:** 2 / 1. **Rama del lote:** `feature/search-matches-batch-1`. **Rama del milestone:** `feature/search-matches-m02`, creada desde el tip de la rama del lote.
- **Commit base:** (entregado por el orquestador al lanzar; cópialo aquí en tu primer commit). **Línea base de la suite:** (entregada por el orquestador al lanzar, con fallos y saltos conocidos; cópiala aquí).
- **Depende de:** M01 (`src/mailquery/matches.py` y `output.quoted_spans`). **Usado por:** M03, M04.
- **ACs:** AC-134, AC-135 (extremo a extremo), AC-136 (extremo a extremo con/sin `--keep-quoted`), AC-137 (`W_HIDDEN_CONTENT` y señales A5 en texto citado), AC-138 (validación previa `E_USAGE`), AC-139 (`--group-by` y `--max-bytes`).

## Objetivo

Exponer `--matches` en `mailquery search`, validar combinaciones inválidas antes de abrir el store e integrar el cálculo de `matches[]` en el núcleo de `search` reutilizando los cuerpos ya escaneados por `--text` sin lecturas adicionales, con las suites `UT-SR-26`, `UT-SR-27` y `UT-SR-28`.

## Alcance

- **CLI (`src/mailquery/cli.py` y `src/mailquery/cli_validation.py`):**
  - Añadir `--matches` (`action="store_true"`) solo a `search_parser` con texto de ayuda literal: `include a context snippet and hit count for each --text match (requires --text; not valid with --count)`.
  - Documentar `--matches` en `_SEARCH_EPILOG` (ejemplo y nota de uso junto a `--text` para evitar `show` por fila o búsquedas repetidas).
  - En la validación previa de `search` en `_main` (antes de crear `home`, leer `config.toml` o abrir cualquier store):
    - `--matches` sin al menos un patrón efectivo en `--text` (tras saneado A2 y `.strip()`, igual que `search._filter_terms`) ⇒ `E_USAGE` (exit 2).
    - `--matches` combinado con `--count` ⇒ `E_USAGE` (exit 2), verificado en su propia rama `if` independiente para mantener sin cambios el mensaje literal existente de `--count` (`"--count cannot be combined with --fields, --group-by, --limit or --max-bytes"`, probado por `UT-GRP-05.04`).
  - Pasar `include_matches=bool(getattr(args, "matches", False))` desde `_execute` a `run_search`.
- **Núcleo (`src/mailquery/search.py`):**
  - Añadir parámetro `include_matches: bool = False` a `run_search`, `_grouped_search` y `_build_messages`.
  - Cuando `include_matches=True`:
    - Reutilizar `_cached_body(row)` (que ya guarda `_body_text`, `_body_quote_segments`, `_body_reply_evidence` y `_body_hidden_chars` de `_scan_bodies`) sin leer ningún cuerpo adicional (`scan.messages_read` idéntico al mismo `search --text` sin `--matches`).
    - Calcular `matches[]` únicamente para las filas efectivamente entregadas (tras deduplicación, `--limit` o límite por grupo).
    - Añadir la clave `matches` al final de cada fila (tras los campos por defecto y `--fields`); sin `--matches`, la clave no aparece; `matches` no es valor válido de `--fields` y `--fields all` no lo incluye.
    - Contar `include_matches` como entrega de contenido del cuerpo para `W_HIDDEN_CONTENT`, incluir los textos crudos de `matches[].text` (antes de A4) en `output.count_url_signals` (cubriendo URLs en texto citado) y entregar `scan_warnings` de cuerpo cuando `include_matches=True`.
    - Operar siempre sobre el cuerpo completo (resultado de `matches[]` idéntico con o sin `--keep-quoted`), funcionar con `--group-by` (`groups[].messages[].matches`) y contabilizar los bytes de `matches[]` en `--max-bytes`.
- **Tests (`tests/test_search_matches.py`):** escribir los grupos `UT-SR-26`, `UT-SR-27` y `UT-SR-28`.

## Fuera de alcance

- Lógica pura de ventanas, mapeo de índices y `quoted_spans` (ya hecha en M01).
- Pruebas del servidor MCP (M03).
- Actualización de `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `DOC-27` (M04).

## Ámbito de escritura

- `src/mailquery/cli_validation.py` (nuevo, ≤ 800 líneas)
- `src/mailquery/cli.py` (saldo neto ≤ 0 líneas totales respecto a línea base de 3.423 líneas)
- `src/mailquery/search.py` (saldo neto ≤ 0 líneas totales respecto a línea base de 3.507 líneas)
- `tests/test_search_matches.py` (nuevo, ≤ 1.050 líneas)
- `docs/plan/search-matches/M02-cli-search-matches.md`
- `docs/plan/search-matches/evidence/M02.md`
- `docs/plan/search-matches/work/M02-handoff.md`
- `docs/plan/search-matches/work/M02-proposals.md`

## Especificación

Rangos de `docs/changes/search-matches.md` en commit `4dcb1a4`:

- `## Requerimiento` / `### Requerimientos` (`RF-98`): líneas 34–56.
- `### Contrato de salida y ayuda`: líneas 58–85.
- `## Criterios de aceptación` (`AC-134`…`AC-139`): líneas 97–110.

## Puntos de entrada en el código

Commit `4dcb1a4` (si alguna línea se movió, búscala por nombre):

- `src/mailquery/cli.py`: `_SEARCH_EPILOG` (L230–L284), `build_parser` sección `search_parser` (L527–L656), `_main` validación previa de `search` (L868–L894), `_execute` (L1778–L1833), `_grouping_selection` (L1912–L1975).
- `src/mailquery/search.py`: `wildcard_to_regex` (L314), `matches` (L332), `run_search` (L585–L832), `_scan_bodies` (L1832–L1872), `_content_fields` (L2010–L2067), `_build_messages` (L2143–L2227), `_grouped_search` (L2239–L2369), `_message_payload` (L2690–L2715), `_cached_body` (L2924–L2942), `_filter_terms` (L3147–L3170), `_fold` (L3313–L3323).
- `src/mailquery/matches.py` (de M01): `build_matches`, `wildcard_to_regex`, `matches`, `fold_text`.

## Refactors previos

- **Extracción preservando comportamiento en `src/mailquery/search.py` (`D-03`):** delegar `wildcard_to_regex`, `matches` y `_fold` (L314–L350 y L3313–L3323, ~48 líneas) a `src/mailquery/matches.py` manteniendo re-exportaciones en `search.py`, para que el cableado de `include_matches` (~25 líneas) deje `search.py` con ≤ 3.507 líneas totales.
- **Extracción preservando comportamiento en `src/mailquery/cli.py` (`D-03`):** mover `_grouping_selection` (L1912–L1975, ~64 líneas) a `src/mailquery/cli_validation.py` y añadir allí la validación previa de `--matches` (sin `--text` efectivo y con `--count` en una rama `if` separada para no modificar el mensaje existente verificado por `UT-GRP-05.04`), para que añadir `--matches` y su epílogo en `cli.py` deje `cli.py` con ≤ 3.423 líneas totales.

## Decisiones aplicables

- **D-02 / D-03:** `cli.py` ≤ 3.423 líneas totales y `search.py` ≤ 3.507 líneas totales; `cli_validation.py` ≤ 800 líneas.
- **D-04:** los tests nuevos van en `tests/test_search_matches.py` (≤ 1.050 líneas), sin tocar `tests/test_search.py`.

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Extraer `_grouping_selection` + validación previa de `--matches` a `cli_validation.py` y añadir `--matches` y ayuda en `cli.py` | ⚪ |
| 2 | Delegar `wildcard_to_regex`/`matches`/`_fold` en `search.py` y cablear `include_matches` en `run_search`, `_grouped_search`, `_build_messages`, `_content_fields` y `_message_payload` | ⚪ |
| 3 | Escribir y pasar `UT-SR-26`, `UT-SR-27` y `UT-SR-28` en `tests/test_search_matches.py`, ejecutar suite completa, cobertura y escribir evidencia y propuestas | ⚪ |

## Tests

Nuevos grupos en `tests/test_search_matches.py` (≤ 1.050 líneas; reutilizando los fixtures/dobles existentes de Apple Mail, Outlook y plugin):

- **Grupo `UT-SR-26` (AC-134, AC-135, AC-136):**
  - `.01` (P): Apple Mail — `search --since 2mo --text ... --matches` devuelve `matches` al final de cada fila (tras campos por defecto y `--fields`) con `pattern`, `in`, `text`, `hits`.
  - `.02` (P): Outlook (doble) — mismo contrato y formato de `matches[]`.
  - `.03` (P): Plugin externo (doble) — mismo contrato sin cambios en el protocolo de drivers.
  - `.04` (P): múltiples `--text` preservan orden en `matches[]`, cada uno con su ventana y `hits`; una invocación mixta con valores vacíos o invisibles junto a patrones efectivos (`--text "" --text "\u200b" --text "foo" --matches`) tiene éxito y devuelve en `matches[]` solo los patrones efectivos en su orden.
  - `.05` (P): `scan.messages_read` con `--matches` es idéntico al mismo `search --text` sin `--matches` (sin lecturas adicionales) y no calcula ventanas sobre filas excluidas por `--limit`.
  - `.06` (N): sin `--matches`, la clave `matches` no aparece en las filas.
  - `.07` (P): patrón con comodines (`*...*`, `a*b`) y caracteres NFKD/`casefold` (`ß`, `ﬁ`, acentos) extremo a extremo.
  - `.08` (P): respuesta con coincidencia solo en cita ⇒ `in: "quoted"`; mensaje propio o reenviado `FW:` ⇒ `in: "body"`; resultado de `matches` idéntico con y sin `--keep-quoted`.
- **Grupo `UT-SR-27` (AC-137, AC-139):**
  - `.01` (P): URLs en `matches[].text` respetan `neutralize` (defecto), `[content].url_display = "keep"` y `"strip"` / `--strip-links`, sin partir URLs en los bordes.
  - `.02` (P): `--matches` en mensaje HTML con contenido oculto emite `W_HIDDEN_CONTENT` aunque no se pida `--fields snippet`/`body`.
  - `.03` (P): URL presente en `matches[].text` dentro de texto citado dispara los warnings de señales de enlaces (A5), incluso sin `--keep-quoted`.
  - `.04` (P): `search --text ... --matches` preserva el orden de resultados y no altera qué mensajes coinciden respecto a sin `--matches`.
  - `.05` (P): `--group-by` + `--matches` añade `matches` a cada fila de `groups[].messages[]`.
  - `.06` (B): `--max-bytes` contabiliza el tamaño UTF-8 de `matches[]` y recorta filas completas antes de exceder el presupuesto.
- **Grupo `UT-SR-28` (AC-138):**
  - `.01` (N): `search --since 1w --matches` sin `--text` ⇒ `E_USAGE` (exit 2) sin abrir store ni crear home.
  - `.02` (N): `search --since 1w --text "" --matches` y `--text "\u200b" --matches` ⇒ `E_USAGE` (exit 2) sin abrir store.
  - `.03` (N): `search --since 1w --text foo --matches --count` ⇒ `E_USAGE` (exit 2) sin abrir store.
  - `.04` (N): pasar `--matches` a `new`, `show`, `attachment`, `mailboxes` y `doctor` ⇒ `E_USAGE` (exit 2).
  - `.05` (N): `--fields match` y `--fields matches` ⇒ `E_USAGE` (exit 2).
  - `.06` (N): `search --since 1w --fields all` (y con `--text` sin `--matches`) no incluye la clave `matches`.
  - `.07` (P): `search --help` incluye la opción `--matches` con el texto literal del contrato.

Comando unitario: `tests.test_search_matches`.

## Documentación

Solo texto de ayuda y epílogo de `search` en `src/mailquery/cli.py`. `README.md`, `README.es.md` y `SKILL.md` pertenecen a M04.

## Actualizaciones de spec

En `work/M02-proposals.md`: proponer quitar la marca `[pendiente]` de `UT-SR-26`, `UT-SR-27` y `UT-SR-28` en `docs/tests/search.md` (registrados en Fase 0), añadir `tests/test_search_matches.py` en la fila `UT-SR` de `docs/tests/TEST-CATALOG.md` y actualizar `docs/tests/acceptance-matrix.md` (`AC-134`…`AC-139`). La transición de las filas `RC-01`…`RC-09` de `SPEC` a `implementado` la ejecuta el orquestador en conjunto en Fase 3 Cierre.

## Gates

Ver `RULES.md`:

- Grupos en solitario: `tests.test_search_matches`, `tests.test_search`, `tests.test_group_count`, `tests.test_fields`, `tests.test_content_wiring`, `tests.test_readonly`.
- Suite completa dirigida a log (sin nuevos fallos respecto a la línea base).
- Cobertura de `src/mailquery/cli_validation.py,src/mailquery/search.py,src/mailquery/cli.py` ≥ 85 %.
- `git diff --check feature/search-matches-batch-1...HEAD && git diff --stat feature/search-matches-batch-1...HEAD`.
- Conteo de líneas totales: `src/mailquery/cli.py` ≤ 3.423, `src/mailquery/search.py` ≤ 3.507, `src/mailquery/cli_validation.py` ≤ 800.

## Evidencia

La de `RULES.md`, más: conteo de líneas totales antes/después de `cli.py` y `search.py`, y salida de `test_readonly.py`.

## Definition of Done

- `--matches` cableado en CLI y núcleo de `search` cumpliendo AC-134…AC-139 (salvo MCP y docs).
- `cli.py` ≤ 3.423 y `search.py` ≤ 3.507 líneas totales; `cli_validation.py` ≤ 800 líneas.
- `UT-SR-26`, `UT-SR-27`, `UT-SR-28` y suite completa en verde; cobertura ≥ 85 %.
- `evidence/M02.md` y `work/M02-proposals.md` comprometidos en `feature/search-matches-m02`.

## Registro de progreso

**Tabla: Registro de progreso de M02**

| Fecha | Fase | Nota |
|---|---|---|
