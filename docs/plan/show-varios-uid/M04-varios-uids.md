# M04 — Varios uids en `show`

- **Unidad:** `docs/changes/show-varios-uid.md` (contribuye).
- **Oleada / lote:** 4 / 2. **Rama del lote:** `feature/show-varios-uid-lote-2`. **Rama del milestone:** `feature/show-varios-uid-m04`, creada desde el tip de la rama del lote.
- **Commit base:** `df3207b`. **Línea base de la suite:** 1787 tests, `OK (skipped=9)`.
- **Directorio de logs:** `/tmp/mailquery-logs/show-varios-uid/M04/` (desviación de entorno de `REGLAS.md`).
- **Depende de:** M01 (`tests/show_helpers.py`), M02 (regla del uid en los warnings), M03 (fila mínima), integrados en el lote 1. **Lo usan:** M05, M06, M07.
- **ACs:** AC-85 (macOS), AC-86, AC-87, AC-88, AC-91 (orden de los warnings y `--strip-links`), AC-92.

## Objetivo

`mailquery show UID [UID ...]` lee hasta 50 mensajes en una ejecución y devuelve siempre `messages[]`, `failed[]` y `not_delivered[]`, con el tope de 60.000 caracteres de cuerpo, y la ayuda dice lo que fija la unidad.

## Alcance

- **Parser.** `uid` posicional con varios valores (metavar `UID`, se muestra `UID [UID ...]`), también entre opciones (D-17); textos de ayuda de la unidad: línea de la ayuda raíz, descripción, posicional, `--fields` y `--show-native-id`; epílogo de D-10.
- **Validación previa** en `_main`, en este orden y parando en el primer error: `--fields`, número de uids (más de 50, contados con duplicados: `E_USAGE` `show accepts at most 50 uids, got <n>`, hint `split the uids into several calls`) y formato de cada uid en el orden pedido. Un uid con prefijo de driver no instalado queda como fallo por uid (D-05).
- **Duplicados y orden** según D-13 y RF-90.
- **Una ejecución.** Configuración una vez; comprobación de `[scope]` por uid (`E_ACCOUNT_NOT_IN_SCOPE` por uid, sin cargar ese driver); lock una vez; cada driver de los uids restantes se abre una vez (un fallo al cargarlo hace fallar la llamada); validación de la parte nativa de un uid de plugin por uid; lectura en el orden pedido.
- **Fallos por uid y de la llamada** según RF-90 y D-18; elementos de `failed[]` según D-08.
- **Tope de cuerpo** según D-14; `not_delivered[]`.
- **Salida.** Claves `ok`, `command`, `generated_at`, `content_notice`, `messages`, `failed`, `not_delivered`, `warnings`, también con un solo uid; sin `message` ni `count` (D-07). Exit 0 si se entregó al menos un mensaje; si no, el error del primer uid de `failed[]`, con su objeto y su exit de hoy.
- **Warnings.** Primero los de la llamada (D-06), una vez; después los de cada mensaje entregado, en el orden de `messages[]`; ninguno de un uid de `failed[]` o `not_delivered[]`.
- **Log.** `event=end` de `show` con `count=<mensajes entregados>` (D-07).
- `tests/show_helpers.py` solo con la forma nueva (D-16); tests existentes y goldens con la forma nueva.

Diseño sugerido, no obligatorio: `run_show` sigue leyendo un uid y devuelve aparte los warnings de la llamada y los del mensaje; un orquestador en `cli.py` hace el bucle, `failed[]`, el tope y el ensamblado, porque la comprobación de `[scope]` y la apertura de drivers ya están allí.

## Fuera de alcance

- Casos de Outlook y de plugins de los nuevos grupos (M05); si los tests existentes de Outlook o de plugins se rompen por la forma nueva, se adaptan aquí.
- Esquema y argv del servidor MCP (M06): `src/mailquery/mcp_server.py` no cambia aquí.
- README, skill, `docs/INTERFACES.md` y recetas (M07).

