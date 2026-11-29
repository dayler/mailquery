# M03 — Núcleo, `--group-by thread`, ayuda CLI y documentación sincronizada

- **Unidad:** `docs/changes/agrupar-por-conversacion.md` (contribuye).
- **Oleada / lote:** 2 / 1. **Rama del lote:** `feature/agrupar-por-conversacion-lote-1`. **Rama del milestone:** `feature/agrupar-por-conversacion-m03`, creada desde el tip de la rama del lote (con M01 y M02 integrados).
- **Commit base:** `65d28ba` (tip de `feature/agrupar-por-conversacion-lote-1`, con M01 y M02 integrados). **Línea base de la suite:** `develop` en `e549de4`: 1717 tests, OK (skipped=8); sin fallos conocidos.
- **Directorio de logs:** `/tmp/mailquery-logs/agrupar-por-conversacion/M03/` (desviación de entorno: el sandbox deniega `../mailquery-logs`; ver `REGISTRO.md`).
- **Depende de:** M01 (Apple Mail y `MessageRow`), M02 (Outlook `PR_CONVERSATION_ID`), ambos integrados en el lote 1. **Lo usan:** M04, M05.
- **ACs:** AC-82 (núcleo/CLI), AC-83 (núcleo/Apple Mail), criterios sin ID de `hint`, ayuda CLI, `SKILL.md` y READMEs.

## Objetivo

Añadir `conversation_id` al contrato de salida de `search`, `new` y `show`, añadir la clave `thread` a `search --group-by`, actualizar la ayuda CLI, `SKILL.md`, `README.md`, `README.es.md` y los goldens de `show`, y cubrir el comportamiento con `UT-FLD-08` y `UT-GRP-11`.

## Alcance

- `src/mailquery/search.py`:
  - Añadir `"thread"` al final de `GROUP_KEYS`.
  - Añadir `"conversation_id"` justo después de `"message_id"` en `SEARCH_ROW_FIELDS` y `SHOW_FIELDS`; mantener `DEFAULT_ROW_FIELDS`, `_SEARCH_BODY_FIELDS` y `_SHOW_BODY_READ_FIELDS` sin `conversation_id`.
  - Helper `_format_conversation_id(driver: str, value: Any) -> str | None`: si `uid_module.is_valid_native_id(value)` es cierto, devuelve `f"{driver}:{value}"`; si no, `None` (sin error ni warning).
  - Emitir `"conversation_id": _format_conversation_id(driver, row.get("conversation_id"))` en `_message_metadata` (compartido por `search`, `new` y `show`, sin pasar por A2/A4 ni señales de enlaces ni `cache.db`).
  - En `_group_value`: para `key == "thread"`, devolver `_format_conversation_id(run.driver, row.get("conversation_id"))` (escalar `"<driver>:<id>"` o `None`).
  - En `_group_row_fields`: omitir `"conversation_id"` cuando `"thread"` está en `keys` (junto con `from` y `mailbox`), incluso con `--fields conversation_id` o `--fields all`.
- `src/mailquery/cli.py`:
  - Actualizar la línea `help` de `--group-by` en `search_parser` (usando `_SEARCH_GROUP_KEYS_TEXT` o añadiendo `thread` al final) y la nota de `--group-by` en `_SEARCH_EPILOG`. (`--fields` ya interpola `_SEARCH_FIELDS_TEXT` y `_SHOW_FIELDS_TEXT` automáticamente, y el `hint` de `--group-by` ya interpola `_SEARCH_GROUP_KEYS_TEXT`.)
- Documentación sincronizada con `DOC-10` y `DOC-11` (D-04):
  - `skills/mailquery/SKILL.md`: añadir `conversation_id` tras `message_id` en las listas de campos de `search`/`new` y `show`; añadir `thread` a las claves de `--group-by`; añadir `conversation_id` con `--group-by thread` a la frase de campos omitidos en las filas de grupo; añadir el ejemplo `--group-by thread --limit 1 --fields mailbox` mencionando `--include-mailbox` para incluir enviados y el truncado al pasar de 50 hilos.
  - `README.md` y `README.es.md`: actualizar listas de campos de `search`/`new` y `show`, lista y explicación de claves de `--group-by` con `thread` (y omisión de `conversation_id` en sus filas), y añadir un ejemplo con `--group-by thread`.
