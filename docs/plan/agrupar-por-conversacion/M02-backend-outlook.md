# M02 — Backend Outlook clásico (`PR_CONVERSATION_ID`)

- **Unidad:** `docs/changes/agrupar-por-conversacion.md` (contribuye).
- **Oleada / lote:** 1 / 1. **Rama del lote:** `feature/agrupar-por-conversacion-lote-1`. **Rama del milestone:** `feature/agrupar-por-conversacion-m02`, creada desde el tip de la rama del lote.
- **Commit base:** `7270890` (tip de `feature/agrupar-por-conversacion-lote-1`). **Línea base de la suite:** `develop` en `e549de4`: 1717 tests, OK (skipped=8); sin fallos conocidos.
- **Directorio de logs:** `/tmp/mailquery-logs/agrupar-por-conversacion/M02/` (desviación de entorno: el sandbox deniega `../mailquery-logs`; ver `REGISTRO.md`).
- **Depende de:** ninguno. **Lo usan:** M03, M04.
- **ACs:** AC-82 (extracción en Outlook), AC-84 (lectura desde tabla sin abrir ítems ni ampliar lista blanca COM).

## Objetivo

Leer `PR_CONVERSATION_ID` (`0x30130102`) en `OutlookBackend` desde `Folder.GetTable` y `PropertyAccessor.GetProperty`, formatearlo en hexadecimal en mayúsculas (o `None` si falta o está vacío) y soportarlo en el doble `FakeOutlook`.

## Alcance

- En `src/mailquery/backends/outlook.py`:
  - Definir `PR_CONVERSATION_ID = PROPTAG + "30130102"` y añadirlo a `MESSAGE_COLUMNS` (leído tanto en `Folder.GetTable` para `query()` como en `PropertyAccessor.GetProperty` en `find_message()`).
  - En `_message_row`: extraer `PR_CONVERSATION_ID` en hexadecimal en mayúsculas (`_hex`, que convierte `bytes`/`bytearray`/`memoryview` no vacío a hex en mayúsculas) o `None` si falta o está vacío. No usar `PR_CONVERSATION_INDEX` ni ningún respaldo.
- En `tests/fakes/outlook.py`:
  - Definir `PR_CONVERSATION_ID = proptag(0x30130102)`.
  - Añadir `conversation_id: bytes | None = None` a `ItemSpec` y exponer `PR_CONVERSATION_ID: self.conversation_id` en el mapa de propiedades que consultan `GetTable` y `PropertyAccessor.GetProperty`. Mantener `None` por defecto para no alterar los escenarios existentes salvo que se declare.
- Tests del grupo nuevo `OL-37` en `tests/test_outlook.py`.

## Fuera de alcance

- `src/mailquery/backends/outlook_com.py`: no se añade ningún miembro a la lista blanca COM.
- `src/mailquery/backends/base.py` (M01) y `src/mailquery/search.py` (M03).
- Prueba punta a punta de `search --group-by thread --limit 0` sobre el doble (M04, tras M03).

## Alcance de escritura

`src/mailquery/backends/outlook.py`, `tests/fakes/outlook.py`, `tests/test_outlook.py`; este archivo, `docs/plan/agrupar-por-conversacion/work/M02-handoff.md`, `docs/plan/agrupar-por-conversacion/work/M02-propuestas.md`, `docs/plan/agrupar-por-conversacion/work/M02-evidencia.md`.

## Especificación

Rangos de `docs/changes/agrupar-por-conversacion.md` en el commit `cff21c8` (encabezado y líneas):

- "Lo que no cambia" (proxy COM): 93.
- "Extracción en cada backend y contrato de `MessageRow`" (Outlook clásico): 116-119.
- "Criterios de aceptación": AC-82 (227), AC-84 (231).

## Puntos de entrada en el código

Commit `cff21c8`; si la línea se movió, búscala por el nombre.

- `src/mailquery/backends/outlook.py`: `PR_INTERNET_MESSAGE_ID` (116), `MESSAGE_COLUMNS` (159), `_message_row` (613), `find_message` (1129, lectura de `MESSAGE_COLUMNS[1:]` en 1164), `_hex`.
- `tests/fakes/outlook.py`: `PR_INTERNET_MESSAGE_ID` (190), `ItemSpec` (874), mapa de propiedades (948).
- `tests/test_outlook.py`: grupos `OL-01` a `OL-36`.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- Sin decisiones adicionales a la unidad: solo `PR_CONVERSATION_ID` (`0x30130102`), sin fallback a `PR_CONVERSATION_INDEX` y sin tocar `outlook_com.py`.

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Añadir `PR_CONVERSATION_ID` a `MESSAGE_COLUMNS` y `_message_row` en `outlook.py` | 🟢 |
| 2 | Añadir `PR_CONVERSATION_ID` y `ItemSpec.conversation_id` en `tests/fakes/outlook.py` y escribir `OL-37` en `tests/test_outlook.py` | 🟢 |
| 3 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `OL-37 — PR_CONVERSATION_ID en Outlook` en `tests/test_outlook.py` (Requisitos: RF-68, AC-82, AC-84); definición en `docs/tests/outlook-data.md`, detrás de `OL-28` (o tras el último grupo `OL` del archivo que deje la Fase 0):

- **.01 P.** `query()` lee `PR_CONVERSATION_ID` (16 bytes, incluido `memoryview`) desde `Folder.GetTable` y devuelve 32 caracteres hexadecimales en mayúsculas en `row["conversation_id"]`, sin abrir ningún ítem (`GetItemFromID` con 0 llamadas).
- **.02 P.** `find_message()` lee `PR_CONVERSATION_ID` con `PropertyAccessor.GetProperty` y devuelve el mismo hexadecimal en mayúsculas que `query()`.
- **.03 B.** Ítem sin `PR_CONVERSATION_ID` (`None` o `MAPI_E_NOT_FOUND`) o con binario vacío (`b""`) devuelve `conversation_id: None` en `query()` y `find_message()`.
- **.04 N.** Ningún miembro nuevo se añade a `outlook_com.py` y el doble no registra mutaciones ni llamadas prohibidas al leer `PR_CONVERSATION_ID`.

Tests que cambian: ninguno. Comando: `-k test_ol_37`.

## Documentación

Ninguna.

## Actualizaciones de la unidad

Propón al orquestador:

- Quitar `[pendiente]` de `OL-37` en `docs/tests/outlook-data.md`.
- Contribución a `RC-12` (parte de Outlook, queda `pendiente` hasta que M01 y M03 cierren).

## Gates

Los de `REGLAS.md`: suite completa, `-k test_ol_37`, `-k test_outlook`, `-k test_tc_03`, cobertura de `src/mailquery/backends/outlook.py`, `git diff --check`.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: confirmación de que `src/mailquery/backends/outlook_com.py` no cambió.

## Definition of Done

- `OL-37.01` a `.04` pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `src/mailquery/backends/outlook_com.py` no cambia.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M02-propuestas.md` y `work/M02-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M02**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | `PR_CONVERSATION_ID` en `MESSAGE_COLUMNS` y `_message_row` en hex mayúsculas; `outlook_com.py` intacto. |
| 2026-11-29 | 2 | `PR_CONVERSATION_ID` e `ItemSpec.conversation_id` en el doble; `OL-37.01` a `.04` en `tests/test_outlook.py`. |
| 2026-11-29 | 3 | Suite 1721 tests, OK (skipped=8); `-k test_ol_37`, `-k test_outlook` y `-k test_tc_03` verdes; evidencia y propuestas confirmadas. |
