# Propuestas M15e — documentos compartidos

Solo propuestas; los documentos compartidos los edita el orquestador/scribe.

## 1. Sincronizar `docs/tests/log-output.md:31` (UT-LOG-03.02 sin `backend=`)

**Motivo:** AC-179 / RF-112 retiran `backend=` de `event=start`; `tests/test_logging.py` actualiza `UT-LOG-03.02` a `event=start` sin `backend=` (método `test_ut_log_03_02_start_line_names_command_and_drivers`), pero el catálogo aún describe el caso antiguo.

**Cambio propuesto (línea 31):**

- Actual:
  `| .02 | P | \`event=start command=… backend=apple_mail\`. |`
- Propuesto:
  `| .02 | P | \`event=start command=… drivers=<drivers declarados>\`, sin \`backend=\`. |`

No hay otros cambios de catálogo necesarios para `UT-LOG-03`: `UT-LOG-04.02` y `UT-LOG-05.06` conservan su semántica (escenario de etiquetas no disponibles), y `docs/tests/state-backends.md` + `docs/tests/retired.md` ya describen `schema: 3`, `UT-ST-07` en su forma nueva y `UT-ST-06` retirado.

## 2. Known-failures preexistentes de `apple_mail` — enrutar a M16 (D-05, sin enmascarar)

En la migración de `tests/test_cli.py` se observó el bug 2 en `test_ut_cli_22_04_other_commands_do_not_require_since` (`attachment apple_mail:2714 --index 1` ⇒ `E_PLUGIN_FAILED: driver 'apple_mail' returned an invalid result for parse_native_id`): `AppleMailBackend.parse_native_id` devuelve `int` y el runtime espera `str`. El test queda visible como known-failure, sin debilitar aserciones ni `skipIf`; se enruta a M16. Prohibido enmascarar; se proponen como fix de `src/mailquery_plugins/apple_mail/` (fuera del alcance de M15e, que tiene 0 cambios en `src/`):

1. **Afinidad SQLite:** parámetros enlazados con tipo distinto a la afinidad de la columna (`int` para `ROWID`/`message_id` en el store de Apple Mail, o comparaciones con `str`) pueden no filtrar como se espera; normalizar el tipo del parámetro al de la columna en las consultas del store antes de enlazarlo.
2. **`parse_native_id` str-only (`runtime.py:591` vs `base.py:277` `int|str`):** el contrato del protocolo admite `int|str` y el runtime/plugin solo acepta `str`; alinear la implementación para aceptar `int|str` (normalizando a `str` antes de validar) o estrechar el protocolo de forma coherente y actualizar sus consumidores.
3. **`recipients()` uid str vs int:** el núcleo/plugin pasa el uid como `str` prefijado o parte nativa `str` mientras la firma/consulta espera `int` (o viceversa); normalizar la clave de búsqueda en `recipients()` al tipo del índice interno sin perder el prefijo `<driver>:`.

**Estado:** el bug 2 está observado y visible en `evidencia/M15e.md`; los bugs 1 y 3 no se dispararon en M15e. Todos quedan rutados a M16 por D-05.

## 3. Sincronizar `docs/tests/attachments-command.md` (UT-ATC-02.08)

- Actual: `.08 | P | Entrada con uid legado sin prefijo: ... se resuelven con el driver nativo y devuelven uid prefijado.`
- Propuesto: `.08 | N | Un uid sin prefijo ⇒ E_USAGE con el hint de formato <driver>:<native_id>; con prefijo apple_mail u outlook se resuelve y el uid emitido conserva el prefijo.`

## 4. Sincronizar `docs/tests/cli-config.md`

- `UT-CLI-09.01`: el catálogo enumera 23 códigos y `{ok:false, command, error:{...}}`; actualizar a los 31 códigos vigentes de `mailquery.errors._EXIT_ERRORS` y al sobre plano `{ok, command, code, errors, hint}` con líneas `core [<CODE>]: <msg>`.
- `UT-CLI-10.01–.05`: los checks de `apple_mail` (`store`, `envelope_index`, `schema`, `readonly_strategy`, `accounts_db`) viven en `plugins[<driver>].checks`; sus reasons son `store_not_found`/`permission` (minúscula); `.01` deja `config` de núcleo `ok` y el `config` del plugin reporta `E_STORE_NOT_FOUND`; `.02` sin bloques deja `config` de núcleo `ok` y `plugins: []`; `.04` un `schema` fallido no bloquea el `config` de núcleo; `.05` declara el bloque con UUID (`apple_mail:<UUID>`) y afirma `accounts_db` del plugin.
- `UT-CLI-11.02`: detalle `schema: 3; cursors: apple_mail last_uid=apple_mail:42` (cursores por driver, `schema: 3`).
- `UT-CLI-12.01/.02`: los checks de `envelope_index` y `readonly_strategy` se leen en `plugins[]`; `.02` usa el módulo `mailquery_plugins.apple_mail.store` para el mock de permiso.
- `UT-CLI-16.02`: el lock se toma una vez y `BackendRegistry.open` abre el driver una vez (sin `get_backend`).
- `UT-CLI-16.08`: ejemplo de uid mal formado `apple_mail:bad!` (el prefijo obligatorio lo rechaza antes del home); `apple_mail:abc` ya no es inválido de sintaxis.
- `UT-CLI-16.10`: uids sin prefijo ⇒ `E_USAGE`; los prefijados repetidos colapsan y `apple_mail:083143`/`apple_mail:83143` siguen siendo distintos.
- `UT-CLI-16.05`, `.16`, `.17`, `.18`: el error de llamada es el sobre plano (`ok/command/code/errors/hint`); `failed[]` conserva `uid/code/message/hint`.

## 5. Sincronizar `docs/tests/plugins.md` y `retired.md` (UT-DRV-05)

Tras el `driver` unificado (sin backend nativo), `UT-DRV-05.02` se conserva y afirma el detalle `graph (api=1; pkg …; network=…; readonly=…; body_local=…; attachments=…; native_order=…)`. Los casos `.01`, `.03`, `.04`, `.06`, `.07` y `.08` quedan retirados: el orden ya no incluye checks nativos, el `driver` valida solo drivers declarados y su fallo no bloquea el `config` de núcleo; la cobertura pasa a `tests/test_doctor.py` (`UT-DR-02`, `UT-DR-05`, `UT-DR-11`). Actualizar `retired.md` y las referencias de `acceptance-matrix.md` AC-02/AC-18 (UT-DRV-05.02 sigue cubriendo el detalle de capacidades).

## 6. `UT-ST-06.06/.07` en `test_cli.py`

Al retirar `UT-ST-06` (`docs/tests/retired.md`), los dos métodos de `doctor` que probaban la migración `schema: 1 → 2` se retiran también de `tests/test_cli.py`; `UT-CLI-11.02` cubre el detalle `schema: 3` con cursores por driver.
