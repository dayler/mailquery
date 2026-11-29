# M01 — Motor de exclusiones y CLI de `search`

- **Unidad:** `docs/changes/filtros-de-exclusion.md` (contribuye sin completarla sola).
- **Oleada / lote:** 1 / 1. **Rama del lote:** `feature/filtros-de-exclusion-lote-1`. **Rama del milestone:** `feature/filtros-de-exclusion-m01`, creada desde el tip del lote.
- **Commit base:** `2315619` (`docs(plan): prepare phase 0 for the exclusion filters unit`). **Línea base de la suite:** 1960 tests, `OK (skipped=8)`, 0 fallos en `develop` (`2c68a4c`); el intérprete es el del venv del checkout principal.
- **Depende de:** —. **Lo usan:** M02, M03, M04.
- **ACs:** AC-117 (Apple Mail), AC-118, AC-119, AC-120 (Apple Mail), AC-121, AC-122 (CLI y `search --help`).

## Objetivo

Añadir `--not-from` y `--not-subject` al subcomando `search` y aplicar las exclusiones en el núcleo antes de contar candidatos, leer cuerpos o destinatarios, deduplicar, agrupar, contar o aplicar límites.

## Alcance

- Añadir los campos `not_from: tuple[str, ...] = ()` y `not_subject: tuple[str, ...] = ()` a `Filters` en `src/mailquery/search.py`.
- Aplicar `--not-subject` y `--not-from` en `_apply_pattern_filters`, antes de `_filter_recipients` y antes de `candidates += len(rows)` en `run_search`:
  - `--not-from`: cada valor no vacío tras A2 (`output.sanitize_text(...).strip()`) es un patrón único; excluye si algún patrón coincide con `_sender_haystack(row)` vía `matches()`.
  - `--not-subject`: cada valor se sanea con A2 y se parte por espacios en una tupla de términos (descartando valores vacíos); excluye si alguna tupla cumple `_matches_all_terms(group, row["subject"])` (AND dentro del valor, OR entre valores repetidos).
  - Ni `--not-from` ni `--not-subject` entran en `_require_bounded_scan`.
- Añadir `--not-from` y `--not-subject` solo al parser de `search` en `src/mailquery/cli.py`, con `action="append"`, `metavar="PATTERN"` y los textos literales de "Ayuda" de la unidad; pasarlos en `_build_filters`.
- Actualizar `_SEARCH_EPILOG` en `src/mailquery/cli.py` para distinguir repetición en filtros positivos (AND) y en filtros de exclusión (descarta cualquier coincidencia), y añadir un ejemplo con exclusiones; actualizar `UT-ATC-09.04` en `tests/test_cli.py`.
- Implementar los grupos `UT-SR-23` (`tests/test_search.py`) y `UT-CLI-21` (`tests/test_cli.py`).

## Fuera de alcance

- Tests específicos de Outlook y plugins (M02).
- Tests de `tools/list` y `tools/call` del servidor MCP (M03).
- `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md` y tests `DOC-` (M04).
- Edición de `docs/tests/`, `docs/changes/` y `docs/prd/` (orquestador; proponer cambios en `work/M01-propuestas.md`).

## Alcance de escritura

- `src/mailquery/search.py`
- `src/mailquery/cli.py`
- `tests/test_search.py`
- `tests/test_cli.py`
- `docs/plan/filtros-de-exclusion/M01-motor-cli.md`
- `docs/plan/filtros-de-exclusion/work/M01-evidencia.md`
- `docs/plan/filtros-de-exclusion/work/M01-propuestas.md`
- `docs/plan/filtros-de-exclusion/work/M01-handoff.md`

## Especificación

Rangos de `docs/changes/filtros-de-exclusion.md` en el commit `cff21c8`:

- `### Lo que no cambia` y `### Requerimientos` (RF-95): líneas 45–73.
- `### Ejemplos` y `### Ayuda`: líneas 75–110.
- `## Criterios de aceptación` (AC-117 a AC-122): líneas 131–147.

