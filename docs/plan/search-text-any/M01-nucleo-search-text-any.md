# M01 — Núcleo de `--text-any` en `search`

- **Especificación:** `docs/changes/search-text-any.md` (contribuye sin completarla en solitario).
- **Ola / lote:** 1 / 1. **Rama de lote:** `feature/search-text-any-batch-1`. **Rama de milestone:** `feature/search-text-any-m01`, creada desde el tip de la rama de lote.
- **Commit base:** `f8d1eb1` (tip de `feature/search-text-any-batch-1`). **Línea base de suite:** 2013 tests, OK (skipped=8), exit 0; sin fallos conocidos (`/tmp/mailquery-plan-logs/search-text-any/baseline-suite.log`).
- **Depende de:** —. **Usado por:** M02.
- **ACs:** AC-129, AC-130, AC-131, AC-132.

## Objetivo

Implementar el filtro disyuntivo `text_any` en el núcleo de `search` (`Filters`, `run_search`, `_scan_bodies`, `_content_flags` y `_scan_too_large`) en una sola pasada de lectura de cuerpos, con cobertura automatizada en `UT-SR-25`.

## Alcance

- Refactor previo preservador de comportamiento: extraer los helpers puros de filtros y límite de escaneo a `src/mailquery/search_filters.py` para que `src/mailquery/search.py` (3,507 líneas, legacy) no crezca.
- Añadir `text_any: tuple[str, ...] = ()` a `Filters`.
- Normalizar `text_any_terms = _filter_terms(filters.text_any)` (aplicando A2 y descartando vacíos, espacios o solo invisibles) y activar `mode = "text"` y `cached_bodies = True` cuando `text_terms` o `text_any_terms` no estén vacíos.
- Incluir `"--text-any"` en `_content_flags()` cuando `text_any_terms` no esté vacío y hacer que `_scan_too_large()` use `_flag_names(content_flags)` en ambas ramas (`opens_recipients` verdadero y falso) para nombrar `--text-any` (y `--text`/`--to`/`--cc` si también se pasaron).
- Extender `_scan_bodies()` para aceptar `any_terms: Sequence[str] = ()` y evaluar en la misma pasada por candidato: todos los `terms` (`AND`) si existen, y al menos uno de `any_terms` (`OR`) si existen, leyendo cada candidato como mucho una vez y rechazando cuerpos no disponibles o no legibles.
- Añadir la suite `UT-SR-25` en `tests/test_search_text_any.py` cubriendo Apple Mail (fixture nativo), Outlook (doble) y un plugin externo.

## Fuera de alcance

