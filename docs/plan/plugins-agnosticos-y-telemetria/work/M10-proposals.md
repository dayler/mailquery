# Propuestas de M10 — documentos compartidos

M10 no modifica documentos compartidos; estas propuestas son para el orquestador y los hitos consumidores (M13, M15b, M16).

## Avance de unidades de cambio

**Tabla: Propuestas de avance de RC-07, RC-19 y RC-22**

| Unidad | Documento destino | Propuesta | Evidencia |
|---|---|---|---|
| RC-07 | `docs/prd/06-requisitos-funcionales.md` (`RF-105`, `RF-106`, `RF-104`), `docs/prd/12-cli.md` | Avance: `config add`/`remove` e `init --yes --account` exigen `<driver>:` (`E_USAGE` exit 2 con hint `<driver>:<cuenta>`); `config add`/`remove` e `init` operan solo con `BackendRegistry` y `PluginContext` (sin `mail_root`/`accounts_db`/`_platform_override`/`get_backend`); `mailboxes --text` elimina el bloque `excluded_stores` y `filter_mailboxes_payload` exige `<driver>:`; el aviso `W_STORE_EXCLUDED` del plugin entra por el sink. Pendiente M13: `cli.py` (`doctor` unificado, sobre plano de errores, `cli_help.py`, `mailboxes --account` en CLI, retirada de `native_name` de la llamada a `filter_mailboxes_payload`, `_open_drivers`) y M15b (tests CLI legados). | `evidencia/M10.md`; `src/mailquery/{config_cli,init_wizard,mailboxes_text}.py` |
| RC-19 | `docs/prd/12.05-3-ejemplos-contenido-salida.md` | Avance de implementación: el JSON de `mailboxes` ya no incluye `excluded_stores` en la fuente (`render_mailboxes_text` no lo renderiza y el contrato de datos lo omite). Pendiente M16: actualizar los ejemplos de `mailboxes` y el campo desconocido de `12.05-3` y el resto de `docs/prd/` al contrato sin `excluded_stores` y sobre plano de errores (M13/M14a). | `evidencia/M10.md` (UT-CFG-12.12); `src/mailquery/mailboxes_text.py` |
| RC-22 | `docs/prd/12.07-2-ayuda.md` | Avance: epílogos de `config`/`config add`/`config remove` y `init` actualizados para exigir `<driver>:` y retirar «native backend»; ayuda de `mailboxes` (`MAILBOXES_EPILOG`) con ejemplos prefijados y sin «optional `<driver>:` prefix»; ayuda de `--account` de `init` con `<driver>:` obligatorio. Pendiente M13: `cli.py`/`cli_help.py` (opción `--account` de `mailboxes`, `attachment`, ejemplos/`Notes` raíz y retirada de `uid` legado). | `evidencia/M10.md`; `src/mailquery/{config_cli,init_wizard,mailboxes_text}.py` |

## Catálogo de pruebas

