# M02 — `--max-bytes` en `show`

- **Unidad:** `docs/changes/tope-de-bytes.md` (contribuye sin completarla sola).
- **Oleada / lote:** 2 / 1. **Rama del lote:** `feature/tope-de-bytes-lote-1`. **Rama del milestone:** `feature/tope-de-bytes-m02`, creada desde el tip del lote.
- **Directorio de logs:** `../mailquery-logs/tope-de-bytes/M02/`.
- **Commit base:** `8ecc68b` (tip de `feature/tope-de-bytes-lote-1` al lanzar). **Línea base de la suite:** 1943 tests, `OK (skipped=8)`, en `8ecc68b` (1922 tests, `OK (skipped=8)`, en `develop` `e2b87e5`).
- **Depende de:** M01 (helpers de envoltorio y medición UTF-8 en `src/mailquery/output.py`, opción y validación previa en `src/mailquery/cli.py`, firma de `run_show`). **Lo usan:** —.
- **ACs:** AC-114, AC-115 (`show`).

## Objetivo

Implementar el corte por `--max-bytes` en `run_show` conviviendo con el tope de 60.000 caracteres de cuerpo, `failed[]`, `not_delivered[]` y el mínimo de un mensaje legible, sin añadir warnings nuevos por el corte.

## Alcance

- **Resolución del orquestador tras el primer lanzamiento (relanzamiento 1, 2026-11-29):** el corte de `show` no vive en `run_show` (`src/mailquery/search.py`, que procesa un solo uid) sino en `src/mailquery/cli.py`, función `_show_call`, donde `show-varios-uid` dejó el bucle de uids, el tope de 60.000 caracteres y `messages[]`/`failed[]`/`not_delivered[]`. El alcance de escritura se amplía a `src/mailquery/cli.py` y el trabajo se implementa allí; `src/mailquery/search.py` no cambia. El parche concreto está en `work/M02-propuestas.md` §1 (import de `json_utf8_size`, cuerpo nuevo de `_show_call` y corrección de `_SHOW_VALUE_OPTIONS` para que `--max-bytes` consuma su valor al reordenar los uids).
- Aplicar el corte en `_show_call` (`src/mailquery/cli.py`) cuando `max_bytes is not None`:
  - Fijar `generated_at` una sola vez (recibido de `cli.py` o `output.now_iso()`) y medir cada candidato con `build_success_envelope("show", ...)` + `json_utf8_size(..., compact=compact)` (D-04).
  - Procesar los uids deduplicados en el orden pedido, respetando tanto el tope de 60.000 caracteres de `body_text` (cuando `body_text` está en la salida) como `--max-bytes`: corta el primero que se alcance (sin `body_text`, por ejemplo con `--fields headers`, actúa solo `--max-bytes`).
  - Cuando ya hay al menos un mensaje en `messages[]`:
    - Si añadir el mensaje recién leído (con sus warnings de mensaje y los uids restantes en `not_delivered[]`) hace que la respuesta supere `max_bytes`, ese uid pasa a `not_delivered[]` sin emitir sus warnings de mensaje y todos los uids posteriores pasan directamente a `not_delivered[]` sin leerse.
    - Si ocurre un fallo por uid (`E_DRIVER_UNKNOWN`, `E_ACCOUNT_NOT_IN_SCOPE`, uid no encontrado o rechazado al resolver) y añadir su entrada a `failed[]` (con los uids restantes en `not_delivered[]`) haría que la respuesta supere `max_bytes`, ese uid pasa a `not_delivered[]` en lugar de `failed[]` y todos los uids posteriores pasan a `not_delivered[]` sin leerse.
  - Mientras `messages[]` está vacío: los fallos por uid se acumulan en `failed[]` normalmente y el primer mensaje legible se entrega completo aunque supere `max_bytes` (si quedan uids posteriores, se evalúan normalmente en las iteraciones siguientes).
  - No añadir ningún warning nuevo por el corte en `show`.
- Implementar el grupo `UT-SR-22` en `tests/test_search.py`.

## Fuera de alcance

- `search`, `new` y validación CLI (M01).
- Tests de Outlook y MCP (M03).
- Documentación de usuario (M04).
- Edición de `docs/tests/`, `docs/changes/` y `docs/prd/` (orquestador; proponer cambios en `work/M02-propuestas.md`).

## Alcance de escritura

- `src/mailquery/cli.py` (ampliado por decisión del orquestador; ver "Alcance")
- `src/mailquery/search.py` (solo si la firma de `run_show` necesitara ajuste)
- `tests/test_search.py`
- `docs/plan/tope-de-bytes/M02-show-max-bytes.md`
- `docs/plan/tope-de-bytes/work/M02-evidencia.md`
- `docs/plan/tope-de-bytes/work/M02-propuestas.md`
- `docs/plan/tope-de-bytes/work/M02-handoff.md`

## Especificación

Rangos de `docs/changes/tope-de-bytes.md` en el commit `cff21c8`:

- `### Requerimientos` (RF-94: Medición en bytes, Mínimo un elemento, Corte en `show`): líneas 84–93.
- `## Criterios de aceptación` (AC-114, AC-115): líneas 173–175.

## Puntos de entrada en el código

En el commit `e2b87e5` (localizar por nombre tras M01 y `show-varios-uid`):

