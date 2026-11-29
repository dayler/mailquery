# M05 — Varios uids con Outlook y con plugins

- **Unidad:** `docs/changes/show-varios-uid.md` (contribuye).
- **Oleada / lote:** 5 / 2. **Rama del lote:** `feature/show-varios-uid-lote-2`. **Rama del milestone:** `feature/show-varios-uid-m05`, creada desde el tip de la rama del lote.
- **Commit base:** `d220c8b`. **Línea base de la suite:** 1805 tests, `OK (skipped=10)`.
- **Directorio de logs:** `/tmp/mailquery-logs/show-varios-uid/M05/` (desviación de entorno de `REGLAS.md`).
- **Depende de:** M04 (varios uids en `show`), integrado en el lote 2. **Lo usan:** nadie.
- **ACs:** AC-85 (Windows), AC-68; RF-90 con uids de varios drivers y de plugins.

## Objetivo

Comprobar, y corregir si hace falta, que `show` con varios uids cumple RF-90 con el driver de Outlook y con drivers de plugin, también mezclados en una llamada, y que `--show-native-id` vale para todos los uids.

## Alcance

- Tests de Outlook sobre el doble y de plugins sobre `tests/fakes/plugin.py`.
- Correcciones en `cli.py` o `search.py` si un caso falla por un defecto de M04; cada una se anota en la evidencia.
- OL-36.01 y UT-SNI-01 con `messages[].uid`, si M04 no los dejó así.

## Fuera de alcance

- Servidor MCP (M06) y documentación (M07).
- Los drivers (`src/mailquery/backends/`): si un caso no se puede cumplir sin tocarlos, es una vuelta al orquestador.

## Alcance de escritura

`src/mailquery/cli.py`, `src/mailquery/search.py`; `tests/test_outlook.py`, `tests/test_multidriver.py`, `tests/test_show_native_id.py`, `tests/fakes/plugin.py` (solo para añadir comportamientos de prueba); este archivo, `docs/plan/show-varios-uid/work/M05-handoff.md`, `docs/plan/show-varios-uid/work/M05-propuestas.md`, `docs/plan/show-varios-uid/work/M05-evidencia.md`.

## Especificación

Rangos de `docs/changes/show-varios-uid.md` en el commit `f10218a` (encabezado y líneas):

- RF-90, condiciones "Una ejecución" a "Warnings": 78-88.
- "Criterios de aceptación": AC-85 (240), AC-68 (258).

## Puntos de entrada en el código

Commit `f10218a`; si la línea se movió, búscala por el nombre. Las líneas de `cli.py` y `search.py` cambiaron con M04: búscalas por nombre.

- `src/mailquery/cli.py`: `_require_command_driver_in_scope`, `_open_drivers`, `_validate_command_native_id` y el orquestador de `show` que dejó M04.
- `src/mailquery/search.py`: `run_show` y `_excluded_store_error`.
- Tests: `show` en `tests/test_outlook.py` (2604) y OL-36 (6186); `ShowPluginTest` en `tests/test_multidriver.py` (769); `PluginShowNativeIdTests` en `tests/test_show_native_id.py` (169); `tests/fakes/plugin.py`.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-05.** El prefijo de un driver no instalado no para la llamada: ese uid va a `failed[]` con el `E_DRIVER_UNKNOWN` de hoy.
- **D-08.** Cada elemento de `failed[]` es `{"uid", "code", "message", "hint"}` con el uid tal como se pidió y el `code`, el `message` y el `hint` del objeto de error de un `show` aislado de ese uid, con el mismo saneado.
- **D-13.** Dos uids son el mismo mensaje si tienen el mismo driver y la misma parte nativa tras validarlos (el id corto legado y `outlook:<id corto>`, también).
- **D-18.** Solo `invalid_uid` y `not_found` de un plugin, al validar la parte nativa o al buscar el mensaje, son fallos por uid; cualquier otro fallo del driver (`E_PLUGIN_FAILED`, `E_CLIENT_TIMEOUT`, carga del driver) hace fallar la llamada.

## Fases

