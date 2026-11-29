# M01 — Modelo interno y backend Apple Mail

- **Unidad:** `docs/changes/agrupar-por-conversacion.md` (contribuye).
- **Oleada / lote:** 1 / 1. **Rama del lote:** `feature/agrupar-por-conversacion-lote-1`. **Rama del milestone:** `feature/agrupar-por-conversacion-m01`, creada desde el tip de la rama del lote.
- **Commit base:** `7270890` (tip de `feature/agrupar-por-conversacion-lote-1`). **Línea base de la suite:** `develop` en `e549de4`: 1717 tests, OK (skipped=8); sin fallos conocidos.
- **Directorio de logs:** `/tmp/mailquery-logs/agrupar-por-conversacion/M01/` (desviación de entorno: el sandbox deniega `../mailquery-logs`; ver `REGISTRO.md`).
- **Depende de:** ninguno. **Lo usan:** M03.
- **ACs:** AC-82 (extracción en Apple Mail), AC-84 (Apple Mail sin columna `messages.conversation_id`).

## Objetivo

Añadir `conversation_id` opcional a `MessageRow` y extraer `messages.conversation_id` en `AppleMailBackend` por detección de columna, sin exigirla en `REQUIRED_COLUMNS` y tratando `NULL`, `0` y `-1` como `None`.

## Alcance

- Añadir `conversation_id: str | None` a `MessageRow` en `src/mailquery/backends/base.py`.
- En `src/mailquery/backends/apple_mail.py`: detectar si la tabla `messages` tiene la columna `conversation_id` (sin modificar `REQUIRED_COLUMNS` en `src/mailquery/store.py`); incluirla en `_ROW_COLUMNS`, `_select_sql` y `_row_dict`; convertir `None`, `0` y `-1` a `None` y cualquier otro entero (positivo o negativo `< -1`) a su cadena decimal sin espacios ni separadores.
- En `tests/fixtures/make_fixtures.py`: añadir `conversation_id: int | None = None` a `FixtureMessage` y la columna opcional `conversation_id INTEGER` a `_ENVELOPE_SCHEMA` / `_write_envelope_index`, dejando `None` por defecto para no alterar los mensajes existentes salvo que un test fije un valor.
- Tests del grupo nuevo `UT-BE-05` en `tests/test_backends.py`.

## Fuera de alcance

- Backend Outlook (M02).
- Emisión de `conversation_id` en la salida JSON, `--fields` y `--group-by thread` (M03).
- `src/mailquery/store.py`: `REQUIRED_COLUMNS["messages"]` no cambia.

## Alcance de escritura

`src/mailquery/backends/base.py`, `src/mailquery/backends/apple_mail.py`, `tests/fixtures/make_fixtures.py`, `tests/test_backends.py`; este archivo, `docs/plan/agrupar-por-conversacion/work/M01-handoff.md`, `docs/plan/agrupar-por-conversacion/work/M01-propuestas.md`, `docs/plan/agrupar-por-conversacion/work/M01-evidencia.md`.

## Especificación

Rangos de `docs/changes/agrupar-por-conversacion.md` en el commit `cff21c8` (encabezado y líneas):

- "Extracción en cada backend y contrato de `MessageRow`": 113-115 (modelo interno), 120-122 (Apple Mail).
- "Criterios de aceptación": AC-82 (227), AC-84 (231).

## Puntos de entrada en el código

Commit `cff21c8`; si la línea se movió, búscala por el nombre.

- `src/mailquery/backends/base.py`: `MessageRow` (91).
- `src/mailquery/backends/apple_mail.py`: `_ROW_COLUMNS` (44), `AppleMailBackend.tables` (128), `AppleMailBackend.prepare` (134), `_select_sql` (642), `_fetch_rows` (691), `_row_dict` (743).
- `src/mailquery/store.py` (solo lectura): `REQUIRED_COLUMNS` (32), `_table_columns` (481).
- `tests/fixtures/make_fixtures.py`: `_ENVELOPE_SCHEMA` (1240), `_write_envelope_index` (1306).
- `tests/test_backends.py`: grupos `UT-BE-01` a `UT-BE-04`.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-06.** `AppleMailBackend` comprueba si `"conversation_id"` existe en las columnas de `messages` (por ejemplo con `store._table_columns(connection, "messages")` o `PRAGMA table_info(messages)` cacheado en el backend), sin tocar `REQUIRED_COLUMNS` en `store.py`. Si la columna falta, `_select_sql` proyecta `NULL`; si existe, proyecta `m.conversation_id`. `_row_dict` convierte `None`, `0` y `-1` a `None` y cualquier otro entero a `str(int(val))`.

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Añadir `conversation_id` a `MessageRow` y detección de columna + extracción en `apple_mail.py` | 🟢 |
| 2 | Añadir `conversation_id` opcional en `make_fixtures.py` y escribir `UT-BE-05` en `tests/test_backends.py` | 🟢 |
| 3 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `UT-BE-05 — conversation_id en Apple Mail` en `tests/test_backends.py` (Requisitos: RF-68, AC-82, AC-84); definición en `docs/tests/state-backends.md`, detrás de `UT-BE-04`:

- **.01 P.** `query()` y `find_message()` devuelven `conversation_id` en decimal para enteros positivos (p. ej. `918273645` ⇒ `"918273645"`) y negativos `< -1` (p. ej. `-6123456789012345678` ⇒ `"-6123456789012345678"`).
- **.02 B.** `NULL`, `0` y `-1` en `messages.conversation_id` devuelven `None` en `query()` y `find_message()`.
- **.03 N.** Un `Envelope Index` cuya tabla `messages` no tiene la columna `conversation_id` abre sin `E_SCHEMA_UNSUPPORTED` y devuelve `conversation_id: None` en `query()` y `find_message()`.

Tests que cambian: ninguno. Comando: `-k ut_be_05`.

## Documentación

Ninguna.

## Actualizaciones de la unidad

Propón al orquestador:

- Quitar `[pendiente]` de `UT-BE-05` en `docs/tests/state-backends.md`.
- Contribución a `RC-11` y `RC-12` (parte de Apple Mail y `MessageRow`, quedan `pendiente` hasta que M02 y M03 cierren).

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_be_05`, `-k test_backends`, `-k test_tc_03`, cobertura de `src/mailquery/backends/base.py` y `src/mailquery/backends/apple_mail.py`, `git diff --check`.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: confirmación de que `src/mailquery/store.py` no cambió.

## Definition of Done

- `UT-BE-05.01`, `.02` y `.03` pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `src/mailquery/store.py` no cambia.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M01-propuestas.md` y `work/M01-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M01**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | `MessageRow.conversation_id` y extracción con detección de columna en `apple_mail.py`; `store.py` intacto. |
| 2026-11-29 | 2 | `FixtureMessage.conversation_id` y columna opcional en el `Envelope Index`; `UT-BE-05.01` a `.03` en `tests/test_backends.py`. |
| 2026-11-29 | 3 | Suite 1720 tests, OK (skipped=8); `-k ut_be_05`, `-k test_backends` y `-k test_tc_03` verdes; evidencia y propuestas confirmadas. |
