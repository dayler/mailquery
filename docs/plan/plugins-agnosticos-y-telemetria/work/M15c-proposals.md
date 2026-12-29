# Propuestas M15c — documentos compartidos y catálogo

Destinatario: **M16** (reconciliación documental; D-05). El subagente no edita documentos compartidos.

## `docs/tests/plugin-runtime.md`

Cambios de marca coherentes con `docs/changes/arquitectura-plugins-agnostica.md` (RF-112/114/115/116/117/118 y AC-182/185/186/188) y con la migración mecánica de `tests/test_multidriver.py`:

- **UT-MD-01.02:** pasa a describir el fallo total de un plugin declarado que no carga (config con solo ese plugin) con sobre plano (`ok: false`, `code: E_PLUGIN_INCOMPATIBLE`, `errors[]`, `hint`); la degradación parcial con otro plugin sano queda en UT-MD-15 / AC-182.
- **UT-MD-03.01 y .02:** eliminar `excluded_stores[]`; el campo ya no existe en `mailboxes` (se comprueba su ausencia) y un plugin que excluye stores lo reporta con `W_STORE_EXCLUDED` (AC-188, RF-117).
- **UT-MD-04 (tabla completa):** reescribir de cursor global a `cursors` por driver en `state.json` schema 3 y salida `new` (`cursors[driver] = {previous, current}` ISO):
  - .01: cada driver se consulta con su propio `last_date_received`/lookback.
  - .02: primera corrida con anillo por driver (`cursors[driver].emitted_uids`, uids prefijados) y `lookback_seconds` por cursor.
  - .03: el cursor de un driver instalado pero no declarado se conserva intacto y no aparece en `payload["cursors"]`.
  - .04: los anillos de drivers no declarados permanecen en `cursors` sin romper `new`.
- **UT-MD-05.02:** `scan.messages_read` y `scan.candidates` suman por driver usando `registry` (sin `drivers=`/`native=` en `run_search`).
- **UT-MD-06.01 y .03:** `event=start` ya no registra `backend=<nativo>`; solo `command` y `drivers=<lista declarada>` (RF-112).
- Nombres de método renombrados en UT-MD-06 (sin cambiar IDs): `test_ut_md_06_01_start_logs_declared_drivers` y `test_ut_md_06_03_one_declared_driver_logs_that_driver`.

## Otros catálogos / documentos

- No hay IDs nuevos ni se retira ningún ID en M15c.
- Sincronizar marcas de búsqueda si M16 reconcilia: UT-SR-07.08 (sin cuentas solo emite `W_NO_ACCOUNTS`), UT-SR-13.02/.03 (`E_CLIENT_BUSY`), UT-SR-06.01/.02 (`W_ACCOUNT_LABELS_UNAVAILABLE` con detalle del plugin, comprobado por código), UT-SR-07.06/08.01/20.02 (`cursors` por driver, sin `last_uid` en la salida e `updated_at` excluido de comparaciones).
- Si M16 quiere trazabilidad de la ruta `worker_thread` de `apple_mail` (afinidad SQLite) o de `parse_native_id` (D-05), proponer casos dedicados en `docs/tests/` en lugar de debilitar asserts existentes.

## Deuda detectada fuera del alcance de M15c (tests legados de otros dueños)

- Siguen usando `cli_mod._close_logging_handlers` (retirado; ahora `close_logging_handlers`) en `tests/test_cli.py`, `tests/test_config.py`, `tests/test_config_cli.py`, `tests/test_fields.py`, `tests/test_init_wizard.py` y `tests/test_mailboxes.py`, además de otros usos de `platform=` en `BackendRegistry` y de `get_backend`/`mailquery.backends`.
- Propuesta: los slices dueños de esos tests o M16 deben sustituir `_close_logging_handlers` → `close_logging_handlers` y retirar `platform=` de `BackendRegistry` (el constructor ya no lo acepta).

## Known-failures (NO-ENMASCARAR, D-05)

- `tests/test_search.py::ShowTest::test_ut_sr_11_01_declared_account_folder_in_scope_returns_the_fields_in_order` falla en `message["to"] == []`: `AppleMailBackend.recipients()` (`mailquery_plugins/apple_mail/backend.py`, `_fetch_recipients`) devuelve claves `int`, mientras `search.run_show` consulta el uid nativo como `str`; `_recipient_lists` hace `recipients.get(uid)` y pierde `to`/`cc`. Fix propuesto para M16: devolver las claves con el tipo del uid solicitado o normalizar la búsqueda en el núcleo; mantener el test rojo como known-failure, sin `skipIf` ni aserciones debilitadas.
- En los otros 7 módulos de M15c no apareció ningún fallo atribuible a bugs preexistentes de `apple_mail`; no se añadieron `skipIf` ni se relajaron aserciones.
