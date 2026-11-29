# M01 — Lista blanca COM y doble de Outlook

- **Unidad:** `docs/changes/remitente-exchange.md` (contribuye).
- **Oleada / lote:** 1 / 1. **Rama del lote:** `feature/remitente-exchange-lote-1`. **Rama del milestone:** `feature/remitente-exchange-m01`, creada desde el tip de la rama del lote.
- **Commit base:** `abe66ed` (tip de `feature/remitente-exchange-lote-1`). **Línea base de la suite:** 1750 tests, `OK (skipped=8)`, sin fallos conocidos.
- **Directorio de logs:** `/tmp/mailquery-logs/remitente-exchange/M01/`. **Worktree:** `/tmp/mailquery-wt/remitente-exchange-m01` (desviación de entorno, ver `REGISTRO.md`).
- **Depende de:** ninguna. **Lo usan:** M02, M03.
- **ACs:** CR-09 (lista blanca COM y rechazo de la libreta de direcciones).

## Objetivo

Ampliar la lista blanca de solo lectura COM y el doble de Outlook con `Account.CurrentUser`, `Recipient.EntryID`, `NameSpace.CompareEntryIDs` y la propiedad `PR_SENDER_ENTRYID`, manteniendo bloqueada toda la libreta de direcciones y conservando intactos los fixtures y goldens existentes.

## Alcance

- Añadir en `src/mailquery/backends/outlook_com.py`:
  - `Account.CurrentUser` → `"Recipient"` en `READONLY_MEMBERS`.
  - `Recipient.EntryID` → `None` en `READONLY_MEMBERS`.
  - `NameSpace.CompareEntryIDs` → `None` en `READONLY_MEMBERS` y `"CompareEntryIDs"` en `READONLY_METHODS`.
- Añadir en `tests/fakes/outlook.py`:
  - `PR_SENDER_ENTRYID = proptag(0x0C190102)` y su soporte en `ItemSpec.mapi` (devuelto como `memoryview(bytes.fromhex(...))` cuando `ItemSpec.sender_entry_id` está definido, o `_MISSING` si es `None`).
  - `OOM_MEMBERS` actualizado en igualdad exacta con `outlook_com.READONLY_MEMBERS`.
  - `AccountSpec`: `user_entry_id: str | None = None`, `user_name: str = ""`, `current_user_error: int | None = None` (HRESULT opcional para simular fallo COM al leer `CurrentUser`, o `user_entry_id` autogenerado determinísticamente en `add_exchange_account` sin alterar los items existentes).
  - `RecipientSpec`: `entry_id: str | None = None`.
  - `ItemSpec`: `sender_entry_id: str | None = None`.
  - `FakeAccount`: propiedad `CurrentUser` que devuelve un `FakeRecipient` (o lanza `make_com_error(current_user_error, wrapped=True)` si se configuró fallo).
  - `FakeRecipient`: propiedad `EntryID` que devuelve `spec.entry_id or ""`.
  - `FakeNameSpace`: método `CompareEntryIDs(first, second)` en `_METHODS` que soporta igualdad hexadecimal sin distinción de mayúsculas, equivalencias configurables entre formas distintas de EntryID del mismo usuario (D-09) y fallo COM inyectable por `fail_next` o configuración.
- Actualizar `OL-01` en `tests/test_outlook.py`:
  - Verificar en `OL-01.01` que `AddressEntry`, `GetExchangeUser`, `GetExchangeDistributionList` y otros miembros de la libreta (también sobre `account.CurrentUser`) siguen dando `E_INTERNAL` y que `READONLY_MEMBERS == OOM_MEMBERS`.
  - Verificar en `OL-01.04` que `account.CurrentUser` llega envuelto como proxy `Recipient`.
  - Añadir `OL-01.05`: el proxy acepta `Account.CurrentUser`, `Recipient.EntryID` (escalar) y `NameSpace.CompareEntryIDs` (escalar) y sigue rechazando miembros de la libreta de direcciones sobre el `Recipient` devuelto por `CurrentUser`.

## Fuera de alcance

- Lógica de resolución de direcciones en `src/mailquery/backends/outlook.py` (M02).
- Casos de `OL-16` y barrido `OL-30` (M02 y M03).

## Alcance de escritura

`src/mailquery/backends/outlook_com.py`, `tests/fakes/outlook.py`, `tests/test_outlook.py` (solo `OutlookReadOnlyProxyTests` / `OL-01`); este archivo, `docs/plan/remitente-exchange/work/M01-handoff.md`, `docs/plan/remitente-exchange/work/M01-propuestas.md`, `docs/plan/remitente-exchange/work/M01-evidencia.md`.

## Especificación

Rangos de `docs/changes/remitente-exchange.md` en el commit `cff21c8` (encabezado y líneas):