## Puntos de entrada en el código

En el commit `cff21c8` (si las líneas se movieron, localizar por nombre):

- `src/mailquery/search.py`: `Filters` (L195), `matches` (L297), `run_search` (L550, aplicación de filtros L655–L667), `_require_bounded_scan` (L1532), `_apply_pattern_filters` (L1629), `_filter_terms` (L2815), `_matches_all_terms` (L2840), `_sender_haystack` (L2851).
- `src/mailquery/cli.py`: `_SEARCH_EPILOG` (L218), `build_parser` / `search_parser` (L487–L522), `_build_filters` (L1704).
- `tests/test_cli.py`: `test_ut_atc_09_04_help_has_no_retired_wording` (L399).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04.** En `--not-subject`, cada valor es un grupo AND de términos separados por espacios y repetir la opción descarta si coincide cualquier valor (OR entre valores, AND dentro de cada valor). No aplanar todos los valores con `_filter_terms(..., split=True)`. En `--not-from`, cada valor no vacío es un patrón único y repetir la opción descarta si coincide cualquiera.
- **D-05.** Actualizar `_SEARCH_EPILOG` para distinguir filtros positivos (repetir es AND) y filtros de exclusión (`--not-from`, `--not-subject`: repetir descarta cualquier coincidencia), y actualizar `UT-ATC-09.04` en el mismo milestone.
- **D-06.** Aplicar las exclusiones dentro de `_apply_pattern_filters`, antes de `_filter_recipients` y antes de `candidates += len(rows)`. `_require_bounded_scan` no incluye `not_from` ni `not_subject`.

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Añadir `not_from`/`not_subject` a `Filters` y aplicar exclusiones en `_apply_pattern_filters` (`src/mailquery/search.py`) | 🟢 |
| 2 | Añadir `--not-from`/`--not-subject`, `_build_filters` y `_SEARCH_EPILOG` en `src/mailquery/cli.py` | 🟢 |
| 3 | Escribir `UT-SR-23` (`tests/test_search.py`), `UT-CLI-21` y actualizar `UT-ATC-09.04` (`tests/test_cli.py`) | 🟢 |
| 4 | Gates locales, cobertura, `work/M01-evidencia.md` y `work/M01-propuestas.md` | 🟢 |

## Tests

IDs confirmados en la fase 0 (D-10): `UT-SR-23` y `UT-CLI-21` (los provisionales `UT-SR-18` y `UT-CLI-16` estaban ocupados por `show-varios-uid`).

- **`UT-SR-23` (`tests/test_search.py`, catálogo `docs/tests/search.md`, requisitos RF-95, RF-15; comando `-k ut_sr_23`):**
  - `.01` (P, AC-117): `--not-from` subcadena y comodines (`--not-from JIRA`, `--not-from "*@hubspot.*"`), sin distinguir mayúsculas ni acentos, sobre nombre visible y dirección.
  - `.02` (P, AC-117): `--not-from a --not-from b` descarta ambos (OR); `--not-from "Salazar, Ariel"` es un solo patrón.
  - `.03` (P, AC-117): `--from example --not-from jira` devuelve solo los de `example` no excluidos; `--from jira --not-from jira` devuelve 0.
  - `.04` (P, AC-118): `--not-subject "weekly report"` descarta asuntos con ambos términos y mantiene los que solo tienen uno.
  - `.05` (P, AC-118): `--not-subject "jira*" --not-subject statuspage` descarta cualquiera de los dos (OR); con `--not-subject "weekly report" --not-subject statuspage` no se aplana en AND.
  - `.06` (P, AC-118): asunto con carácter invisible (U+200B) dentro de `statuspage` se descarta (A2).
  - `.07` (P, AC-119): con 10 mensajes y 4 excluidos: `--limit 3` devuelve 3 no excluidos; sin límite devuelve 6 (`count: 6`); `--count` devuelve `count: 6`.
  - `.08` (P, AC-119): `--group-by from` sin grupos de remitentes excluidos y suma de `count` igual a 6; con `--limit` < 6, `W_RESULTS_TRUNCATED` cuenta solo los no excluidos que faltan.
  - `.09` (P, AC-119): con `--max-bytes`, el corte opera sobre las filas no excluidas.
  - `.10` (B, AC-119): cuando todas las filas quedan excluidas, `count: 0`, `hint` de RF-76 y exit 0.
  - `.11` (N, AC-120): `search --text factura --not-from jira` sin otro filtro y con solo INBOX en el alcance ⇒ `E_UNBOUNDED_SCAN`.
  - `.12` (P, AC-120): `search --text factura --since 2w --not-from jira` no lee el cuerpo de los excluidos; `scan.candidates` y `scan.messages_read` no los cuentan.
  - `.13` (B, AC-120): con `[search].max_scan` menor que los candidatos sin exclusión y ≥ los candidatos con exclusión, no da `E_SCAN_TOO_LARGE`.
  - `.14` (B, AC-121): `--not-from ""`, `--not-subject "   "` y `--not-from "\u200b"` devuelven los mismos mensajes que sin esas opciones, con exit 0.
  - `.15` (P, AC-117, AC-118): añadido en la revisión; sobre el fixture nativo de Apple Mail, `--not-from` descarta por dirección y nombre visible, `--not-subject` por términos AND y la combinación con `--from` conserva el AND.
