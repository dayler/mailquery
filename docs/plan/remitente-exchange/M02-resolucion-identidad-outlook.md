# M02 — Resolución de identidad Exchange en el driver

- **Unidad:** `docs/changes/remitente-exchange.md` (contribuye).
- **Oleada / lote:** 2 / 1. **Rama del lote:** `feature/remitente-exchange-lote-1`. **Rama del milestone:** `feature/remitente-exchange-m02`, creada desde el tip de la rama del lote.
- **Commit base:** `45605f6` (tip de `feature/remitente-exchange-lote-1`, con M01 integrado). **Línea base de la suite:** 1751 tests, `OK (skipped=8)`, sin fallos conocidos.
- **Directorio de logs:** `/tmp/mailquery-logs/remitente-exchange/M02/`. **Worktree:** `/tmp/mailquery-wt/remitente-exchange-m02` (desviación de entorno, ver `REGISTRO.md`).
- **Depende de:** M01 (lista blanca COM y doble de Outlook), integrado en el lote 1. **Lo usan:** M03.
- **ACs:** CR-01 (driver), CR-02, CR-03, CR-04, CR-05, CR-07 (driver), CR-08.

## Objetivo

Implementar en `src/mailquery/backends/outlook.py` la regla 2 de resolución de direcciones para remitentes y destinatarios de Exchange sin dirección SMTP, comparando su EntryID con las identidades Exchange del perfil bajo carga perezosa y caché en memoria por comando, y cubrirlo en `OL-16`.

## Alcance

- Añadir `PR_SENDER_ENTRYID = PROPTAG + "0C190102"` en `src/mailquery/backends/outlook.py` e incluirlo en `MESSAGE_COLUMNS` (así queda leído tanto por `_table_rows` como por `find_message` vía `MESSAGE_COLUMNS[1:]`).
- Añadir en `OutlookBackend`:
  - Estado por comando: caché de identidades Exchange (`_exchange_identities: list[tuple[str, str]] | None = None`) y caché de resolución por EntryID normalizado (`_exchange_entry_cache: dict[str, str] = {}`).
  - Carga perezosa de identidades Exchange: solo cuando la regla 2 se invoca por primera vez, recorre `session.Accounts` (1..Count), toma las cuentas con `AccountType == OL_EXCHANGE`, lee `SmtpAddress` y `CurrentUser.EntryID`, omite las cuentas sin `SmtpAddress`, sin `EntryID` o que fallen con `ComCallError`, sin error ni warning.
  - Resolución por EntryID: normaliza el EntryID (`_hex` si es binario, `_text(v).strip().upper()` si es texto); si está vacío devuelve `""`; si está en caché devuelve el valor recordado; si no, compara con `session.CompareEntryIDs(entry_id, user_entry_id)` contra cada identidad hasta la primera coincidencia (capturando `ComCallError` por par como "sin coincidencia", dejando propagar `E_CLIENT_TIMEOUT` y `E_INTERNAL`), memoriza el resultado y lo devuelve.
  - En `_message_row`: si `_smtp_address(...)` devuelve `""`, aplica la regla 2 con `props.get(PR_SENDER_ENTRYID)`.
  - En `recipients`: si `_recipient_address(recipient.PropertyAccessor)` devuelve `""`, lee `recipient.EntryID` (capturando `ComCallError`) y aplica la regla 2.
  - Actualizar docstrings de `OutlookBackend.recipients` y funciones tocadas para describir el comportamiento actual sin citar documentos ni IDs.
- Actualizar `OL-16.03` en `tests/test_outlook.py` (`OutlookAddressTests`) para añadir, además del caso existente de `item_matrix` (sin alterar `item_matrix`), un subtest con un `FakeOutlook` propio cuyo remitente `EX` no tiene `PR_SENDER_SMTP_ADDRESS`, lleva un DN interno de Exchange en `PR_SENDER_EMAIL_ADDRESS` y tiene un `PR_SENDER_ENTRYID` no vacío que no coincide con el usuario de ninguna cuenta (comprobando `sender_address == ""`, `sender_name` conservado, sin DN en la salida y `CompareEntryIDs` invocado), y añadir `OL-16.04` a `OL-16.09`, verificando que `OL-16.01` y `OL-16.02` siguen verdes.

## Fuera de alcance

- Lista blanca COM y cambios en `tests/fakes/outlook.py` (ya hechos en M01; si falta algún comportamiento en el doble, vuelve al orquestador).
- Pruebas punta a punta de CLI (`search`/`new`/`show`, `--from`, `--group-by domain`), barrido `OL-30` y verificación de macOS (M03).

## Alcance de escritura

`src/mailquery/backends/outlook.py`, `tests/test_outlook.py` (solo `OutlookAddressTests` / `OL-16`); este archivo, `docs/plan/remitente-exchange/work/M02-handoff.md`, `docs/plan/remitente-exchange/work/M02-propuestas.md`, `docs/plan/remitente-exchange/work/M02-evidencia.md`.

## Especificación

Rangos de `docs/changes/remitente-exchange.md` en el commit `cff21c8` (encabezado y líneas):

- "Dirección de `from`, `to` y `cc` en Outlook": 71-95.
- "Diseño en el driver de Outlook": 97-104.
- "Criterios de aceptación" (CR-01 a CR-05, CR-07, CR-08): 122-129.

## Puntos de entrada en el código

Commit `cff21c8`; si la línea se movió, búscala por el nombre:

- `src/mailquery/backends/outlook.py`: `PR_SENDER_*` (110-113), `MESSAGE_COLUMNS` (159-175), `OutlookBackend.__init__` (389-440), `_message_row` (613-642), `recipients` (901-935), `find_message` (1129-1168), `_delivery_accounts` (1525-1548), `_hex` / `_text` / `_smtp_address` / `_recipient_address` (1874-1916).
- `tests/test_outlook.py`: `OutlookAddressTests` (`test_ol_16_01` a `test_ol_16_03`, 2213-2259).

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-04.** Todos los casos nuevos del driver van en `OL-16` (`docs/tests/outlook-data.md`).
- **D-06.** Normalización de EntryID binario (`_hex`) y texto (`_text(v).strip().upper()`); clave de caché en memoria por comando; EntryID vacío no dispara regla 2.
- **D-07.** `ComCallError` al leer `CurrentUser`/`EntryID`/`SmtpAddress` o en `CompareEntryIDs` cuenta como "sin coincidencia" sin error ni warning; `E_CLIENT_TIMEOUT` y `E_INTERNAL` siguen propagándose.
- **D-08.** Solo cuentas `OL_EXCHANGE` con `SmtpAddress` y `CurrentUser.EntryID` no vacíos; carga perezosa única por comando en orden de `session.Accounts`; parada en la primera coincidencia.

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Añadir `PR_SENDER_ENTRYID` y carga/caché de identidades Exchange en `outlook.py` | 🟢 |
| 2 | Integrar regla 2 en `_message_row` y `recipients` (incluyendo manejo de `ComCallError`) | 🟢 |
| 3 | Actualizar `OL-16.03` e implementar `OL-16.04` a `OL-16.09` en `tests/test_outlook.py` | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Casos nuevos en `OL-16 — Direcciones` en `tests/test_outlook.py` (Requisitos: RF-10, PRD §11.3; definición en `docs/tests/outlook-data.md`):

- **`.04` P (CR-01 driver):** item en Enviados con remitente `EX`, sin `PR_SENDER_SMTP_ADDRESS` y `PR_SENDER_ENTRYID` equivalente al usuario de la cuenta A (también con forma distinta de EntryID reconocida por `CompareEntryIDs`) ⇒ `sender_address` = dirección de A y `sender_name` del item, tanto en `query` como en `find_message`.
- **`.05` P (CR-02):** el mismo item en otra carpeta de A, en un PST local y en el store de una segunda cuenta Exchange B ⇒ `sender_address` = dirección de A.
- **`.06` P (CR-03):** item con `PR_SENDER_SMTP_ADDRESS` (alias distinto de la dirección de la cuenta A) y `PR_SENDER_ENTRYID` del usuario de A ⇒ conserva la dirección del item y no dispara la regla 2.
- **`.07` P/N (CR-05):** destinatarios `to` y `cc` de tipo `EX` sin `PR_SMTP_ADDRESS` con `EntryID` del usuario de una cuenta ⇒ dirección de esa cuenta; otro destinatario `EX` sin coincidencia ⇒ `""` conservando `name` y sin DN interno.
- **`.08` N (CR-07):** una cuenta cuya `CurrentUser` falla con `ComCallError` (o sin `SmtpAddress`) no completa direcciones; otra cuenta Exchange sana sigue funcionando; `CompareEntryIDs` que falla con `ComCallError` cuenta como "sin coincidencia"; sin error ni warning.
- **`.09` B (CR-08):** una consulta donde todos los remitentes/destinatarios ya traen SMTP no llama a `Account.CurrentUser` ni a `CompareEntryIDs` (`CallLog` con 0 llamadas); con varios items que comparten el mismo `PR_SENDER_ENTRYID`, `Account.CurrentUser` se lee una sola vez por cuenta Exchange y cada EntryID distinto se compara como mucho una vez con cada identidad.

Caso existente ampliado: `OL-16.03` (cubre CR-04: mantiene el caso existente de `item_matrix` y añade un subtest con `FakeOutlook` propio para un remitente `EX` sin `PR_SENDER_SMTP_ADDRESS`, con DN interno de Exchange en `PR_SENDER_EMAIL_ADDRESS` y `PR_SENDER_ENTRYID` no vacío distinto de cualquier usuario de cuenta ⇒ `sender_address == ""`, conserva `sender_name`, sin DN interno en la salida y `CompareEntryIDs` invocado).

Comandos: `-k test_ol_16`, `-k test_ol_`.

## Documentación

Ninguna (el orquestador actualiza `docs/tests/outlook-data.md` a partir de las propuestas).

## Actualizaciones de la unidad

Propón al orquestador en `work/M02-propuestas.md`:

- Quitar `[pendiente]` de `OL-16.04` a `OL-16.09` y `[por actualizar]` de `OL-16.03` en `docs/tests/outlook-data.md`.
- Marcar `CR-02`, `CR-03`, `CR-04`, `CR-05`, `CR-08` como cubiertos (y `CR-01` y `CR-07` parciales en driver) en `TRAZABILIDAD.md`.

## Gates

Los de `REGLAS.md`: suite completa, `-k test_ol_16`, `-k test_ol_01`, `-k test_ol_30`, `-k test_tc_03`, cobertura de `src/mailquery/backends/outlook.py`, `git diff --check`.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`.

## Definition of Done

- `OL-16.01` a `OL-16.09` pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base y ningún golden cambia.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M02-propuestas.md` y `work/M02-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M02**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | `PR_SENDER_ENTRYID` en `MESSAGE_COLUMNS`; identidades Exchange y caché por comando. |
| 2026-11-29 | 2 | Regla 2 en `_message_row` y en `recipients`, con `ComCallError` como "sin coincidencia". |
| 2026-11-29 | 3 | `OL-16.03` ampliado y `OL-16.04` a `OL-16.09` añadidos; los nueve verdes solos. |
| 2026-11-29 | 4 | Suite `OK (skipped=8)`; `-k test_ol_` verde; cobertura 91.7 % del proyecto. |