**Tabla: Fases de M05**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Tests de OL-40 | 🟢 |
| 2 | Tests de UT-MD-10 | 🟢 |
| 3 | Correcciones de `cli.py` o `search.py` que pidan los tests | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `OL-40 — Varios uids en Outlook` en `tests/test_outlook.py` (Requisitos: RF-90, AC-85, AC-68); definición en `docs/tests/outlook-runtime.md`, detrás de OL-39:

- **.01 P.** `show A B C A` sobre el doble, con `C` un id corto que no está en la caché de ids nativos: exit 0, `messages[]` con `A` y `B` una vez cada uno, `failed[]` con el `code`, `message` y `hint` de `show C`, `not_delivered: []` y `content_notice`; el lock se toma una vez y la sesión de Outlook se abre una vez.
- **.02 P.** El id corto legado y `outlook:<id corto>` del mismo mensaje: un solo elemento en `messages[]`.
- **.03 P.** `--show-native-id` con dos uids: cada `messages[].uid` es `outlook:<EntryID>` de su mensaje y sus warnings lo nombran.
- **.04 N.** Un uid de un store excluido: en `failed[]` con `E_ACCOUNT_NOT_IN_SCOPE` y el motivo de la exclusión; los demás se entregan.
- **.05 N.** Un `E_CLIENT_TIMEOUT` al leer el segundo uid: la llamada falla con ese error, sin `messages` ni `warnings`.

Grupo nuevo `UT-MD-10 — show con uids de varios drivers` en `tests/test_multidriver.py` (Requisitos: RF-90); definición en `docs/tests/plugins.md` (o en el archivo que deje la fase 0), detrás de UT-MD-09:

- **.01 P.** Uids de `apple_mail` y de un plugin alternados: `messages[]` en el orden pedido; cada driver se abre una vez, el plugin también con dos uids suyos.
- **.02 N.** El plugin rechaza un uid con `invalid_uid` y no encuentra otro (`not_found`): los dos en `failed[]` con el `code`, `message` y `hint` de su `show` aislado; los demás se entregan.
- **.03 N.** El plugin no carga: la llamada falla con el error de hoy, sin `messages`.
- **.04 N.** Un plugin instalado sin bloque `[scope]`: su uid en `failed[]` con `E_ACCOUNT_NOT_IN_SCOPE`, sin cargarlo; los uids de `apple_mail` se entregan.
- **.05 N.** El plugin da `E_PLUGIN_FAILED` al buscar el segundo de sus uids: la llamada falla con ese error.

Tests que cambian: OL-36.01 y UT-SNI-01.02 si aún comparan `message.uid`. Comandos: `-k test_ol_38`, `-k ut_md_09`.

## Documentación

Ninguna.

## Actualizaciones de la unidad

Propón al orquestador:

- Quitar `[pendiente]` de OL-40 y UT-MD-10 y `[por actualizar]` de OL-36.01 y UT-SNI-01, con sus IDs.
- RC-08 (`--show-native-id` con `messages[].uid`): de `pendiente` a `implementado` cuando M07 haya cerrado.

## Gates

Los de `REGLAS.md`: suite completa, `-k test_ol_38`, `-k ut_md_09`, `-k test_ol_`, `-k ut_md`, `-k ut_sni`, `-k ut_cli_16`, `-k test_tc_`, cobertura de `src/mailquery/cli.py` y `src/mailquery/search.py` si cambian, `git diff --check`.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: cada corrección de `src/` con el caso que la pidió, o "ninguna".

## Definition of Done

- Los casos de OL-40 y UT-MD-10 pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `src/mailquery/backends/` no cambia.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M05-propuestas.md` y `work/M05-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M05**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | OL-40.01 a .05 verdes sobre el doble. |
| 2026-11-29 | 2 | UT-MD-10.01 a .05 verdes con Apple Mail y el plugin. |
| 2026-11-29 | 3 | Ninguna: el orquestador de M04 ya cubría estos casos. |
| 2026-11-29 | 4 | Suite 1821 tests `OK (skipped=10)`. |
