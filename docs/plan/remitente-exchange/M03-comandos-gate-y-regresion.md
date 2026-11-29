# M03 — Comandos CLI, gate de solo lectura y regresión

- **Unidad:** `docs/changes/remitente-exchange.md` (la completa).
- **Oleada / lote:** 3 / 1. **Rama del lote:** `feature/remitente-exchange-lote-1`. **Rama del milestone:** `feature/remitente-exchange-m03`, creada desde el tip de la rama del lote.
- **Commit base:** `28d592d` (tip de `feature/remitente-exchange-lote-1`, con M02 integrado). **Línea base de la suite:** 1757 tests, `OK (skipped=8/9)`, sin fallos conocidos.
- **Directorio de logs:** `/tmp/mailquery-logs/remitente-exchange/M03/`. **Worktree:** `/tmp/mailquery-wt/remitente-exchange-m03` (desviación de entorno, ver `REGISTRO.md`).
- **Depende de:** M02 (resolución de identidad Exchange en el driver), integrado en el lote 1. **Lo usan:** nadie.
- **ACs:** CR-01 (CLI `search`, `new`, `show`), CR-06 (`--from`, `--group-by domain`), CR-07 (CLI exit 0 sin warnings nuevos), CR-10 (macOS sin cambios), CR-11 (suite completa).

## Objetivo

Verificar a través de la CLI (`search`, `new`, `show`, `--from` y `--group-by domain`) que la dirección completada por la regla 2 se propaga a todos los usos, cubrir la regla 2 en el barrido de solo lectura `OL-30`, y confirmar que la salida en macOS y la suite completa pasan sin regresiones.

## Alcance

- Añadir en `tests/test_outlook.py` una subclase de `_OutlookCliCase` (por ejemplo `OutlookAddressCliTests`) para los casos CLI de `OL-16`:
  - `OL-16.10`: ejecución por CLI de `search`, `new` y `show` sobre un item de Enviados con remitente `EX` sin `PR_SENDER_SMTP_ADDRESS` y con `PR_SENDER_ENTRYID` del usuario de la cuenta A (y un destinatario `to`/`cc` sin `PR_SMTP_ADDRESS` con `EntryID` del usuario); exit 0, `from.address` y `to`/`cc` con la dirección de A, `name` intacto y sin warnings nuevos. También con una cuenta cuya `CurrentUser` falla ⇒ exit 0 y sin warnings nuevos.
  - `OL-16.11`: `search --from <dirección de A>` devuelve el item completado por la regla 2, y `search --group-by domain` lo cuenta bajo el dominio de A (y no en dominio vacío).
- Ampliar el barrido de solo lectura `OL-30` (`tests/test_outlook.py`, y `tests/fakes/outlook.py` solo si hace falta un item de Enviados sin SMTP con `sender_entry_id` del usuario en el fixture del barrido) para que `OL-30` ejercite `Account.CurrentUser`, `Recipient.EntryID` y `NameSpace.CompareEntryIDs` y compruebe 0 mutaciones, 0 asignaciones, miembros ⊆ lista blanca y 0 llamadas a la libreta de direcciones.
- Verificar CR-10 y CR-11 ejecutando los tests de Apple Mail / integración (`-k test_ut_sr_`, `-k test_tc_01`, `-k test_tc_02`, `-k test_tc_03`), `doc_14`, `doc_15` y la suite completa, confirmando que ningún archivo de Apple Mail ni ningún golden cambió.

## Fuera de alcance

- Cambios en `src/` (si algún test revela un defecto en `src/mailquery/backends/outlook.py` o `outlook_com.py`, releva al orquestador).
- Edición de documentos compartidos (`docs/tests/`, `docs/changes/`, `docs/prd/`): solo propuestas.

## Alcance de escritura

`tests/test_outlook.py` (subclase de `_OutlookCliCase` para `OL-16.10`–`OL-16.11`, y `OutlookReadOnlyGateTests` / `OL-30`), `tests/fakes/outlook.py` (solo si el fixture del barrido `OL-30` necesita un item adicional, sin alterar fixtures ni goldens existentes); este archivo, `docs/plan/remitente-exchange/work/M03-handoff.md`, `docs/plan/remitente-exchange/work/M03-propuestas.md`, `docs/plan/remitente-exchange/work/M03-evidencia.md`.

## Especificación

Rangos de `docs/changes/remitente-exchange.md` en el commit `cff21c8` (encabezado y líneas):

- "Dirección de `from`, `to` y `cc` en Outlook" (regla "Mismo dato en todos los usos" y "macOS"): 87-88.
- "Criterios de aceptación" (CR-01, CR-06, CR-07, CR-10, CR-11): 122, 127-128, 131-132.
- "Documentos consumidores" y "Checklist de conciliación" (`CL-06`): 162-186.

## Puntos de entrada en el código

Commit `cff21c8`; si la línea se movió, búscala por el nombre:

- `tests/test_outlook.py`: `_OutlookCliCase` (616), `OutlookAddressTests` (2213-2259), `OutlookReadOnlyGateTests` (`sweep` y `test_ol_30_01` a `test_ol_30_05`, 3770-3915).
- `tests/fakes/outlook.py`: `FakeOutlook.item_matrix` (2210-2278) o el fixture usado en `OutlookReadOnlyGateTests.sweep`.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-04.** Los casos CLI van como `OL-16.10` y `OL-16.11` en `docs/tests/outlook-data.md`.
- **R-02.** No modificar ningún item existente de `default()` ni `item_matrix()` que afecte a `OL-16.03` o a los goldens de `tests/fixtures/expected/outlook/`.
- **R-04.** El barrido `OL-30` debe alcanzar `Account.CurrentUser`, `Recipient.EntryID` y `NameSpace.CompareEntryIDs` con 0 mutaciones y 0 asignaciones.

