# M01 — CLI, medición UTF-8 y `--max-bytes` en `search` y `new`

- **Unidad:** `docs/changes/tope-de-bytes.md` (contribuye sin completarla sola).
- **Oleada / lote:** 1 / 1. **Rama del lote:** `feature/tope-de-bytes-lote-1`. **Rama del milestone:** `feature/tope-de-bytes-m01`, creada desde el tip del lote.
- **Directorio de logs:** `../mailquery-logs/tope-de-bytes/M01/`.
- **Commit base:** `7cad7ed` (tip de `feature/tope-de-bytes-lote-1` al lanzar; cópialo en tu primer commit). **Línea base de la suite:** 1922 tests, `OK (skipped=8)`, sin fallos ni saltos nuevos, medida en `develop` `e2b87e5`.
- **Depende de:** —. **Lo usan:** M02, M03, M04.
- **ACs:** AC-110 (macOS CLI y `--compact`), AC-111, AC-112, AC-113, AC-115 (`search`, `--group-by`, `new`), AC-116 (CLI y `--help`), AC-52.

## Objetivo

Añadir `--max-bytes N` a los parsers y la validación previa de `search`, `new` y `show`, incorporar la medición exacta en bytes UTF-8 sobre la cadena JSON definitiva (indentada o `--compact`) e implementar el corte por bytes en `search` (plano y `--group-by`) y `new`.

## Alcance

- **Medición y envoltorio en `src/mailquery/output.py` (D-04):**
  - Extraer/exponer `build_success_envelope(command, payload, *, generated_at=None)` (mismo orden de claves, `content_notice` y saneado de `warnings[]` que `_success_payload` en `cli.py`), `serialize_json_line(envelope, *, compact=False) -> str` (`dumps_json(..., compact=compact) + "\n"`) y `json_utf8_size(envelope, *, compact=False) -> int`.
- **CLI y validación previa en `src/mailquery/cli.py` (D-06):**
  - Añadir `--max-bytes` (`type=int`, `metavar="N"`) únicamente a `search`, `new` y `show` con el texto literal de "Ayuda" de la unidad.
  - Actualizar `_SEARCH_EPILOG` (`--count` no combinable con `--fields`, `--group-by`, `--limit` o `--max-bytes`, más nota sobre `--max-bytes`), `_NEW_EPILOG` y `_SHOW_EPILOG`.
  - Definir `MAX_BYTES_MIN = 4096` y `MAX_BYTES_MAX = 10_000_000`, y validar el rango en `_validate_max_bytes` con mensaje literal `invalid --max-bytes <v>: expected 4096 to 10000000` y hint `use --max-bytes between 4096 and 10000000 bytes`.
  - Actualizar `_grouping_selection` para rechazar `--count` junto con `--max-bytes` con el mensaje literal `--count cannot be combined with --fields, --group-by, --limit or --max-bytes` y el hint `use --count alone, or drop it to list the messages`.
  - Aplicar en `_main()`, antes de crear `~/.mailquery`, leer `config.toml` o abrir el cliente, el orden exacto de validación previa de RF-94:
    - `search`: `--fields` → claves de `--group-by` → exclusiones de `--count` (incluido `--max-bytes`) → rango de `--limit` con `--group-by` → rango de `--max-bytes`;
    - `new`: `--fields` → rango de `--max-bytes`;
    - `show`: `--fields` → rango de `--max-bytes` → número de uids (≤ 50) → formato de cada uid.
  - Pasar `max_bytes`, `compact` y `generated_at` (fijado una sola vez para que la cadena medida y la escrita en `stdout` sean idénticas) desde `_run_command` / `_execute` a `run_search`, `run_new` y `run_show`.