## Alcance de escritura

`src/mailquery/cli.py`, `src/mailquery/search.py`, `tests/show_helpers.py`; en `tests/`: `test_cli.py`, `test_integration.py`, `test_readonly.py`, `test_logging.py`, `test_search.py`, `test_fields.py`, `test_content_wiring.py`, `test_outlook.py`, `test_multidriver.py`, `test_show_native_id.py`, `test_uid.py`, `test_plugins.py`, `test_backends.py`, `test_body_sources.py`, `test_remote_attachments.py`, `test_mailboxes.py`, `test_mcp_server.py` (solo esperados que rompa el cambio de la ayuda), `test_smoke.py`; `tests/fixtures/expected/` (goldens); este archivo, `docs/plan/show-varios-uid/work/M04-handoff.md`, `docs/plan/show-varios-uid/work/M04-propuestas.md`, `docs/plan/show-varios-uid/work/M04-evidencia.md`.

## Especificación

Rangos de `docs/changes/show-varios-uid.md` en el commit `f10218a` (encabezado y líneas):

- "Problema", primer párrafo, y "Solución elegida": 22, 30-34.
- "Lo que no cambia": 58-67.
- RF-90 y sus condiciones: 71-90.
- "Salida de `show`": 92-105.
- "Ejemplos", los de la CLI: 124-182.
- "Ayuda": 190-209.
- "Criterios de aceptación": AC-85 (240), AC-86 (242), AC-87 (244), AC-88 (246), AC-91 (252), AC-92 (254).
- "Decisiones": 275-276 y 279.

## Puntos de entrada en el código

Commit `f10218a`; si la línea se movió, búscala por el nombre:

- `src/mailquery/cli.py`: `_SHOW_EPILOG` (282-300); parser de `show` (616-645); `_main`, validación de `--fields` (761-767) y del uid (782-791); `_parse_command_uid` (848-877); `_require_command_driver_in_scope` (880-893); `_open_drivers` (969-1013); `_validate_command_native_id` (1016-1041); `_run_command` (1083), con la rama de `show` (1132-1133, 1137-1141, 1164-1165) y el `event=end` (1240-1259); rama de `show` de `_execute` (1323-1346); `_with_count` (1765); `_success_payload` (1776); `_report_error` (2690); `_log_error` (2703).
- `src/mailquery/search.py`: `run_show` (936), con `_activation_warnings` (1020) y el retorno (1083); `_excluded_store_error` (3011); `_message_not_found` (3023).
- `src/mailquery/uid.py`: `parse_uid` (96), con `is_installed` opcional; `driver_unknown` (136).
- Tests: `_FakeLock` (118) y `_CliTestCase.run_cli` (154) en `tests/test_cli.py`; `HelpContractTests` (266); `EndToEndContractTests` (1860), que ejecuta los comandos reales sobre el fixture; cuenta de locks construidos en `LockRetryCommandTests` (2231); cuerpos largos en `test_ut_sr_11_08_body_limit_is_20000_characters` de `tests/test_search.py` (1538); TC-03.01 en `tests/test_readonly.py` (178).

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-05.** La validación previa comprueba la forma y, para el driver nativo, la parte nativa; el prefijo de un driver no instalado no para la llamada: ese uid va a `failed[]` con el `E_DRIVER_UNKNOWN` de hoy. La comprobación sigue siendo offline y previa: si todos los uids fallan antes de abrir nada, la llamada falla con el error del primero sin crear `~/.mailquery`.
- **D-06.** Los warnings de la llamada son los que hoy añade `run_show` con `_activation_warnings`, de cada driver que la llamada abre, sin repetir un texto, en el orden en que aparecen por primera vez; van antes que los de los mensajes y no salen si la llamada falla.
- **D-07.** El JSON de `show` no lleva `count`. El `event=end` de `show` lleva `count=<mensajes entregados>`.
- **D-08.** Cada elemento de `failed[]` es `{"uid", "code", "message", "hint"}` con el uid tal como se pidió y el `code`, el `message` y el `hint` del objeto de error de un `show` aislado de ese uid, con el mismo saneado. Un fallo por uid no escribe `event=error`; una llamada que falla porque no entregó ningún mensaje escribe `event=error` con el error del primer uid de `failed[]`, como hoy.
- **D-10.** Epílogo de `show --help`, sin pasar de 80 columnas:

  ```text
  Examples:
    mailquery show 83143
    mailquery show 83143 83150 83151
    mailquery show 83143 --fields attachments
    mailquery show 83143 --show-native-id

  Notes:
    Up to 50 uids per call, read in one run; a repeated uid is shown once. Each
    body is truncated to 20,000 characters and the bodies of one response add up
    to at most 60,000 characters: the uids past that cap are listed in
    not_delivered. A uid that is not found, not in scope or of an unknown driver
    is listed in failed with its error; the call fails only when no message is
    delivered. Only messages of accounts declared in config.toml can be shown;
    use the uids reported by search or new.
    --show-native-id is a debugging option: it shows the driver's native id in
    messages[].uid instead of the short uid; the native id is not accepted as
    input.
    The URLs of the subject, the names, the headers and the body are neutralized
    by default ([content].url_display = "keep" keeps the exact text) and
    --strip-links replaces them with [link omitted].
    Without --fields each message carries uid, subject, from, date_received,
    body_text, body_truncated and attachments; --fields selects the fields of
    each message (uid is always included), comma-separated or with the option
    repeated, and --fields all returns every field.
  ```