**Tabla: Propuesta de alta de UT-CFG-12 en `docs/tests/cli-config.md`**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | N | `config add` sin `<driver>:` ⇒ `E_USAGE` (exit 2) con hint `<driver>:<cuenta>`, sin escribir `config.toml`. |
| .02 | N | `config remove` sin `<driver>:` ⇒ `E_USAGE` (exit 2) con hint `<driver>:<cuenta>`. |
| .03 | N | `init --yes --account` sin `<driver>:` ⇒ `E_USAGE` (exit 2) con hint `<driver>:<cuenta>`, sin escribir. |
| .04 | P | `config add "<driver>:<cuenta>"` escribe `[scope."<driver>:<cuenta>"]` con `mailbox_list`; `W_STORE_EXCLUDED` y `W_ACCOUNT_LABELS_UNAVAILABLE` del plugin entran por el sink una sola vez. |
| .05 | P | `config list --json` informa `driver` siempre cadena; `config remove` prefijado elimina el bloque. |
| .06 | N | Cuenta con `AccountRow.excluded_reason` no se declara con `config add` ⇒ `E_CONFIG_INVALID`. |
| .07 | P | El sink sanea el detalle (sin ANSI/controles, una línea) e ignora códigos que no cumplen `W_*`. |
| .08 | P | `init --yes --account "<driver>:<cuenta>"` descubre el plugin, escribe la clave prefijada, verifica y una re-ejecución da `No changes.`. |
| .09 | P | `init` omite la cuenta con `excluded_reason`, emite `W_STORE_EXCLUDED` una sola vez por el sink y no imprime el bloque «Excluded stores». |
| .10 | N | `doctor_checks()` fallido en `init` ⇒ `E_PERMISSION` sin escribir. |
| .11 | N | Plugin incompatible en `init` se reporta y se omite; sin plugins sanos aborta sin escribir. |
| .12 | P | `render_mailboxes_text` muestra cuentas/carpetas y nunca `excluded_stores`; solo excluidos ⇒ salida vacía. |
| .13 | P/N | `filter_mailboxes_payload` exige `<driver>:` (`E_USAGE` exit 2), rechaza prefijo inválido y resuelve plugins por etiqueta/UUID exacto (no prefijo de UUID). |
| .14 | N | Filtrado de un driver no abierto ⇒ `E_DRIVER_UNKNOWN`. |
| .15 | P | Firmas de `run_config`/`run_init` sin `mail_root`/`accounts_db`/`backend`; helpers nativos retirados; `config_cli` sin `sys.platform`/`platform_native_driver`/`get_backend`; `sys.platform` solo en `_run_environment_checks`. |

- Archivo: `tests/test_config_cli_unit.py` (nuevo, 519 líneas, `unittest`, sin `cli.main`).
- Requisitos: RF-105, RF-106, RF-112, RF-115, RF-117; AC-185, AC-187, AC-188.
- No se usa `UT-CLI-28` (reservado a M13/M15).

## Coordinación y registro

**Tabla: Propuestas de coordinación para hitos consumidores**

| Tema | Propuesta | Hitos afectados |
|---|---|---|
| Firmas para `cli.py` | `run_config(args, home_path, *, registry, compact)`; `run_init(args, home_path, *, registry, compact, stdin=None, stdout=None)` (sin `mail_root`/`accounts_db`/`backend`); `filter_mailboxes_payload(payload, account_ref, *, opened, registry)` (sin `native_name`; prefijo obligatorio en `mailboxes_text`). `cli.py` debe actualizar sus 3 llamadas; hasta entonces `config`/`init`/`mailboxes` por `cli.main` fallan (R-01). | M13 |
| Salida de `init`/`config` | `init` abre y comprueba los plugins en el paso 1 (un plugin incompatible se reporta con `Skipping plugin ...`); los avisos del sink se imprimen como `  W_CODE: detalle`; sin bloque «Excluded stores»; selección interactiva con `(driver)`. `config add` imprime los avisos del plugin antes de `Updated`/`No changes.`. | M15b |
| Tests legados | `tests/test_config_cli.py`, `tests/test_init_wizard.py` y `tests/test_mailboxes_cli.py` necesitan fixtures `[scope]` prefijadas, `BackendRegistry(entry_points=...)` sin `platform=`, plugins con `AccountRow.excluded_reason` y emisión de `W_STORE_EXCLUDED` por `PluginContext.emit_warning`, y llamadas sin `mail_root`/`accounts_db`/`backend`/`native_name`. | M15b |
| Guard de `tests/test_packaging.py` | Confirmado: `mailquery.cli` importa y los 2 DOC con `skipIf` (DOC-17.03/DOC-28.01) vuelven a correr (`Ran 38 tests`, `OK (skipped=1)`; el skip restante es el de metadatos editables). Retirar el guard y los `skipIf` en M13/M15 tras migrar `cli.py`. | M13/M15 |
| Cobertura | `config_cli.py` e `init_wizard.py` no se miden en M10; medir cobertura global en M16. `mailboxes_text.py` 90.5 % en M10. | M16 |
| D-07 | `config_cli.py` e `init_wizard.py` usan `RESERVED_DRIVER_NAMES` (alias D-07) solo para `opaque`; no se excluyen drivers reservados de la discovery de `init` (son los plugins declarables). El alias se retira cuando `config.py`/consumidores dejen de usarlo. | M13/M16 |