- **Corte por bytes en `src/mailquery/search.py` (D-04, D-05, D-07):**
  - Conservar los warnings por fila en `_build_messages` (o helper auxiliar) para descartar warnings de filas/grupos omitidos por `--max-bytes` y pasar solo las filas entregadas a `_notify_printed_messages`.
  - **`run_search` (plano):** sobre `page` acotada por `--limit`, fijar `generated_at` y `scan` antes de medir; buscar el mayor prefijo `k` (`1 <= k <= len(page)`) que quepa en `max_bytes`. Si `k < len(page)`:
    - Con `date_received` no nulo: si `page[k]` comparte segundo (`_date_key`) con `page[k - 1]`, retroceder `k` antes de ese segundo; si retroceder dejaría `k == 0`, entregar entero el bloque del primer segundo de `page` aunque supere `max_bytes`.
    - Con `date_received is None`: cortar fila a fila sin retroceder (al menos 1) y `hint = "raise --max-bytes, reduce --fields or narrow the filters"`.
    - Con `date_received` no nulo: `hint = f"pass --until {last_date_iso} to continue, or raise --max-bytes / narrow the filters"`.
    - `truncated = True`, `count = k`, `warnings` incluye `W_RESULTS_TRUNCATED: <n> more message(s) omitted by --max-bytes` (`<n> = len(merged) - k`) tras los warnings de alcance y antes de los de mensaje.
    - Si `--max-bytes` no omite ninguna fila de `page`, conservar `truncated`, `warnings[]` y `hint` de RF-14.
  - **`_grouped_search`:** sobre los grupos ya armados (≤ 50), elegir el mayor prefijo `g` (`1 <= g <= len(payload_groups)`) que quepa en `max_bytes`. Mantener `count = len(rows)`. Si omite grupos: `truncated = True`, `<n> = len(groups) - g`, `W_RESULTS_TRUNCATED: <n> more group(s) omitted by --max-bytes` y `hint = f"{n} more group(s) omitted by --max-bytes; lower --limit, reduce --fields, raise --max-bytes or refine the filters"`. Descartar warnings y `printed_rows` de los grupos omitidos. Si no omite grupos, conservar RF-70.
  - **`run_new`:** sobre `page` acotada por `--limit`, fijar `generated_at` y `scan` antes de medir:
    - Corrida normal: mayor prefijo `k` (`1 <= k <= len(page)`, más antiguos); calcular `cursor.current` candidato con `state_store.record_new` en memoria (sin `save`) antes de medir y llamar a `state_store.save` una sola vez con el corte definitivo si `not peek`.
    - Primera corrida: mayor sufijo `k` (`1 <= k <= len(page)`, más recientes en orden ascendente); `W_RESULTS_TRUNCATED` tras warnings de alcance, antes de warnings de mensaje y antes de `W_FIRST_RUN`.
    - Si omite mensajes: `truncated = True`, `<n> = len(merged) - k`, `W_RESULTS_TRUNCATED: <n> more message(s) omitted by --max-bytes` y `hint = "raise --max-bytes, reduce --fields or process the mail across several runs"`. Si no omite mensajes de `page`, conservar RF-14.
  - Aceptar `max_bytes: int | None = None`, `compact: bool = False` y `generated_at: str | None = None` en la firma de `run_show` (sin implementar aún el corte en `show`, que es de M02).
- **Tests:** implementar `UT-SR-21` (`tests/test_search.py`), `UT-GRP-13` (`tests/test_group_count.py`), `UT-CLI-20` (`tests/test_cli.py`) y actualizar `UT-GRP-05.04` (`tests/test_group_count.py`).

## Fuera de alcance

- Lógica de corte por `--max-bytes` dentro de `run_show` y tests `UT-SR-19` (M02).
- Tests de Outlook (`OL-37`) y del servidor MCP (`UT-MCP-14`) (M03).
- `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y tests `DOC-20` (M04).
- Edición de `docs/tests/`, `docs/changes/` y `docs/prd/` (orquestador; proponer cambios en `work/M01-propuestas.md`).

## Alcance de escritura

- `src/mailquery/output.py`
- `src/mailquery/cli.py`
- `src/mailquery/search.py`
- `tests/test_search.py`
- `tests/test_group_count.py`
- `tests/test_cli.py`
- `docs/plan/tope-de-bytes/M01-cli-medicion-search-new.md`
- `docs/plan/tope-de-bytes/work/M01-evidencia.md`
- `docs/plan/tope-de-bytes/work/M01-propuestas.md`
- `docs/plan/tope-de-bytes/work/M01-handoff.md`

## Especificación

Rangos de `docs/changes/tope-de-bytes.md` en el commit `cff21c8`:

- `### Lo que no cambia` y `### Requerimientos` (RF-94): líneas 59–94.
- `### Ejemplos` y `### Ayuda`: líneas 96–135.
- `## Criterios de aceptación` (AC-110 a AC-116, AC-52): líneas 163–182.