- Tests y goldens:
  - `tests/test_search.py`: añadir `"conversation_id"` tras `"message_id"` en `MESSAGE_KEYS` (L103) y en `ShowTest.SHOW_KEYS` (L1377).
  - `tests/test_outlook.py`: añadir `"conversation_id"` tras `"message_id"` en `_SHOW_FIELDS` (L2412).
  - `tests/test_smoke.py`: actualizar `_check_full_list_shape` (L269) añadiendo `"conversation_id"` tras `"message_id"` (o comparando con `list(SEARCH_ROW_FIELDS)`).
  - Regenerar los 8 goldens de `show` (`tests/fixtures/expected/show_*.json` y `tests/fixtures/expected/outlook/show*.json`) y comprobar que el diff solo añade `"conversation_id"` tras `"message_id"`.
  - Actualizar `tests/test_group_count.py` (`UT-GRP-03.01` para el `hint` literal con `thread`, y `DOC-11.01` para comprobar la lista literal `from, domain, mailbox, account, day, week, month, thread` tanto en la línea de `--group-by` como en `Notes` de `search --help`) y `tests/test_fields.py` (`UT-FLD-03`, `UT-FLD-04`, `DOC-10` si hace falta).
  - Añadir grupos nuevos `UT-FLD-08` en `tests/test_fields.py` y `UT-GRP-11` en `tests/test_group_count.py`.

## Fuera de alcance

- Tests de plugins, multi-driver, Outlook `--group-by thread --limit 0` y seguridad A2/A4/caché (M04).
- Tests de MCP (`tests/test_mcp_server.py`), `docs/INTERFACES.md` y `DOC-20` (M05).

## Alcance de escritura

`src/mailquery/search.py`, `src/mailquery/cli.py`, `skills/mailquery/SKILL.md`, `README.md`, `README.es.md`, `tests/test_fields.py`, `tests/test_group_count.py`, `tests/test_search.py` (solo `MESSAGE_KEYS` y `ShowTest.SHOW_KEYS`), `tests/test_outlook.py` (solo `_SHOW_FIELDS`), `tests/test_smoke.py` (solo `_check_full_list_shape`), `tests/fixtures/expected/show_*.json`, `tests/fixtures/expected/outlook/show*.json`; este archivo, `docs/plan/agrupar-por-conversacion/work/M03-handoff.md`, `docs/plan/agrupar-por-conversacion/work/M03-propuestas.md`, `docs/plan/agrupar-por-conversacion/work/M03-evidencia.md`.

## Especificación

Rangos de `docs/changes/agrupar-por-conversacion.md` en el commit `cff21c8` (encabezado y líneas):

- "Lo que no cambia": 85-93.
- "Campo `conversation_id`": 95-103.
- "Clave `thread` en `search --group-by`": 105-111.
- "Ejemplos": 125-185.
- "Ayuda, servidor MCP, skill y README": 187-192.
- "Criterios de aceptación": AC-82 (227), AC-83 (229), criterios sin ID (233-236).

## Puntos de entrada en el código

Commit `cff21c8`; si la línea se movió, búscala por el nombre.