- **D-13.** Dos uids son el mismo mensaje si son iguales o si uno es la forma legada del otro con el driver nativo: se comparan el driver y el texto de la parte nativa tal como se escribió, no el valor de `parse_native_id` (`apple_mail:083143` y `apple_mail:83143` son distintos). La forma escrita en la primera aparición es la de `failed[].uid` y `not_delivered[]`; `messages[].uid` es el uid del mensaje como hoy, siempre prefijado.
- **D-14.** Se suma `len(body_text)` de cada mensaje entregado, después de los modos de URL y del truncado. El mensaje que haría pasar los 60.000 se lee, se descarta con sus warnings y va a `not_delivered[]`, como todos los uids siguientes, sin leerse. Una suma de justo 60.000 se entrega. Sin `body_text` en la salida no hay tope. Un uid posterior al tope va a `not_delivered[]` aunque su driver no esté instalado o no esté en `[scope]`: el sitio de cada uid se decide en el orden pedido.
- **D-16.** En `tests/show_helpers.py`, `shown_messages`/`shown_message` (salida de la CLI o de MCP) quedan solo con la forma nueva, y `shown_message` comprueba además `failed: []` y `not_delivered: []`; `run_show_message` (resultado directo de `search.run_show`) se adapta a lo que devuelva `run_show` tras este milestone.
- **D-17.** `show A --fields subject B` funciona en Python 3.11 a 3.14, sin cambiar el análisis de los demás subcomandos.
- **D-18.** Solo `invalid_uid` y `not_found` de un plugin son fallos por uid; cualquier otro fallo del driver hace fallar la llamada.
- **D-19.** Cada test existente cuyo esperado cambia se actualiza aquí, y cada golden se regenera aquí, con el diff limitado a la forma de la salida.
- **D-20.** El texto del posicional es el literal de la unidad, sin comillas invertidas: `message uid (see mailquery search); up to 50 per call`.
- **D-21.** README, skill, `docs/INTERFACES.md` y recetas los pone al día M07; su deuda se admite hasta el cierre del lote 2.

## Fases