## Puntos de entrada en el código

En el commit `e2b87e5` (si las líneas se movieron, localizar por nombre):

- `src/mailquery/output.py`: `now_iso` (L1854), `dumps_json` (L1859), `write_json` (L1881).
- `src/mailquery/cli.py`: `_SEARCH_EPILOG` (L222), `_NEW_EPILOG` (L265), `_SHOW_EPILOG` (L286), `build_parser` (L418; `search_parser` L495, `new_parser` L603, `show_parser` L645), `_main` (L779), `_run_command` (L1417), `_execute` (L1612), `_grouping_selection` (L1729), `_success_payload` (L2106).
- `src/mailquery/search.py`: `_notify_printed_messages` (L551), `run_search` (L583), `run_new` (L793), `run_show` (L974), `_build_messages` (L2062), `_grouped_search` (L2157), `_date_key` (L3069), `_truncated_warning` (L3190), `_search_hint` (L3197), `_new_hint` (L3203).
- `tests/test_group_count.py`: `test_ut_grp_05_04_count_combination_errors_are_literal` (L835).

## Refactors previos

- Extraer en `src/mailquery/output.py` el armado del envoltorio de éxito (`build_success_envelope`) y la serialización con LF (`serialize_json_line`), reutilizados desde `cli.py` y `search.py` (D-04, preserva el comportamiento sin `--max-bytes`).
- Conservar los warnings por fila al construir mensajes en `src/mailquery/search.py` (D-05, preserva el comportamiento sin `--max-bytes`).

## Decisiones aplicables

- **D-04.** Medición exacta en bytes UTF-8 sobre la cadena JSON definitiva con LF, `generated_at` y `scan` fijados antes de medir, respetando modo indentado o `--compact`.
- **D-05.** Warnings por mensaje asociados a cada fila/grupo para omitir los de filas descartadas por `--max-bytes` y pasar solo filas entregadas a `_notify_printed_messages`.
- **D-06.** Rango `4096`..`10000000` y orden exacto de validación previa en `search`, `new` y `show` antes de crear `~/.mailquery`, leer `config.toml` o abrir el cliente.
- **D-07.** En `new`, calcular `cursor.current` candidato con `state_store.record_new` en memoria antes de medir y llamar a `state_store.save` solo una vez tras elegir el corte.

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Añadir helpers de envoltorio y medición UTF-8 en `src/mailquery/output.py` y opciones/validación previa en `src/mailquery/cli.py` | 🟢 |
| 2 | Implementar `--max-bytes` en `run_search`, `_grouped_search` y `run_new` (y firma en `run_show`) en `src/mailquery/search.py` | 🟢 |
| 3 | Escribir `UT-SR-21`, `UT-GRP-13`, `UT-CLI-20` y actualizar `UT-GRP-05.04` | 🟢 |
| 4 | Gates locales, cobertura, `work/M01-evidencia.md` y `work/M01-propuestas.md` | 🟢 |

## Tests

Confirmar en la fase 0 que `UT-SR-21`, `UT-GRP-13` y `UT-CLI-20` siguen libres; si cambiaron, usar los IDs asignados en el brief.