- Opción `--text-any` en `cli.py`, ayuda `search --help` y parámetro MCP `text_any` (M02).
- `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `DOC-27` (M03).
- Edición directa de `docs/changes/search-text-any.md`, `docs/tests/*` y `docs/prd/*` (orquestador).

## Alcance de escritura

- `src/mailquery/search.py`
- `src/mailquery/search_filters.py` (nuevo, ≤ 800 líneas)
- `tests/test_search_text_any.py` (nuevo, ≤ 1,050 líneas)
- `docs/plan/search-text-any/M01-nucleo-search-text-any.md`
- `docs/plan/search-text-any/evidence/M01.md`
- `docs/plan/search-text-any/work/M01-handoff.md`
- `docs/plan/search-text-any/work/M01-proposals.md`

## Especificación

Rangos de `docs/changes/search-text-any.md` (unidad aprobada):

- `### Requerimientos` (`RF-97`, condiciones de semántica, OR/AND, vacíos, una sola pasada, `max_scan`, interacciones y plataformas): líneas 35–49.
- `## Criterios de aceptación` (`AC-129` a `AC-132`): líneas 73–82.

## Puntos de entrada en el código

Referencias en `src/mailquery/search.py` al commit `4dcb1a4` (reubicar por nombre de función si la línea cambió):

- `Filters` (dataclass): líneas 227–245.
- `_WILDCARD_SPLIT`, `wildcard_to_regex`, `matches`: líneas 224 y 314–350.
- `run_search` (`text_terms`, `mode`, `content_flags`, `max_scan`, `_scan_bodies`, `cached_bodies`): líneas 630–785.
- `_content_flags`, `_flag_names`, `_scan_too_large`: líneas 1677–1716.
- `_apply_pattern_filters`: líneas 1748–1801.
- `_scan_bodies`: líneas 1832–1872.
- `_filter_terms`, `_matches_all_terms`, `_not_subject_groups`: líneas 3147–3189; `_fold`: línea 3313.

## Refactors previos

- Extraer a `src/mailquery/search_filters.py` las funciones puras `_WILDCARD_SPLIT`, `_fold`, `wildcard_to_regex`, `matches`, `_filter_terms`, `_matches_all_terms`, `_not_subject_groups`, `_content_flags`, `_flag_names` y `_scan_too_large` (más la nueva `_matches_any_term`), importándolas y re-exportándolas en `src/mailquery/search.py` para evitar imports circulares y no romper imports directos en `tests/`.
- Justificación: `src/mailquery/search.py` tiene 3,507 líneas (por encima del tope legacy de `CLAUDE.md`) y no debe crecer. Estrictamente preservador de comportamiento; `search.py` debe quedar con ≤ 3,507 líneas tras M01.

## Decisiones aplicables

- **D-02:** extraer helpers puros a `src/mailquery/search_filters.py` para que `src/mailquery/search.py` no crezca.
- **D-03:** crear `tests/test_search_text_any.py` en lugar de añadir casos a `tests/test_search.py` (3,880 líneas).
- **D-05:** unificar `_scan_too_large()` para usar `_flag_names(content_flags)` tanto con `opens_recipients=False` como con `opens_recipients=True`.

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Refactor previo: crear `src/mailquery/search_filters.py`, re-exportar en `src/mailquery/search.py` y verificar que `test_search.py` pasa sin regresiones | ✅ |
| 2 | Implementar `Filters.text_any`, `text_any_terms`, `mode`/`cached_bodies`, `_content_flags`, `_scan_too_large` y `_scan_bodies` (AND + OR en una pasada) | ✅ |
| 3 | Escribir `tests/test_search_text_any.py` (`UT-SR-25.01`…`UT-SR-25.13`) y validar uno a uno | ✅ |
| 4 | Compuerta final: suite completa, cobertura de módulos tocados, verificación de líneas y diff, evidencia en `evidence/M01.md` y propuestas en `work/M01-proposals.md` | ✅ |

## Tests

Grupo nuevo **`UT-SR-25`** (siguiente libre tras `UT-SR-24`) en `tests/test_search_text_any.py`:

- `UT-SR-25.01` (P, AC-129): `--text-any` con dos patrones (`password`, `contrase`) devuelve mensajes con uno, otro o ambos en una sola pasada (`scan.mode == "text"`, `scan.messages_read` ≤ candidatos, contador de lecturas del loader ≤ 1 por candidato).
- `UT-SR-25.02` (P, AC-129): subcadena, comodines `*`/`?`, sin anclar, insensible a mayúsculas/acentos (NFKD), A2 (caracteres invisibles) y HTML visible, con paridad exacta con `--text`; A3 por la misma ruta de cuerpo que `--text` (el texto citado lo cubre la suite de `--text`), sin A4.
- `UT-SR-25.03` (P, AC-129): comportamiento idéntico sobre el doble de Outlook (Windows) en una sola pasada.
- `UT-SR-25.04` (P, AC-129): comportamiento idéntico con un driver de plugin externo en una sola pasada.
- `UT-SR-25.05` (P, AC-130): combinación `text=("admin.webcasts.com",)` + `text_any=("password", "contrase", "login")` exige todos los de `text` y al menos uno de `text_any`; descarta los que solo cumplen uno de los dos grupos.
- `UT-SR-25.06` (P, AC-130): coherencia con `--count`, `--group-by` y deduplicación (se aplica antes de deduplicar, agrupar y contar).
- `UT-SR-25.07` (P, AC-130): coherencia con `--limit` y `--max-bytes` (corte sobre los ya filtrados, con `cached_bodies=True` evitando relectura al renderizar `snippet`/`body`).
- `UT-SR-25.08` (B, AC-131): `text_any=("",)` / `("   ",)` / `("\u200b",)` se ignoran sin leer cuerpos (`scan.mode == "metadata"`, `scan.messages_read == 0`).
- `UT-SR-25.09` (B, AC-131): `text_any=("", "login")` filtra por `"login"` (`scan.mode == "text"`).
- `UT-SR-25.10` (N, AC-131): mensaje con cuerpo `available=False` o `readable=False` no coincide con `text_any`.
- `UT-SR-25.11` (N, AC-132): candidatos > `[search].max_scan` con solo `text_any` ⇒ `E_SCAN_TOO_LARGE` (exit 4) nombrando `--text-any` y sin leer cuerpos (tanto `opens_recipients=False` como `True`).
- `UT-SR-25.12` (N, AC-132): candidatos > `[search].max_scan` combinando `text` + `text_any` (y `--to`/`--cc` cuando abren ítems) ⇒ `E_SCAN_TOO_LARGE` nombrando todas las banderas activas sin leer cuerpos.
- `UT-SR-25.13` (B, AC-132): mensajes descartados por `--not-from` o `--not-subject` no cuentan contra `max_scan` ni se leen sus cuerpos.

Comandos de ejecución (ver `REGLAS.md` para macOS/Linux vs Windows):
- Caso puntual: `python -B -m unittest discover -s tests -t . -k ut_sr_25_01`
- Grupo completo: `python -B -m unittest discover -s tests -t . -k ut_sr_25`

## Documentación

Ninguna (la documentación consumidora es de M03 y la ayuda CLI es de M02).

## Actualizaciones de especificación (propuestas)

En `docs/plan/search-text-any/work/M01-proposals.md`, proponer al orquestador:
- Avance de filas `RC-02`, `RC-03`, `RC-04`, `RC-07`, `RC-08` (parte AC-129..AC-132) de `docs/changes/search-text-any.md`.
- Entrada de `UT-SR-25` en `docs/tests/search.md`, actualización de fila `UT-SR` en `docs/tests/TEST-CATALOG.md` (añadiendo `tests/test_search_text_any.py`) y filas de `AC-129`…`AC-132` en `docs/tests/acceptance-matrix.md`.

## Compuertas

- `python -B -m unittest discover -s tests -t . -k ut_sr_25`
- Suite completa y cobertura sobre `src/mailquery/search.py,src/mailquery/search_filters.py` (≥ 85 %, según `REGLAS.md`).
- `git diff --check feature/search-text-any-batch-1...HEAD`
- Conteo de líneas: `src/mailquery/search.py` ≤ 3,507; `src/mailquery/search_filters.py` ≤ 800; `tests/test_search_text_any.py` ≤ 1,050.

## Evidencia

La indicada en la sección «Evidencia» de `REGLAS.md`, más: conteo exacto de líneas de `search.py`, `search_filters.py` y `test_search_text_any.py`, y verificación de que `search.py` no creció.

## Definición de Hecho

- `src/mailquery/search_filters.py` creado y `src/mailquery/search.py` ≤ 3,507 líneas.
- `UT-SR-25.01`…`UT-SR-25.13` pasan en solitario y en la suite completa sin fallos nuevos frente a la línea base.
- Cobertura de `search.py` y `search_filters.py` ≥ 85 %; ningún comentario en `src/` cita documentos ni IDs.
- `evidence/M01.md` y `work/M01-proposals.md` cometidos en `feature/search-text-any-m01`.

## Registro de progreso

**Tabla: Registro de progreso de M01**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-02 | 1 | `search_filters.py` creado y re-exportado; `tests.test_search` en solitario: 176 tests, OK. |
| 2026-12-02 | 2 | `Filters.text_any`, `mode`/`cached_bodies` con AND+OR en una pasada y `_scan_too_large` unificado. |
| 2026-12-02 | 3 | `tests/test_search_text_any.py` con `UT-SR-25.01`…`UT-SR-25.13`: 13 tests, OK. |
| 2026-12-02 | 4 | Suite completa 2026 tests, OK (skipped=9), exit 0; cobertura `search.py` 94.3 % y `search_filters.py` 96.6 %; `git diff --check` OK; `search.py` 3393 líneas. |