**Tabla: Fases de M04**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Parser, uids entre opciones, ayuda y validación previa; UT-CLI-16.03, .05 a .09 y .20 | 🟢 |
| 2 | Ejecución única, duplicados, orden, fallos por uid y de la llamada, salida y exit; UT-CLI-16.01, .02, .04, .10, .11, .16 a .19 | 🟢 |
| 3 | Tope de cuerpo, warnings y log; UT-CLI-16.12 a .15, .21 y .22 | 🟢 |
| 4 | `tests/show_helpers.py` estricto, tests existentes y goldens | 🟢 |
| 5 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `UT-CLI-16 — Varios uids en show` en `tests/test_cli.py` (Requisitos: RF-90, AC-85, AC-86, AC-87, AC-88, AC-91, AC-92); definición en `docs/tests/cli-config.md`, detrás de UT-CLI-15. Sobre el fixture de Apple Mail con `cli.main`; `A` y `B` son mensajes de cuentas declaradas y `C` y `D`, uids con formato válido que no existen:

- **.01 P.** `show A B C A`: exit 0, `content_notice`, `messages[]` con `A` y `B` en ese orden y una vez cada uno, `failed[]` con un objeto para `C` cuyo `code`, `message` y `hint` son los de `show C`, y `not_delivered: []`.
- **.02 P.** Con tres uids, el lock se construye y se toma una vez y el driver nativo se abre una vez.
- **.03 P.** `show A --fields subject B`, `show A B --fields subject` y `show --fields subject A B` dan la misma salida salvo `generated_at`.
- **.04 P.** Con uno y con varios uids, las claves de primer nivel son exactamente `ok`, `command`, `generated_at`, `content_notice`, `messages`, `failed`, `not_delivered` y `warnings`, en ese orden; no hay `message` ni `count`.
- **.05 N.** `show C`: el mismo objeto de error y el mismo exit que en la línea base (`E_USAGE`, 2, `message uid <C> was not found` y su hint) y el log tiene su `event=error`; `show C D` devuelve el error de `C`.
- **.06 N.** 51 uids: `E_USAGE` (exit 2) con el mensaje `show accepts at most 50 uids, got 51` y el hint `split the uids into several calls`, sin crear `~/.mailquery` ni abrir el cliente; también si 50 son el mismo uid.
- **.07 B.** 50 uids, con repeticiones: exit 0.
- **.08 N.** `show A X`, con `X` de formato inválido (`apple_mail:abc`): el `E_USAGE` de `show X`, sin crear `~/.mailquery` ni abrir el cliente.
- **.09 N.** `--fields foo` con 51 uids: el error de `--fields`; 51 uids con el primero de formato inválido: el error del número de uids.
- **.10 P.** `show 83143 apple_mail:83143`: un solo mensaje; `show 99999 apple_mail:99999` (inexistente): un solo elemento en `failed[]`, con `uid` `99999`; en `not_delivered[]` cada uid sale con la forma escrita; `apple_mail:083143` y `apple_mail:83143` cuentan como dos uids distintos (D-13).
- **.11 P.** `show B A`: `messages[]` con `B` y después `A`; `failed[]` y `not_delivered[]` siguen el orden pedido.
- **.12 P.** Cinco mensajes con cuerpos de más de 20.000 caracteres y un uid inexistente pedido después del cuarto: `messages[]` con los tres primeros (`body_truncated: true`), `not_delivered[]` con el cuarto, el inexistente y el quinto, en ese orden, y `failed: []`; con `--fields subject`, los cinco en `messages[]`, `not_delivered: []` y el inexistente en `failed[]`.
- **.13 B.** Tres cuerpos de 20.000 caracteres se entregan (60.000); un cuarto con un cuerpo de 1 carácter va a `not_delivered[]`; un cuarto con `body_text` `""` se entrega.
- **.14 P.** Con `--fields attachments` y con `--fields body_truncated`, seis uids de cuerpo largo se entregan todos: sin `body_text` no hay tope.
- **.15 P.** `show A B C --strip-links`, con `A` y `B` con enlaces externos y sin `Accounts4.sqlite`: las URLs de los dos mensajes se sustituyen; `warnings[]` lleva primero `W_ACCOUNT_LABELS_UNAVAILABLE` una vez, después los de `A` y después los de `B`, cada uno con el uid completo de su mensaje, y ninguno nombra `C`.
- **.16 N.** Un uid de una cuenta no declarada: en `failed[]` con el `code`, `message` y `hint` de su `show` aislado (`E_ACCOUNT_NOT_IN_SCOPE`); los demás se entregan con exit 0.
- **.17 N.** `nosuchdriver:1` (driver no instalado) junto a `A`: en `failed[]` con `E_DRIVER_UNKNOWN`; solo, el error de hoy sin crear `~/.mailquery`.
- **.18 N.** `config.toml` inválido o lock ocupado con varios uids: el objeto de error de la llamada (`E_CONFIG_INVALID` o `E_LOCKED`) con su exit, sin `messages` ni `warnings`.
- **.19 P.** `--show-native-id` con varios uids de Apple Mail: la salida es la misma que sin la opción salvo `generated_at`.
- **.20 P.** `mailquery --help` muestra `show one or more messages by uid`; `show --help` muestra `UID [UID ...]`, la descripción `Show one or more messages by uid.`, el texto del posicional de D-20, el de `--fields` y el de `--show-native-id` de la sección "Ayuda" de la unidad (comparados con los espacios normalizados) y el epílogo de D-10.
- **.21 P.** El `event=end` de un `show` con dos mensajes entregados y un uid en `failed[]` lleva `count=2`, y el log no tiene `event=error`.
- **.22 B.** Cinco cuerpos largos seguidos de `nosuchdriver:1` y de un uid de una cuenta no declarada, pedidos después del cuarto: los dos van a `not_delivered[]`, no a `failed[]` (D-14).

