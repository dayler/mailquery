# Propuestas de M01 para documentos compartidos

Ninguna propuesta requiere cambios en `src/`, `tests/` ni en los documentos de este milestone: son solo filas de conciliación y el retiro de marcas `[pendiente]` / `[por actualizar]`.

## `docs/tests/` — quitar marcas

**Tabla: Marcas a retirar en `docs/tests/`**

| Documento | Sección | Cambio |
|---|---|---|
| `docs/tests/search.md` | `UT-SR-21` (línea 230) | Quitar `[pendiente]` de los casos `.01`–`.12` (implementados en `tests/test_search.py`) |
| `docs/tests/groups.md` | `UT-GRP-13` (línea 162) | Quitar `[pendiente]` de los casos `.01`–`.04` (implementados en `tests/test_group_count.py`) |
| `docs/tests/cli-config.md` | `UT-CLI-20` (línea 259) | Quitar `[pendiente]` de los casos `.01`–`.04` (implementados en `tests/test_cli.py`) |
| `docs/tests/groups.md` | `UT-GRP-05.04` | Quitar `[por actualizar]`; el caso ya incluye `--max-bytes` y el mensaje literal nuevo |
| `docs/tests/acceptance-matrix.md` | AC-110, AC-111, AC-112, AC-113, AC-115, AC-116 | Sin cambio de texto: las filas ya citan los IDs implementados |

## `docs/changes/tope-de-bytes.md` — filas de conciliación

**Tabla: Filas de conciliación a las que contribuye M01**

| Fila | Contribución de M01 |
|---|---|
| RC-02 | Opción `--max-bytes` y ayuda literal en `search`, `new` y `show` |
| RC-03 | Rango `4096`..`10000000` y validación previa (mensaje y hint literales) |
| RC-04 | Exclusión `--count` con `--max-bytes` (AC-52) |
| RC-05 | Orden de validación previa de RF-94 en `search`, `new` y `show` |
| RC-06 | Medición en bytes UTF-8 sobre la cadena definitiva con LF, indentada o `--compact` |
| RC-07 | `--help` de `search`, `new` y `show` con el texto de `--max-bytes` |
| RC-08 | Corte por filas en `search` sin `--group-by` y hint con `--until` |
| RC-09 | Retroceso antes del segundo compartido y bloque del primer segundo (AC-111) |
| RC-10 | Corte por filas con `date_received: null` y su hint literal |
| RC-11 | Opción y validación previa de `show` (sin corte: M02) |
| RC-12 | Corte por grupo completo en `search --group-by` y hint sin `--until` (AC-112) |
| RC-13 | Corte en `new` con cursor (más antiguos) y primera corrida (más recientes) (AC-113) |
| RC-14 | Avance parcial del cursor y del anillo en `new` (D-07) |
| RC-15 | `W_RESULTS_TRUNCATED` en su posición y sin warnings de filas omitidas (RF-72) |
| RC-16 | `printed_messages` solo con lo entregado (RF-82); AC-52, AC-110 (macOS), AC-111, AC-112, AC-113 (search/new), AC-115, AC-116 |
| RC-17 | Conservación de `truncated`, `warnings[]` y `hint` de RF-14/RF-70 cuando `--max-bytes` no omite nada |
| RC-18 | Mínimo un elemento aunque supere `--max-bytes` (AC-115) |
| RC-19 | `mailboxes`, `attachment` y `doctor` rechazan `--max-bytes` |

## Nota de alcance

El corte en `show` (AC-114, `UT-SR-22`) queda para M02: aquí solo se aceptan `max_bytes`, `compact` y `generated_at` en la firma de `run_show` y se pasan desde `_execute` / `_show_call`, sin cambiar la respuesta.