- **`UT-SR-21` (`tests/test_search.py`, requisitos RF-94, RF-14, RF-72, RF-82; comando `-k ut_sr_21`):**
  - `.01` (P, AC-110): `search --max-bytes N` con contenido UTF-8 multibyte (acentos y emojis), sin `--compact` y con `--compact`: JSON válido, bytes UTF-8 escritos en `stdout` con LF `≤ N`, fila completa, `truncated: true`, `count` = filas entregadas, `W_RESULTS_TRUNCATED: <n> more message(s) omitted by --max-bytes` (incluyendo un caso con `--limit L` donde `len(merged) > L` y `--max-bytes` recorta aún más, comprobando que `<n>` cuenta también los que excedían `--limit`), `hint` con `--until <date_received>`; con el mismo `N`, `--compact` entrega al menos tantas filas como la salida indentada.
  - `.02` (P, AC-110): repetir `search` con el `--until <date_received>` del `hint` entrega la página siguiente sin duplicados ni omisiones hasta agotar coincidencias.
  - `.03` (P, AC-110): posición de `W_RESULTS_TRUNCATED` (tras warnings de alcance y antes de warnings de mensaje), filas omitidas no emiten warnings de mensaje y `printed_messages` recibe solo las filas entregadas.
  - `.04` (B, AC-110): cuando `--max-bytes` no omite ninguna fila de la página de `--limit`, se mantienen `truncated`, `warnings[]` y `hint` de RF-14 (tanto si `--limit` truncó como si no).
  - `.05` (B, AC-111): empate de segundo en `search --max-bytes`: tres mensajes con el mismo `date_received` tras filas de un segundo posterior ⇒ el corte retrocede antes de ese segundo y la página pedida con `--until <date_received>` entrega los tres sin omisiones ni duplicados.
  - `.06` (B, AC-111): corte dentro del bloque del primer segundo de la página (habiendo filas posteriores de otros segundos) ⇒ se entregan todas las filas de ese primer segundo aunque superen `N`.
  - `.07` (B, AC-111): corte sobre filas con `date_received: null` ⇒ corta fila a fila sin retroceder (al menos 1) y `hint` es `raise --max-bytes, reduce --fields or narrow the filters`.
  - `.08` (P, AC-113): `new --max-bytes N` con cursor guardado: entrega los más antiguos que quepan en `≤ N` bytes UTF-8 con LF, avanza cursor y anillo solo hasta el último entregado (sin `--peek`), `printed_messages` recibe solo las filas entregadas y las filas omitidas no emiten warnings de mensaje, y la corrida siguiente entrega los restantes sin omisiones ni duplicados (`--peek` no guarda estado).
  - `.09` (P, AC-113): `new --max-bytes N` en primera corrida sin cursor: entrega los más recientes de la ventana que quepan en `≤ N` bytes en orden ascendente, con `W_RESULTS_TRUNCATED` antes de `W_FIRST_RUN` y `hint` literal de RF-94.
  - `.10` (B, AC-113): `new --max-bytes N --limit L` donde `len(merged) > L` y `--max-bytes` recorta aún más: `<n>` cuenta todos los mensajes nuevos no entregados (incluidos los que excedían `--limit`).
  - `.11` (B, AC-113): `new --max-bytes N` grande que no omite mensajes de la página de `--limit`: mantiene `truncated`, `warnings[]` y `hint` de RF-14.
  - `.12` (B, AC-115): primera fila de `search` o de `new` mayor que `N` ⇒ se entrega completa y las restantes quedan omitidas con `truncated: true`.
- **`UT-GRP-13` (`tests/test_group_count.py`, requisitos RF-94, RF-70; comando `-k ut_grp_13`):**
  - `.01` (P, AC-112): `search --group-by from --max-bytes N` corta por grupo completo dentro de `≤ N` bytes UTF-8 con LF, mantiene `count` igual al total de mensajes coincidentes, `truncated: true`, `W_RESULTS_TRUNCATED: <n> more group(s) omitted by --max-bytes`, `hint` literal sin `--until`, y omite warnings/`printed_messages` de grupos descartados.
  - `.02` (B, AC-112): con más de 50 grupos y `--max-bytes N` que recorta a menos de 50, `<n>` cuenta todos los grupos no entregados incluidos los que superaban 50.
  - `.03` (B, AC-112): `search --group-by from --max-bytes N` sin omitir grupos de los ya armados mantiene `truncated`, `warnings[]` y `hint` de RF-70.
  - `.04` (B, AC-115): primer grupo mayor que `N` ⇒ se entrega completo y los restantes quedan omitidos.
- **`UT-CLI-20` (`tests/test_cli.py`, requisitos RF-94, RF-71, RF-73; comando `-k ut_cli_20`):**
  - `.01` (N/B, AC-116): `--max-bytes` con `4095`, `10000001`, `0`, `-1`, `abc` en `search`, `new` y `show` y `search --count --max-bytes 4096` devuelven `E_USAGE` (exit 2) sin crear `~/.mailquery` ni abrir el cliente, con los mensajes y hints literales de RF-94 (y rechazo de parser para `abc`); los límites inclusivos `4096` y `10000000` pasan la validación previa sin error.
  - `.02` (N, AC-116): orden de validación previa: `search --count --max-bytes 100` da el error de `--count`; `show --fields bogus --max-bytes 100 A` da el de `--fields`; `show --max-bytes 100 bad_uid` da el de `--max-bytes`; `search --group-by from --limit 99 --max-bytes 100` da el de `--limit`.
  - `.03` (N, AC-116): `mailboxes --max-bytes 4096`, `attachment <uid> --all --max-bytes 4096` y `doctor --max-bytes 4096` devuelven `E_USAGE` (exit 2).
  - `.04` (P, AC-116 / RF-73): `search --help`, `new --help` y `show --help` contienen literalmente el texto de "Ayuda" de `--max-bytes`, y `search --help` ya no contiene la frase obsoleta `it cannot be combined with --fields, --group-by or --limit`.
