# M02 — Uid completo en los warnings de un mensaje

- **Unidad:** `docs/changes/show-varios-uid.md` (contribuye).
- **Oleada / lote:** 2 / 1. **Rama del lote:** `feature/show-varios-uid-lote-1`. **Rama del milestone:** `feature/show-varios-uid-m02`, creada desde el tip de la rama del lote.
- **Commit base:** `2a21e4d`. **Línea base de la suite:** 1750 tests, `OK (skipped=8)`; tras M01, 1750 tests.
- **Directorio de logs:** `/tmp/mailquery-logs/show-varios-uid/M02/` (desviación de entorno de `REGLAS.md`).
- **Depende de:** M01 (`tests/show_helpers.py` y los tests ya adaptados). **Lo usan:** M03, M04.
- **ACs:** AC-91, la frase "En `search`, `new` y `show`, …" (textos de los warnings).

## Objetivo

En `search`, `new` y `show`, todo warning que describe un mensaje nombra el uid completo del mensaje, tal como sale en su campo `uid`, venga del driver que venga.

## Alcance

- En `src/mailquery/search.py`, una función que aplica la regla de D-04 a los warnings de un mensaje, y su uso en los tres comandos: warnings de cuerpo de cada mensaje de `search` y `new` (`_build_messages`), los del escaneo de `--text` que `search` entrega con un campo de cuerpo (`run_search`, `scan_warnings`, también de filas que no coinciden), y warnings de cuerpo, de adjuntos y de contenido de `show` (`run_show`).
- En `show` con `--show-native-id`, el uid nombrado es el que sale en el campo `uid` del mensaje (la forma nativa): también en los warnings de contenido, que hoy usan el uid corto.
- Tests nuevos y existentes de los textos; goldens regenerados con el diff limitado a los textos de los warnings de mensaje.

## Fuera de alcance

- Los textos de los drivers (`src/mailquery/backends/`) y de `src/mailquery/emlx.py`: no cambian (D-04). Si la regla no se puede cumplir sin tocarlos, es una vuelta al orquestador.
- Warnings de la llamada; `W_BODY_TRUNCATED` (M03); orden de los warnings con varios uids (M04).

## Alcance de escritura

`src/mailquery/search.py`; en `tests/`: `test_search.py`, `test_outlook.py`, `test_multidriver.py`, `test_show_native_id.py`, `test_content_wiring.py`, `test_cli.py`, `test_integration.py`, `test_fields.py`, `test_body_sources.py`, `test_backends.py`, `test_uid.py`, `test_plugins.py`, `test_smoke.py`; `tests/fixtures/expected/` (goldens); este archivo, `docs/plan/show-varios-uid/work/M02-handoff.md`, `docs/plan/show-varios-uid/work/M02-propuestas.md`, `docs/plan/show-varios-uid/work/M02-evidencia.md`.

## Especificación

Rangos de `docs/changes/show-varios-uid.md` en el commit `f10218a` (encabezado y líneas):

- "Problema", tercer párrafo: 26.
- "Lo que no cambia", reglas de emisión de RF-72: 65.
- "Warnings de un mensaje": 114-122.
- "Criterios de aceptación", AC-91: 252.

## Puntos de entrada en el código

Commit `f10218a`; si la línea se movió, búscala por el nombre:

- `src/mailquery/search.py`: `_ATTACHMENTS_UNAVAILABLE_WARNING` (140); `run_show` (936), con los warnings del cuerpo (1021-1025), los adjuntos (1041-1052), `show_native_id` (1072-1081) y `_content_warnings(show_uid, …)` (1082); entrega de los warnings del escaneo de `--text` en `run_search` (678-683) y `_scan_bodies` (1695-1720); `_content_warnings` (1889); `_build_messages` (1916), con los warnings de cada mensaje (1971-1980); `_show_attachments` (2247) y `_unreadable_names` (2340); `_is_smime_body` (2375).
- Textos de origen, solo para leer: `_load_emlx` en `src/mailquery/backends/apple_mail.py` (918-956); constantes de `src/mailquery/backends/outlook.py` (133-139) y sus textos con `_uid_part` (1228, 1240) y `_unopenable_warning` (2219); `_warning` en `src/mailquery/emlx.py` (874).
- Tests: `warning_codes` en `tests/test_search.py` (127); goldens con `assert_golden` en `tests/test_integration.py` (158, 814-838); `ShowPluginTest` en `tests/test_multidriver.py` (769); `PluginShowNativeIdTests` en `tests/test_show_native_id.py` (169).

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-04.** La regla se aplica en el núcleo (`src/mailquery/search.py`), una sola vez por mensaje, a sus warnings de cuerpo, de adjuntos y de contenido, vengan del driver que vengan; también a los warnings de cuerpo que `search` entrega del escaneo de `--text`, aunque la fila no se entregue (para esa fila `U` es `P`). Ni los drivers ni `emlx.py` cambian. Sea `U` el valor del campo `uid` entregado (con `--show-native-id`, la forma nativa), `P` el uid prefijado del mensaje y `n` su parte nativa. Para cada warning `w`: si contiene `U`, no cambia; si contiene `P`, `P` se sustituye por `U`; si contiene `uid <n>` como palabra completa (sin un carácter de `[A-Za-z0-9_-]` detrás), se sustituye por `uid <U>`; si no, se añade ` in <U>` al final. Los warnings de la llamada no cambian. La comprobación de S/MIME del núcleo se hace antes de aplicar la regla o sigue encontrando `S/MIME`.
- **D-19.** Cada test existente cuyo esperado cambia se actualiza aquí, y cada golden se regenera aquí, con el diff limitado a lo que este milestone cambia.
- **R-03 (mitigación).** Casos límite de partes nativas que son prefijo de otra y de ids cortos con sufijo.
- **D-21.** README, skill, `docs/INTERFACES.md` y recetas los pone al día M07; su deuda se admite hasta el cierre del lote 2.

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Tests de UT-SR-18, OL-39, UT-MD-09 y UT-SNI-02, en rojo | 🟢 |
| 2 | Regla de D-04 en `search.py` para `search`, `new` y `show` | 🟢 |
| 3 | Tests existentes y goldens con los textos nuevos | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `UT-SR-18 — Uid completo en los warnings de Apple Mail` en `tests/test_search.py` (Requisitos: AC-91); definición en `docs/tests/search.md`, detrás de UT-SR-17:

- **.01 P.** `show` de los mensajes S/MIME cifrado y firmado del fixture: `W_BODY_UNREADABLE: S/MIME encrypted content is not supported in apple_mail:<uid>` y `W_BODY_UNREADABLE: S/MIME signed content is not supported in apple_mail:<uid>`, literales.
- **.02 P.** `search --fields snippet` y `new --fields snippet` que entregan esos mensajes: los mismos textos.
- **.03 P.** Un mensaje cuyo HTML no da texto: `W_HTML_NO_TEXT: HTML body produced no plain text in apple_mail:<uid>` en `show`, `search --fields snippet` y `new --fields snippet`.
- **.04 P.** Un mensaje sin `.emlx`: `W_EMLX_MISSING: no .emlx file for uid apple_mail:<uid>` en `show`, `search --fields snippet` y `new --fields snippet`.
- **.05 P.** Un `.emlx` corrupto y uno que no se puede leer, en `show`, `search --fields snippet` y `new --fields snippet`: cada `W_EMLX_CORRUPT` y `W_BODY_UNREADABLE` nombra `apple_mail:<uid>` una sola vez y no contiene `uid <n>` con la parte nativa sola.
- **.06 P.** `show` de un mensaje con cuerpo ilegible y nombres de adjuntos en el `Envelope Index`: `W_ATTACHMENTS_UNAVAILABLE: attachment names come from the envelope index; the message body could not be read in apple_mail:<uid>`.
- **.07 B.** `show <n>` con el uid legado: los warnings nombran `apple_mail:<n>`.
- **.08 B.** Un warning de driver que nombra `uid 831430` en el mensaje `83143` no se reescribe como ese uid: conserva su texto y termina en ` in apple_mail:83143`.
- **.09 N.** Los warnings de la llamada (`W_ACCOUNT_LABELS_UNAVAILABLE` sin `Accounts4.sqlite`, `W_NO_ACCOUNTS`) no llevan uid; los de contenido (`W_EXTERNAL_LINKS … in apple_mail:<uid>`) no cambian.
- **.10 P.** `search --text <término> --fields snippet` cuyo escaneo lee un `.emlx` corrupto de una fila que no coincide: el `W_EMLX_CORRUPT` entregado nombra `apple_mail:<uid>` de esa fila.

Grupo nuevo `OL-39 — Uid completo en los warnings de Outlook` en `tests/test_outlook.py` (Requisitos: AC-91); definición en `docs/tests/outlook-runtime.md`, detrás de OL-36:

- **.01 P.** S/MIME cifrado y firmado en `show`, `search --fields snippet` y `new --fields snippet`: `… content is not supported in outlook:<id corto>`.
- **.02 P.** Item con solo cabeceras, en `show`, `search --fields snippet` y `new --fields snippet`: `W_BODY_NOT_LOCAL: only the headers of uid outlook:<id corto> are stored locally; the body is never downloaded`.
- **.03 P.** Item que no se encuentra o no se puede abrir al leer el cuerpo, en `show`, `search --fields snippet` y `new --fields snippet`: `W_BODY_UNREADABLE: the Outlook item for uid outlook:<id corto> was not found` y `… cannot be opened`.
- **.04 P.** HTML sin texto, en `show`, `search --fields snippet` y `new --fields snippet`: `W_HTML_NO_TEXT: HTML body produced no plain text in outlook:<id corto>`.
- **.05 P.** `show` de un item ilegible con `has_attachments`: `W_ATTACHMENTS_UNAVAILABLE: the message has attachments, but their names cannot be read because the item could not be read in outlook:<id corto>`.
- **.06 B.** Un id corto con sufijo (`<id>-2`): el uid nombrado es el completo, con el sufijo.
- **.07 P.** `show --show-native-id`: los warnings de cuerpo y de contenido nombran `outlook:<EntryID>`; sin la opción, `outlook:<id corto>`.

Grupo nuevo `UT-MD-09 — Uid completo en los warnings de un plugin` en `tests/test_multidriver.py` (Requisitos: AC-91); definición en `docs/tests/plugins.md`, detrás de UT-MD-07:

- **.01 P.** Un warning de cuerpo del plugin sin uid, en `show` y en `search --fields snippet`: termina en ` in <driver>:<native>`.
- **.02 P.** Un warning del plugin que dice `for uid <native>`: pasa a `for uid <driver>:<native>`.
- **.03 B.** Un warning del plugin que ya nombra `<driver>:<native>` no cambia.

Grupo nuevo `UT-SNI-02 — Uid de los warnings con --show-native-id` en `tests/test_show_native_id.py` (Requisitos: AC-91, RF-83); definición en `docs/tests/log-output.md`, detrás de UT-SNI-01:

- **.01 P.** Plugin con `display_native_id`: los warnings de cuerpo y de contenido de `show --show-native-id` nombran `<driver>:<forma nativa>`, el valor del campo `uid`; sin la opción, `<driver>:<native>`.
- **.02 P.** Apple Mail, sin el hook: los textos son los mismos con la opción y sin ella.

Tests que cambian: UT-MD-07.02, UT-SNI-01.02 y los tests de `search`, `new` y `show` que comparan textos de warnings de mensaje; goldens de `show` y de `new`/`search` con warnings de cuerpo (TC-01.08, TC-01.09, S/MIME, `show_header_only`, `show_smime`). Comandos: `-k ut_sr_18`, `-k test_ol_37`, `-k ut_md_08`, `-k ut_sni_02`.

## Documentación

Ninguna (M07).

## Actualizaciones de la unidad

Propón al orquestador:

- Quitar `[pendiente]` de UT-SR-18, OL-39, UT-MD-09 y UT-SNI-02, y `[por actualizar]` de los casos existentes que resolviste, con sus IDs.
- RC-24 y RC-26 (uid en los warnings de un mensaje y textos de S/MIME): de `pendiente` a `implementado` cuando M07 haya puesto al día los documentos consumidores; hasta entonces, anótalo como pendiente de M07.
- Cualquier texto de warning que no salga como fija la unidad, como desviación para el dueño.

## Gates

Los de `REGLAS.md`: suite completa, los cuatro grupos nuevos solos, `-k ut_sr`, `-k test_ol_`, `-k ut_md`, `-k ut_sni`, `-k ut_cw`, `-k test_tc_`, cobertura de `src/mailquery/search.py`, `git diff --check`.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: por cada golden cambiado, los warnings antes y después.

## Definition of Done

- Los casos de UT-SR-18, OL-39, UT-MD-09 y UT-SNI-02 pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `src/mailquery/backends/` y `src/mailquery/emlx.py` no cambian.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M02-propuestas.md` y `work/M02-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M02**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | Cuatro grupos nuevos: UT-SR-18 (10 casos), OL-39 (7), UT-MD-09 (3) y UT-SNI-02 (2). |
| 2026-11-29 | 2 | Regla de D-04 en `_message_warning_uid`, aplicada en `_build_messages`, `_scan_bodies` y `run_show`. |
| 2026-11-29 | 3 | Nueve tests existentes actualizados; cinco goldens regenerados con un solo cambio de warning cada uno. |
| 2026-11-29 | 4 | Suite 1778 tests `OK (skipped=8)`; seis gates de grupo verdes; cobertura de `search.py` 90,1 %. |