## Fases

**Tabla: Fases de M03**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Implementar `OL-16.10` y `OL-16.11` en `tests/test_outlook.py` | 🟢 |
| 2 | Ejercitar la regla 2 en el barrido `OL-30` y comprobar los miembros alcanzados | 🟢 |
| 3 | Verificar no regresión de macOS (`UT-SR`, `TC-01`, `TC-02`, `TC-03`), `doc_14`, `doc_15` y suite completa | 🟢 |
| 4 | Gates, evidencia cruda y propuestas finales para la unidad | 🟢 |

## Tests

Casos nuevos en `OL-16 — Direcciones` en `tests/test_outlook.py` (Requisitos: RF-10, PRD §11.3; definición en `docs/tests/outlook-data.md`):

- **`.10` P (CR-01 CLI, CR-07 CLI):** `search`, `new` y `show` por CLI sobre un item de Enviados `EX` sin `PR_SENDER_SMTP_ADDRESS` con `PR_SENDER_ENTRYID` del usuario de la cuenta A (y destinatarios `to` y `cc` sin `PR_SMTP_ADDRESS` con `EntryID` del usuario de la cuenta A) ⇒ `from.address`, `to[0].address` y `cc[0].address` = dirección de A, `name` intacto, exit 0 y sin warnings nuevos; con `CurrentUser` fallando en una cuenta ⇒ exit 0 y sin warnings nuevos.
- **`.11` P (CR-06):** `search --from <dirección de A>` devuelve el item completado por la regla 2, y `search --group-by domain` lo agrupa bajo el dominio de A.

Actualización en `OL-30 — Gate de solo lectura de Outlook` (`tests/test_outlook.py`):

- **`.01` P:** el barrido alcanza `("Account", "CurrentUser")`, `("Recipient", "EntryID")` y `("NameSpace", "CompareEntryIDs")` además de los miembros de contenido actuales, con todos los miembros invocados ⊆ `OOM_MEMBERS`, 0 asignaciones y 0 mutaciones.

Comandos: `-k test_ol_16`, `-k test_ol_30`, `-k test_tc_`, `-k doc_14`, `-k doc_15`.

## Documentación

Ninguna (el orquestador actualiza `docs/tests/outlook-data.md` y `docs/tests/outlook-runtime.md` a partir de las propuestas; `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `docs/INTERFACES.md` no cambian).

## Actualizaciones de la unidad

Propón al orquestador en `work/M03-propuestas.md`:

- Quitar `[pendiente]` de `OL-16.10` y `OL-16.11` en `docs/tests/outlook-data.md`, y quitar `[por actualizar]` de `OL-30.01` en `docs/tests/outlook-runtime.md` reflejando el barrido con la regla 2 (`Account.CurrentUser`, `Recipient.EntryID`, `NameSpace.CompareEntryIDs`).
- En `docs/changes/remitente-exchange.md`: pasar `RC-01`, `RC-02` y `RC-03` de `pendiente` a `implementado`; pasar `docs/tests/outlook-data.md` y `docs/tests/outlook-runtime.md` a `actualizado`; pasar el estado de la unidad a `implementado`.
- Marcar `CR-01`, `CR-06`, `CR-07`, `CR-10` y `CR-11` como cubiertos en `TRAZABILIDAD.md`.

## Gates

Los de `REGLAS.md`: suite completa, `-k test_ol_16`, `-k test_ol_30`, `-k test_tc_01`, `-k test_tc_02`, `-k test_tc_03`, `-k doc_14`, `-k doc_15`, cobertura de `src/mailquery/backends/outlook.py` y `src/mailquery/backends/outlook_com.py`, `git diff --check`.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: confirmación de que `git diff` contra `develop` no toca `src/mailquery/backends/apple_mail.py` ni ningún golden de `tests/fixtures/expected/`.

## Definition of Done

- `OL-16.10`, `OL-16.11` y `OL-30` pasan solos y en la suite.
- Los tests de macOS (`UT-SR`, `TC-01`, `TC-02`, `TC-03`), `doc_14`, `doc_15` y la suite completa pasan sin fallos nuevos frente a la línea base.
- `git diff --stat` solo muestra archivos del alcance de escritura y ningún golden cambió.
- Fases en 🟢; `work/M03-propuestas.md` y `work/M03-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M03**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | `OutlookAddressCliTests`: `OL-16.10` (tres casos) y `OL-16.11`. |
| 2026-11-29 | 2 | El barrido `OL-30` añade un escenario con Enviados del usuario; alcanza `Account.CurrentUser`, `Recipient.EntryID` y `NameSpace.CompareEntryIDs`. |
| 2026-11-29 | 3 | `UT-SR`, `TC-01` a `TC-03`, `doc_14` y `doc_15` verdes; suite completa `OK`. |
| 2026-11-29 | 4 | Suite `OK (skipped=9)`; cobertura 91.7 % del proyecto; ningún golden tocado. |