- **Test existente a actualizar:** `UT-GRP-05.04` (`tests/test_group_count.py`, AC-52) añade `("--max-bytes", "4096")` y comprueba el mensaje literal actualizado `--count cannot be combined with --fields, --group-by, --limit or --max-bytes`.

## Documentación

Solo los textos de ayuda de `search`, `new` y `show` en `src/mailquery/cli.py`.

## Actualizaciones de la unidad

Proponer en `work/M01-propuestas.md`:

- Filas de conciliación a las que contribuye: RC-02, RC-03, RC-04, RC-05, RC-06, RC-07 (parte `--help`), RC-08, RC-09, RC-10, RC-11 (parte opción y validación previa de `show`), RC-12, RC-13, RC-14, RC-15, RC-16 (AC-52, AC-110 macOS, AC-111, AC-112, AC-113, AC-115 `search`/`new`, AC-116 CLI), RC-17, RC-18, RC-19.
- Quitar `[pendiente]` de `UT-SR-21`, `UT-GRP-13` y `UT-CLI-20` y `[por actualizar]` de `UT-GRP-05.04` en `docs/tests/`.

## Gates

Comandos de `REGLAS.md` para:

- `-k ut_sr_21`, `-k ut_grp_13`, `-k ut_grp_05_04`, `-k ut_cli_20`, `-k test_tc_03`.
- Suite completa y cobertura sobre `src/mailquery/output.py,src/mailquery/cli.py,src/mailquery/search.py`.
- `git diff --check <base del lote>` y `git diff --stat <base del lote>`.

## Datos de evidencia cruda

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: salida de `search --help`, `new --help` y `show --help` para `--max-bytes` confirmando coincidencia literal con la unidad.

## Definición de terminado

- Todas las fases de M01 en 🟢.
- `UT-SR-21`, `UT-GRP-13`, `UT-GRP-05.04`, `UT-CLI-20` y `-k test_tc_03` verdes; suite completa sin fallos nuevos frente a la línea base.
- Sin comentarios con IDs ni citas a documentos en `src/`.
- `work/M01-evidencia.md` y `work/M01-propuestas.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M01**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-30 | Base | Commit base `7cad7ed`; línea base de la suite: 1922 tests, `OK (skipped=8)`, sin fallos (medida en `develop` `e2b87e5`) |
| 2026-11-30 | 1 | `build_success_envelope`, `serialize_json_line` y `json_utf8_size` en `output.py`; `MAX_BYTES_MIN/MAX`, `MAX_BYTES_HELP`, `_validate_max_bytes`, `--max-bytes` en los tres parsers, epilogs y orden de validación previa en `_main`; `generated_at` fijado una vez en `_run_command` y pasado por `_execute` y `_show_call` |
| 2026-11-30 | 2 | Corte por bytes en `run_search`, `_grouped_search` y `run_new`, con `_retreat_to_second`, `_max_bytes_length` y los hints/warnings literales; `_build_messages` conserva los warnings por fila; firma extendida de `run_show` |
| 2026-11-30 | 3 | `UT-SR-21` (12 casos), `UT-GRP-13` (4), `UT-CLI-20` (5 métodos) y `UT-GRP-05.04` actualizado; `test_new_dispatch_peek_and_limit` ajustado a los kwargs nuevos |
| 2026-11-30 | 4 | Gates verdes: `ut_sr_21`, `ut_grp_13`, `ut_grp_05_04`, `ut_cli_20`, `test_tc_03`; suite completa 1943 tests `OK (skipped=8)`; cobertura `cli.py` 93.1%, `output.py` 96.0%, `search.py` 95.0%; evidencia y propuestas confirmadas |