- `src/mailquery/search.py`: `GROUP_KEYS` (53), `SEARCH_ROW_FIELDS` (64), `DEFAULT_ROW_FIELDS` (84), `SHOW_FIELDS` (94), `run_show` (936), `_grouped_search` (1995), `_group_value` (2105), `_group_identity` (2131), `_group_order` (2167), `_group_row_fields` (2190), `_message_metadata` (2417).
- `src/mailquery/uid.py` (solo lectura): `is_valid_native_id` (61).
- `src/mailquery/cli.py`: `_SEARCH_GROUP_KEYS_TEXT` (114), `_SEARCH_EPILOG` (251), `--group-by` en `search_parser` (568), validación de `--group-by` (1412).
- `tests/test_fields.py`: `DOC-10` (869).
- `tests/test_group_count.py`: `UT-GRP-03.01` (662), `DOC-11` (1289).
- `tests/test_search.py`: `MESSAGE_KEYS` (103), `ShowTest.SHOW_KEYS` (1377).
- `tests/test_outlook.py`: `_SHOW_FIELDS` (2412).
- `tests/test_smoke.py`: `_check_full_list_shape` (269).
- `skills/mailquery/SKILL.md` (83-192), `README.md` (559-888), `README.es.md` (570-729).

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-04.** M03 actualiza `SKILL.md`, `README.md`, `README.es.md`, `MESSAGE_KEYS` y `ShowTest.SHOW_KEYS` en `tests/test_search.py`, `_SHOW_FIELDS` en `tests/test_outlook.py` y `_check_full_list_shape` en `tests/test_smoke.py` junto con `search.py` y `cli.py` para que `DOC-10`, `DOC-11`, la suite completa y SMOKE pasen.
- **D-05.** `_format_conversation_id` valida con `uid_module.is_valid_native_id` y devuelve `f"{driver}:{value}"` o `None` sin error ni warning.
- **D-07.** `_group_row_fields` omite `"conversation_id"` cuando `"thread"` está en las claves de `--group-by`.
- **D-12.** Los 8 goldens de `show` se regeneran aquí; el diff solo debe añadir `"conversation_id"` justo después de `"message_id"`.

## Fases

**Tabla: Fases de M03**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Implementar `conversation_id` y `--group-by thread` en `search.py` y actualizar `cli.py` | 🟢 |
| 2 | Actualizar `SKILL.md`, `README.md`, `README.es.md`, `tests/test_search.py`, `_SHOW_FIELDS`, `_check_full_list_shape` y regenerar los 8 goldens de `show` | 🟢 |
| 3 | Actualizar `UT-GRP-03.01` y `DOC-11.01`, y escribir `UT-FLD-08` y `UT-GRP-11` | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `UT-FLD-08 — Campo conversation_id en search, new y show` en `tests/test_fields.py` (Requisitos: RF-67, RF-68, RF-69, AC-82); definición en `docs/tests/output-shape.md`, detrás de `UT-FLD-07`:

- **.01 P.** `search` y `new` sin `--fields` mantienen la fila por defecto de seis campos sin `conversation_id`.
- **.02 P.** `search --fields conversation_id` y `new --fields conversation_id` incluyen `conversation_id` justo después de `uid` (o tras `message_id` con `--fields all`), con valor `"apple_mail:<n>"` o `null`, sin extraer cuerpos (`emlx._extract_body_text` con `call_count == 0`, como `UT-FLD-02.01`).
- **.03 P.** `show <uid>` sin `--fields` incluye `conversation_id` justo después de `message_id`.
- **.04 P.** `show <uid> --fields conversation_id` devuelve solo `uid` y `conversation_id` sin leer el cuerpo ni consultar adjuntos.
- **.05 B.** Valor no cadena (`123`, `["x"]`) o fuera del formato `<native_id>` de RF-38 en una fila interna (espacios, salto de línea, `ESC`, punto inicial, `..` o > 1.024 caracteres) sale como `null` sin error ni warning.

Grupo nuevo `UT-GRP-11 — Agrupar por conversación (--group-by thread)` en `tests/test_group_count.py` (Requisitos: RF-70, AC-83); definición en `docs/tests/output-shape.md`, detrás de `UT-GRP-10`:

- **.01 P.** `search --group-by thread` agrupa mensajes por `conversation_id` (escalar `"apple_mail:<n>"`), ordena grupos por mensaje más reciente descendente y respeta `--limit` (defecto 5, 0..50).
- **.02 P.** Combinación de dos claves (`--group-by account,thread` y `--group-by mailbox,thread`) funciona y conserva el orden de claves.
- **.03 B.** Todos los mensajes con `conversation_id: null` forman un único grupo `"thread": null` al final de `groups[]`.
- **.04 P.** Con `--group-by thread --fields conversation_id` y `--group-by thread --fields all`, `conversation_id` se omite de las filas de `groups[].messages[]`.
- **.05 P.** Deduplicación antes de agrupar: un mensaje duplicado en dos carpetas se cuenta una sola vez en su grupo `thread`.
- **.06 B.** Más de 50 conversaciones trunca a 50 grupos con `truncated: true`, `W_RESULTS_TRUNCATED` y el `hint` de RF-70.
- **.07 P.** Mensajes recibidos (`INBOX`) y enviados (`Sent`, con `--include-mailbox`) que comparten `conversation_id` quedan reunidos en el mismo grupo `thread`.

Tests que cambian: `UT-GRP-03.01` (`valid keys: from, domain, mailbox, account, day, week, month, thread; at most two`), `DOC-11.01` (comprobar la lista literal `from, domain, mailbox, account, day, week, month, thread` en la línea de `--group-by` y en `Notes`), `MESSAGE_KEYS` y `ShowTest.SHOW_KEYS` (`UT-SR-11.01`) en `tests/test_search.py`, `_SHOW_FIELDS` (`OL-20.01`) en `tests/test_outlook.py`, `_check_full_list_shape` en `tests/test_smoke.py`, y goldens de `show` (`TC-01`, `TC-02`). Comandos: `-k ut_fld_08`, `-k ut_grp_11`, `-k doc_10`, `-k doc_11`.

## Documentación

`skills/mailquery/SKILL.md`, `README.md`, `README.es.md` y textos de ayuda de `src/mailquery/cli.py`, según la sección "Ayuda, servidor MCP, skill y README" de la unidad.

## Actualizaciones de la unidad

Propón al orquestador:

- Quitar `[pendiente]` de `UT-FLD-08` y `UT-GRP-11`, y `[por actualizar]` de `UT-GRP-03.01`, `DOC-10`, `DOC-11`, `TC-01`, `TC-02`, `UT-FLD-03`, `UT-FLD-04`, `UT-SR-11.01` y `OL-20.01`.
- Marcar `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` como `actualizado` en "Documentos consumidores".
- Filas `RC-01` a `RC-03`, `RC-05` a `RC-17`, `RC-19` a `RC-21` pasan a `implementado` (o contribuyen; `RC-04` y `RC-18` al cerrar M04 y M05).

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_fld_08`, `-k ut_grp_11`, `-k test_fields`, `-k test_group_count`, `-k test_tc_01`, `-k test_tc_02`, `-k test_tc_03`, cobertura de `src/mailquery/search.py` y `src/mailquery/cli.py`, `git diff --check`.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: lista exacta de los 8 goldens regenerados confirmando que el diff solo añade `"conversation_id"`.

## Definition of Done

- `UT-FLD-08` y `UT-GRP-11` pasan solos y en la suite; `DOC-10` y `DOC-11` pasan.
- La suite completa no tiene fallos nuevos frente a la línea base.
- Los 8 goldens de `show` solo cambian por la adición de `"conversation_id"`.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M03-propuestas.md` y `work/M03-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M03**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | `GROUP_KEYS` con `thread`, `conversation_id` tras `message_id` en las filas canónicas, `_format_conversation_id`, `_group_value` y `_group_row_fields`; ayuda de `--group-by` y `Notes`. |
| 2026-11-29 | 2 | `SKILL.md` y los dos README con el campo, la clave `thread`, la omisión y un ejemplo; listas de tests y los ocho goldens de `show` (solo añaden `"conversation_id": null`). |
| 2026-11-29 | 3 | `UT-FLD-08.01` a `.05` y `UT-GRP-11.01` a `.07`; `UT-GRP-03.01` y `DOC-11.01` ya derivan el `hint` de `GROUP_KEYS`. |
| 2026-11-29 | 4 | Suite 1736 tests, OK (skipped=8); grupos del milestone, `DOC-10`, `DOC-11` y `TC-01` a `TC-03` verdes; evidencia confirmada. |