- "Diseño en el driver de Outlook" (columna nueva y lista blanca COM): 97-104.
- "Criterios de aceptación" (CR-09): 130.

## Puntos de entrada en el código

Commit `cff21c8`; si la línea se movió, búscala por el nombre:

- `src/mailquery/backends/outlook_com.py`: `READONLY_MEMBERS` (155-217), `READONLY_METHODS` (220-235).
- `tests/fakes/outlook.py`: proptags (175-205), `OOM_MEMBERS` (217-279), `RecipientSpec` (865), `ItemSpec` (874) y `ItemSpec.mapi` (931-958), `AccountSpec` (989), `FakeNameSpace` (1227-1251), `FakeAccount` (1344-1360), `FakeRecipient` (1619-1645), `FakeOutlook.add_account` / `add_exchange_account` (1945-1972).
- `tests/test_outlook.py`: `OutlookReadOnlyProxyTests` (`test_ol_01_01` a `test_ol_01_04`, 665-830).

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-04.** Los casos nuevos de lista blanca van en `OL-01` (`docs/tests/outlook-runtime.md`), no en un grupo paralelo.
- **D-09.** `FakeNameSpace.CompareEntryIDs` admite formas distintas de EntryID equivalentes para un mismo usuario mediante una relación de equivalencia configurable en `FakeOutlook`, además de igualdad hexadecimal sin distinción de mayúsculas.
- **R-02.** `ItemSpec.sender_entry_id` y `RecipientSpec.entry_id` son `None` por defecto para no alterar ningún fixture ni golden existente.
- **R-03.** `outlook_com.READONLY_MEMBERS` y `tests.fakes.outlook.OOM_MEMBERS` (así como `READONLY_METHODS` y `_METHODS`) se actualizan juntos en este milestone.

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Lista blanca en `outlook_com.py` (`Account.CurrentUser`, `Recipient.EntryID`, `NameSpace.CompareEntryIDs`) | 🟢 |
| 2 | Soporte en `tests/fakes/outlook.py` (`PR_SENDER_ENTRYID`, specs, clases COM y `CompareEntryIDs`) | 🟢 |
| 3 | Tests `OL-01.01`, `OL-01.04` y `OL-01.05` en `tests/test_outlook.py` | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Casos en `OL-01 — Proxy de solo lectura` en `tests/test_outlook.py` (Requisitos: RNF-01; definición en `docs/tests/outlook-runtime.md`):

- **`.01` (actualizado, N):** sigue rechazando miembros fuera de la lista blanca y de la libreta, y verifica `READONLY_MEMBERS == OOM_MEMBERS` y `_METHODS`.
- **`.04` (actualizado, P):** incluye `("Recipient", account.CurrentUser)` entre los objetos envueltos.
- **`.05` (nuevo, P/N):** el proxy acepta `Account.CurrentUser` (envuelto como `Recipient`), `Recipient.EntryID` (escalar) y `NameSpace.CompareEntryIDs` (escalar), y rechaza con `E_INTERNAL` `AddressEntry`, `GetExchangeUser`, `GetExchangeDistributionList` y `Address` sobre el `Recipient` de `CurrentUser` sin tocar el fake.

Comandos: `-k test_ol_01`, `-k test_ol_30`.

## Documentación

Ninguna (el orquestador actualiza `docs/tests/outlook-runtime.md` a partir de las propuestas).

## Actualizaciones de la unidad

Propón al orquestador en `work/M01-propuestas.md`:

- Quitar `[pendiente]` de `OL-01.05` y `[por actualizar]` de `OL-01.04` en `docs/tests/outlook-runtime.md`.
- Marcar `CR-09` como cubierto en `TRAZABILIDAD.md`.

## Gates

Los de `REGLAS.md`: suite completa, `-k test_ol_01`, `-k test_ol_30`, `-k test_tc_03`, cobertura de `src/mailquery/backends/outlook_com.py`, `git diff --check`.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`.

## Definition of Done

- `OL-01` (incluidos `.01`, `.04` y `.05`) y `OL-30` pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base y ningún golden cambia.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M01-propuestas.md` y `work/M01-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M01**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | Lista blanca COM ampliada con `Account.CurrentUser`, `Recipient.EntryID` y `NameSpace.CompareEntryIDs`. |
| 2026-11-29 | 2 | Doble: `PR_SENDER_ENTRYID`, `sender_entry_id`/`entry_id`, `CurrentUser`, `CompareEntryIDs` y equivalencias de EntryID (D-09). |
| 2026-11-29 | 3 | `OL-01.01` y `OL-01.04` ampliados y `OL-01.05` añadido; los tres verdes solos. |
| 2026-11-29 | 4 | Suite `OK (skipped=8)`; `OL-01`, `OL-30` y `TC-03` verdes; cobertura 91.7 % del proyecto. |