- `src/mailquery/search.py`: `run_show` (L974, un solo uid).
- `src/mailquery/cli.py`: `_show_call` (L1171, bucle de uids con el tope de 60.000 caracteres), `_execute` (L1612), `_reorder_show_argv`/`_SHOW_VALUE_OPTIONS` (la constante en el bloque de constantes de `show`), import de `mailquery.output` (L56).
- `src/mailquery/output.py`: `build_success_envelope`, `json_utf8_size` (añadidos en M01).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04.** Medición exacta en bytes UTF-8 sobre la cadena JSON definitiva con LF y `generated_at` ya fijado, respetando modo indentado o `--compact`.

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Implementar el corte por `--max-bytes` en `_show_call` (`src/mailquery/cli.py`) | 🟢 |
| 2 | Escribir `UT-SR-22` en `tests/test_search.py` | 🟢 |
| 3 | Gates locales, cobertura, `work/M02-evidencia.md` y `work/M02-propuestas.md` | 🟢 |

## Tests

IDs confirmados en la fase 0 (D-11): `UT-SR-22` sigue libre; su definición `[pendiente]` está en `docs/tests/search.md`.

- **`UT-SR-22` (`tests/test_search.py`, requisitos RF-94, RF-90, RF-72; comando `-k ut_sr_22`):**
  - `.01` (P, AC-114): `show` con varios uids y `--max-bytes N` (con y sin `--compact`): entrega los mensajes iniciales con tamaño UTF-8 en `stdout` (con LF) `≤ N`, pone el uid que desborda y todos los posteriores en `not_delivered[]`, no emite ningún warning nuevo por el corte y no emite warnings de mensaje del uid que desbordó.
  - `.02` (P, AC-114): los uids posteriores al que desbordó no se leen del backend (comprobado contando llamadas a `find_message`/`load_body`).
  - `.03` (P, AC-114): convivencia con el tope de 60.000 caracteres: con `--max-bytes` grande y cuerpos > 60.000 caracteres corta el tope de 60.000; con `--max-bytes` pequeño y cuerpos cortos corta `--max-bytes`.
  - `.04` (P, AC-114): `show --fields headers --max-bytes N` (sin `body_text` en la salida): corta `--max-bytes` y pasa el resto a `not_delivered[]`.
  - `.05` (B, AC-114): con al menos un mensaje ya en `messages[]`, un uid fallido siguiente cuya entrada en `failed[]` haría superar `N` pasa a `not_delivered[]` (en lugar de `failed[]`) y todos los uids posteriores pasan a `not_delivered[]` sin leerse.
  - `.06` (B, AC-115): primer mensaje legible mayor que `N` (incluso tras un fallo previo en `failed[]`) se entrega completo en `messages[]` y los uids posteriores van a `not_delivered[]`.

## Documentación

Ninguna.

## Actualizaciones de la unidad

Proponer en `work/M02-propuestas.md`:

- Filas de conciliación a las que contribuye: RC-11 (corte en `show` y convivencia con 60.000 caracteres y `failed[]`/`not_delivered[]`), RC-16 (AC-114 y parte `show` de AC-115).
- Quitar `[pendiente]` de `UT-SR-22` en `docs/tests/search.md`.

## Gates

Comandos de `REGLAS.md` para:

- `-k ut_sr_22`, `-k test_tc_03`.
- Suite completa y cobertura sobre `src/mailquery/search.py`.
- `git diff --check <base del lote>` y `git diff --stat <base del lote>`.

## Datos de evidencia cruda

Los de la sección "Evidencia cruda" de `REGLAS.md`.

## Definición de terminado

- Todas las fases de M02 en 🟢.
- `UT-SR-22` y `-k test_tc_03` verdes; suite completa sin fallos nuevos frente a la línea base.
- Sin comentarios con IDs ni citas a documentos en `src/`.
- `work/M02-evidencia.md` y `work/M02-propuestas.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M02**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1–2 | Arranque: commit base `8ecc68b` y línea base fijados. El corte de `show` vive en `cli.py::_show_call`, fuera del alcance de escritura del brief; se prepara la propuesta y se escriben los casos de `UT-SR-22`. |
| 2026-11-29 | 1 | Bloqueada: el corte corresponde a `src/mailquery/cli.py` (`_show_call`); propuesta exacta y validada en `work/M02-propuestas.md` §1. |
| 2026-11-29 | 2 | `UT-SR-22.01`–`.06` en `tests/test_search.py`: verdes con la propuesta aplicada en memoria; rojos en el árbol hasta aplicarla. |
| 2026-11-29 | 3 | Evidencia, propuestas y handoff en `work/`; `-k ut_sr_21` y `-k test_tc_03` verdes; cobertura pendiente de la implementación. |
| 2026-11-29 | Relanzamiento 1 | El corte de `show` está en `cli.py::_show_call`, no en `run_show`. Alcance ampliado a `src/mailquery/cli.py`; tests `UT-SR-22` ya escritos y rojos a la espera del corte. Parche en `work/M02-propuestas.md` §1. |
| 2026-11-29 | Relanzamiento 1 — fase 1 | Alcance ampliado a `src/mailquery/cli.py` (`f8b6265`); aplicadas §1.1–§1.3: import de `json_utf8_size`, corte por bytes en `_show_call` y `_SHOW_VALUE_OPTIONS` con `--max-bytes`. Fase 1 🟢. |
| 2026-11-29 | Relanzamiento 1 — fases 2–3 | `-k ut_sr_22` (6), `-k ut_sr_21` (12) y `-k test_tc_03` (2) verdes; suite completa 1949 tests, `OK (skipped=8)`; cobertura y diffs en `work/M02-evidencia.md`. Fase 3 🟢. |
