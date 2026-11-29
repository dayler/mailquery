# M01 — Campo `mailbox` como cadena `"<etiqueta>/<path>"` y `--group-by mailbox`

- **Unidad:** `docs/changes/salida-compacta.md` (contribuye).
- **Oleada / lote:** 1 / 1. **Rama del lote:** `feature/salida-compacta-lote-1`. **Rama del milestone:** `feature/salida-compacta-m01`, creada desde el tip de la rama del lote.
- **Commit base:** (lo da el orquestador al lanzar; cópialo aquí en tu primer commit). **Línea base de la suite:** (la da el orquestador al lanzar, con fallos y saltos conocidos; cópiala aquí). **Directorio de logs:** `../mailquery-logs/salida-compacta/M01/`.
- **Depende de:** ninguno. **Lo usan:** M04.
- **ACs:** AC-93, AC-94.

## Objetivo

Emitir `mailbox` siempre como cadena `"<etiqueta>/<path>"` en `search`, `new`, `show` y `search --group-by mailbox`, sin cambiar el comando `mailboxes` ni añadir `--compact-mailbox`.

## Alcance

- `src/mailquery/search.py`:
  - Sustituir el objeto `mailbox` de 6 claves (`_mailbox_payload`) por la cadena `"<etiqueta>/<path>"` (helper `_mailbox_label_path(accounts, mailbox) -> str`):
    - `<etiqueta>` es `account.label`, o `account.uuid` si no hay etiqueta (`W_ACCOUNT_LABELS_UNAVAILABLE` o cuenta sin etiqueta).
    - Solo se unen con `/` las partes no vacías: `"<etiqueta>/<path>"`, `"<path>"` sin cuenta (`account_uuid` vacío), `"<etiqueta>"` sin `path`, `""` sin ambos; nunca `null`.
  - Actualizar `_group_value`, `_group_identity` y `_group_sort_value`: para `key == "mailbox"`, el valor es esa misma cadena `"<etiqueta>/<path>"`, con identidad escalar `(key, value)` y orden ascendente `(0, str(value))` igual que el resto de claves escalares; `account` sigue devolviendo la etiqueta de la cuenta.
  - Mantener la omisión de `mailbox` en `groups[].messages[]` cuando `mailbox` es clave de `--group-by`, incluso con `--fields mailbox` o `--fields all`.
  - Mantener intacto el comando `mailboxes` (`accounts[].mailboxes[]`) y mantener `mailbox` excluido de A2/A4 y señales de enlaces.
- Actualizar los tests existentes y goldens de `tests/fixtures/expected/` que esperaban el objeto `mailbox` de 6 claves o `{"account", "path"}`.
- Añadir los grupos `UT-FLD-09`, `UT-GRP-12`, `OL-39` y `UT-MD-10`.

## Fuera de alcance

- Flag global `--compact` y serialización compacta en `output.py` / `cli.py` (M02).
- Servidor MCP (M03) y documentación de usuario (M04).

## Alcance de escritura

`src/mailquery/search.py`, `tests/test_fields.py`, `tests/test_group_count.py`, `tests/test_search.py`, `tests/test_outlook.py`, `tests/test_multidriver.py`, `tests/test_content_wiring.py`, `tests/test_integration.py` (solo goldens y aserciones de `mailbox`), `tests/fixtures/expected/`; este archivo, `docs/plan/salida-compacta/work/M01-handoff.md`, `docs/plan/salida-compacta/work/M01-propuestas.md`, `docs/plan/salida-compacta/work/M01-evidencia.md`.

## Especificación

Rangos de `docs/changes/salida-compacta.md` en el commit `cff21c8`:

- "Lo que no cambia": 57-66.
- RF-91: 70-84.
- Ejemplos de `mailbox` y `--group-by mailbox`: 117-180.
- Criterios: AC-93 (223), AC-94 (225).

## Puntos de entrada en el código

Commit `cff21c8` (recolocar tras conciliación de `show-varios-uid` en fase 0):