- **`UT-CLI-21` (`tests/test_cli.py`, catálogo `docs/tests/cli-config.md`, requisitos RF-95, RF-73; comando `-k ut_cli_21`):**
  - `.01` (N, AC-122): `new --not-from x`, `new --not-subject x`, `show --not-from x <uid>`, `attachment <uid> --all --not-from x`, `mailboxes --not-from x` y `doctor --not-from x` devuelven `E_USAGE` (exit 2).
  - `.02` (P, AC-122 / RF-73): `search --help` contiene literalmente los textos de "Ayuda" de `--not-from` y `--not-subject`.
- **Test existente a actualizar:** `UT-ATC-09.04` (`tests/test_cli.py`) según D-05.

## Documentación

Solo los textos de ayuda de `search` en `src/mailquery/cli.py`.

## Actualizaciones de la unidad

Proponer en `work/M01-propuestas.md`:

- Filas de conciliación a las que contribuye: RC-02, RC-03 (parte `search --help`), RC-04, RC-05, RC-06, RC-07, RC-08.
- Quitar `[pendiente]` de `UT-SR-23` y `UT-CLI-21` y `[por actualizar]` de `UT-ATC-09.04` en `docs/tests/`.
- Marcar `docs/tests/search.md` como `actualizado` en "Documentos consumidores" cuando el orquestador aplique la marca.

## Gates

Comandos de `REGLAS.md` para:

- `-k ut_sr_23`, `-k ut_cli_21`, `-k ut_atc_09_04`, `-k test_tc_03`.
- Suite completa y cobertura sobre `src/mailquery/search.py,src/mailquery/cli.py`.
- `git diff --check <base del lote>` y `git diff --stat <base del lote>`.

## Datos de evidencia cruda

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: salida de `search --help` para `--not-from` y `--not-subject` confirmando coincidencia literal con la unidad.

## Definición de terminado

- Todas las fases de M01 en 🟢.
- `UT-SR-23`, `UT-CLI-21`, `UT-ATC-09.04` y `-k test_tc_03` verdes; suite completa sin fallos nuevos frente a la línea base.
- Sin comentarios con IDs ni citas a documentos en `src/`.
- `work/M01-evidencia.md` y `work/M01-propuestas.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M01**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1–4 | Cerrado con la suite completa verde (`1976 tests`, `OK (skipped=8)`), `UT-SR-23`, `UT-CLI-21`, `UT-ATC-09.04` y `test_tc_03` verdes, cobertura `cli.py` 92.8 % y `search.py` 95.1 %. |