Tests que cambian: todos los que comprueban las claves de primer nivel de `show`; los goldens de `show`; TC-03.01, que añade al barrido un `show` con varios uids y uno inexistente; UT-SNI-01.01 y OL-36.01 si comparan `message.uid`. Comando: `-k ut_cli_16`.

## Documentación

La ayuda de `mailquery --help` y de `show --help` (en `cli.py`). Ninguna otra (M07).

## Actualizaciones de la unidad

Propón al orquestador:

- Quitar `[pendiente]` de UT-CLI-16 y `[por actualizar]` de los casos resueltos (TC-03.01, goldens de TC-01), con sus IDs.
- RC-04, RC-11, RC-13 a RC-19, RC-23, RC-29 y RC-30: de `pendiente` a `implementado` cuando M05 y M07 hayan cerrado; hasta entonces, anótalo como pendiente de ellos.
- Cualquier desviación de los textos que fija la unidad, para que el dueño la apruebe.

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_cli_16`, `-k ut_cli`, `-k ut_fld`, `-k ut_sr`, `-k test_ol_`, `-k ut_md`, `-k ut_sni`, `-k ut_mcp`, `-k test_tc_` (incluye los gates de solo lectura), `-k doc_`, cobertura de `src/mailquery/cli.py` y `src/mailquery/search.py`, `git diff --check`.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: la salida de `show --help` entera y la línea de `show` de `mailquery --help`; la forma elegida para los uids entre opciones (D-17).

## Definition of Done

- Los 22 casos de UT-CLI-16 pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `shown_messages` y `shown_message` de `tests/show_helpers.py` no aceptan la forma `message`.
- `src/mailquery/mcp_server.py` no cambia.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M04-propuestas.md` y `work/M04-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M04**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | `nargs="+"`, reordenado del argv, ayuda de la unidad, `_show_selection` y sus casos. |
| 2026-11-29 | 2 | `_show_call`, dedupe por driver y parte escrita, fallos por uid y de la llamada. |
| 2026-11-29 | 3 | Tope de 60.000 caracteres, warnings separados y `count` del `event=end`. |
| 2026-11-29 | 4 | Ayudante estricto, 8 goldens y los tests existentes a la forma nueva. |
| 2026-11-29 | 5 | Suite 1805 tests `OK (skipped=10)`; cobertura combinada 93,8 %. |