- `src/mailquery/search.py`: `_group_value` (2105-2128), `_group_identity` (2131-2135), `_group_sort_value` (2181-2187), `_group_row_fields` (2190-2195), `_mailbox_payload` (2493-2508), `_account_payload` (2511-2520).
- `tests/test_fields.py`, `tests/test_group_count.py`, `tests/test_outlook.py`, `tests/test_multidriver.py`, `tests/test_content_wiring.py`.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-05.** La deuda de README/skill/INTERFACES queda para M04.

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Tests `UT-FLD-09`, `UT-GRP-12`, `OL-39`, `UT-MD-10` en rojo | ⚪ |
| 2 | Formato `"<etiqueta>/<path>"` y `--group-by mailbox` en `search.py` | ⚪ |
| 3 | Actualización de tests existentes y goldens | ⚪ |
| 4 | Gates, evidencia cruda y propuestas | ⚪ |

## Tests

- Grupo nuevo `UT-FLD-09 — Campo mailbox como cadena en search, new y show` en `tests/test_fields.py` (Requisitos: RF-52, RF-68, RF-69, RF-91, AC-93); en `docs/tests/output-shape.md`:
  - **.01 P.** `search --fields mailbox`, `new --fields mailbox`, `show --fields mailbox` y sus variantes `--fields all` emiten `"mailbox": "<etiqueta>/<path>"` (cadena), nunca objeto.
  - **.02 B.** Respaldo con `W_ACCOUNT_LABELS_UNAVAILABLE` o cuenta sin etiqueta usa `<uuid>/<path>`; sin cuenta da `<path>`; sin `path` da `<etiqueta>`; sin ambos da `""` (nunca `null`).
  - **.03 N.** `mailbox` con caracteres de control/URLs no pasa por A2 ni A4 ni dispara señales de enlaces; `--compact-mailbox` no existe (`E_USAGE`).
- Grupo nuevo `UT-GRP-12 — Agrupación --group-by mailbox como cadena` en `tests/test_group_count.py` (Requisitos: RF-70, RF-91, AC-94); en `docs/tests/output-shape.md`:
  - **.01 P.** `groups[].mailbox` es cadena `"<etiqueta>/<path>"`; empates por fecha ordenan ascendentemente por esa cadena.
  - **.02 P.** `groups[].messages[]` omite `mailbox` incluso con `--fields mailbox` o `--fields all`; `mailboxes` sigue devolviendo `accounts[].mailboxes[]` sin cambios.
  - **.03 N.** Con caracteres invisibles/de control y URLs en la etiqueta de cuenta y en `name`/`path`/`url` de la carpeta, ni `groups[].mailbox` ni `accounts[].mailboxes.{name, path, url}` pasan por A2 ni por A4.
- Grupo nuevo `OL-39 — Paridad de mailbox como cadena en Outlook` en `tests/test_outlook.py` (Requisitos: RF-91, AC-93, AC-94); en `docs/tests/outlook-runtime.md`:
  - **.01 P.** `search --fields mailbox`, `new --fields mailbox`, `show --fields mailbox`, sus variantes `--fields all` y `search --group-by mailbox` en Outlook emiten `"<etiqueta>/<path>"`.
- Grupo nuevo `UT-MD-10 — Paridad de mailbox como cadena en plugins` en `tests/test_multidriver.py` (Requisitos: RF-91, AC-93, AC-94); en `docs/tests/plugins.md`:
  - **.01 P.** `search --fields mailbox`, `new --fields mailbox`, `show --fields mailbox`, sus variantes `--fields all` y `search --group-by mailbox` con plugin emiten `"<etiqueta>/<path>"`.

Comando: `-k ut_fld_09 -k ut_grp_12 -k ol_39 -k ut_md_10`.

## Documentación

Ninguna (M04).

## Actualizaciones de la unidad

Propón al orquestador quitar `[pendiente]` de `UT-FLD-09`, `UT-GRP-12`, `OL-39`, `UT-MD-10` y `[por actualizar]` de los casos existentes resueltos, y pasar a `implementado` las filas RC de `mailbox` (RC-06, RC-07, RC-08, RC-17, RC-19).

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_fld_09 -k ut_grp_12 -k ol_39 -k ut_md_10`, `-k test_tc_03`, cobertura de `src/mailquery/search.py`, `git diff --check`.

## Datos crudos de evidencia

Los de `REGLAS.md`, más la lista de goldens regenerados y el motivo de cada cambio.

## Definition of Done

- Todos los casos nuevos pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M01-propuestas.md` y `work/M01-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M01**

| Fecha | Fase | Nota |
|---|---|---|
