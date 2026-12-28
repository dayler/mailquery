# Handoff M03 — consumidores fuera de alcance pendientes de migrar

M03 quedó **verde** en su puerta (`one`, `cov` 100.0 % y `verify-milestone.py` PASS) en
`f722d00`. Este handoff recoge los cambios fuera del ámbito de M03 que la nueva
API exige y que pertenecen a otros milestones. No se editó ningún archivo fuera
del ámbito.

## 1. Hecho

- `uid.py`: `<driver>:<native_id>` obligatorio (`split_uid`/`parse_uid` sin `:` ⇒
  `E_USAGE`, exit 2); `platform_native_driver` retirado; sin `sys.platform` ni
  referencias a clientes.
- `state.py`: `schema: 3` con `cursors: dict[str, Cursor]` por driver (marca,
  `emitted_uids` con anillo de 1.000 por driver, `lookback_seconds`,
  `updated_at`); sin migración `schema: 1`; `schema != 3` ⇒ `E_STATE_CORRUPT`
  (exit 3) con hint de renombrar o eliminar `~/.mailquery/state.json`; sin
  validación ni poda por drivers no instalados; bloqueo y permisos privados
  delegados en `mailquery._platform`; `_lock_fd`/`_unlock_fd` se conservan como
  envoltorios de `_platform.lock_fd`/`unlock_fd`.
- `logging_setup.py`: permisos privados vía `_platform.chmod_private_dir` y
  `_platform.chmod_private_file`; `_close_handlers` y el nuevo `close_logging()`
  restablecen `_current_run_id = "-"`.
- `tests/test_state_v3.py`: 43 tests (UT-UID-04, UT-ST-09, lock y logging).

## 2. API nueva de `state.py` para M11 y M13

**Tabla: Contrato de `state.py` que deben consumir M11 y M13**

| Punto | Antes | Ahora |
|---|---|---|
| Construcción | `StateStore(home, is_installed)` | `StateStore(home)` |
| Estado en memoria | `AppState.cursor`, `AppState.emitted_uids` | `AppState.cursors: dict[str, Cursor]` (clave = driver) |
| `Cursor` | `last_date_received`, `last_uid`, `lookback_seconds` | añade `emitted_uids: tuple[str, ...]` y `updated_at: str` |
| Avance | `record_new(state, emitted, lookback_seconds, command="new")` | `record_new(state, emitted, lookback_seconds, command="new", drivers=[...])`; `drivers` nombra los drivers sanos aunque no emitan; solo esos avanzan; los demás cursores se conservan intactos |
| `load_info` | `exists`, `persisted_schema`, `migrated`, `migration_pending`, `pruned_emitted_uids`, `pruned_drivers` | `exists`, `persisted_schema` |
| Migración | `migrate_uid` | retirada (sin migración `schema: 1`) |
| Payload | `schema`, `updated_at`, `last_run`, `cursor`, `emitted_uids` | `schema: 3`, `updated_at`, `last_run`, `cursors[<driver>]` (marca entera epoch, `last_uid`, `emitted_uids`, `lookback_seconds`, `updated_at`) |

## 3. Pendientes por archivo y milestone

**Tabla: Migraciones fuera del ámbito de M03**

| Archivo | Punto | Cambio requerido | Milestone |
|---|---|---|---|
| `src/mailquery/config.py` | L106, L626 (y usos `native_driver` ~L312–L323, L634–L635) | Retirar `from mailquery.uid import platform_native_driver` y la inferencia de driver por SO; exigir prefijo `<driver>:` (M09 ya lo pide). Al retirarlo se recuperan los importadores transitivos. | M09 |
| `src/mailquery/config_schema.py` | — | Sin cambios por M03 (`is_valid_driver`/`driver_unknown` siguen en `uid.py`). | M09 |
| `src/mailquery/config_cli.py` | L36, L324, L550 | Retirar el import y el default `platform_native_driver()`; exigir `<driver>:` en `config add`/`remove` e `init --yes --account` (M10 ya lo pide). | M10 |
| `src/mailquery/init_wizard.py` | L35, L705 | Retirar el import y el default `platform_native_driver()`; `init --yes --account` exige prefijo (M10 ya lo pide). | M10 |
| `src/mailquery/search.py` | L341 (`_driver`), L887/937 (`app_state.cursor`/`emitted_uids`), L1006/1075 (`record_new`), L3075 (`_cursor_payload`), L48 (`Cursor`, `EmittedUid`) | Usar `app_state.cursors`, `cursor.emitted_uids` y `record_new(..., drivers=healthy)`; emitir `cursors: {<driver>: {previous, current}}` y retirar la inferencia por SO (M11 ya lo pide). | M11 |
| `src/mailquery/cli.py` | L879–L1053 (`_native_driver_name`, `parse_uid(..., native_driver=...)`), L1773 y L2671 (`StateStore(home, ...)`), L2680–L2702 (bloque `state` de `doctor`: `info.migration_pending`, `state.cursor`, `info.pruned_*`), L3205+ (`_close_logging_handlers`) | Quitar `native_driver=` de `parse_uid` y toda inferencia por SO; `StateStore(home)`; `doctor` informa `schema: 3` y los drivers de `state.cursors`; `_close_logging_handlers` puede delegar en `logging_setup.close_logging()`; retirar `backend=` de `event=start` (M13 ya lo pide). | M13 |
| `src/mailquery/cli_help.py`, `cli_validation.py`, `config_writer.py`, `harness_install.py`, `init_view.py`, `mailboxes_text.py`, `mcp_server.py` | Imports transitivos | No requieren cambio propio por M03: importan `mailquery.config`, que vuelve a importar cuando M09 retire `platform_native_driver`; revisar en M13/M14a si queda alguna mención a `native_driver`. | M09/M13/M14a |
| `tests/test_uid.py` | Uso de `parse_uid(..., native_driver=...)` y aceptación de uid sin prefijo | Retirar `native_driver=` y los casos de fallback; el uid sin prefijo espera `E_USAGE` (UT-UID-04); `platform_native_driver` ya no existe. | M15a |
| `tests/test_state.py` | Importa `migrate_uid`; usa `StateStore(home, is_installed)`; espera `STATE_SCHEMA == 2`, `AppState.cursor`/`emitted_uids`, migración `schema: 1`, poda y `load_info.migrated`/`pruned_*` | Retirar UT-ST-06 y aserciones de migración/poda; migrar a `schema: 3`, `AppState.cursors`, `Cursor` con anillo/`updated_at`, `StateStore(home)`; el bloque `doctor` espera `schema: 3` y cursores por driver (M15e ya lo pide). | M15e |
| `tests/test_logging.py` | `_close_log_handlers` local | Sin cambio obligatorio por M03; puede usar `logging_setup.close_logging()` si se desea. | M15e |
| `tests/test_fields.py`, `tests/test_integration.py`, `tests/test_mailboxes.py`, `tests/test_multidriver.py`, `tests/test_cli.py` | `StateStore(home, is_installed)` y aserciones de estado global | `StateStore(home)` y contrato `schema: 3`/`cursors` cuando se migren. | M15b–M15e |
| `docs/prd/11-modelo-de-datos.md`, `docs/prd/12.05-1-contrato-json.md`, `docs/tests/state-backends.md`, `acceptance-matrix.md`, `retired.md` | Contrato `schema: 2`/migración | Propuestas en `work/M03-proposals.md`; conciliación en M16. | M16 |

## 4. Estado de importación tras M03

- Importan limpiamente (comprobado con `PYTHONPATH=src`): `mailquery.uid`,
  `mailquery.state`, `mailquery.logging_setup`, `mailquery.errors`.
- Fallan al importar por el símbolo retirado `platform_native_driver`:
  `config.py` (directo) y, en cascada, `config_writer.py`, `cli.py`,
  `cli_help.py`, `cli_validation.py`, `harness_install.py`, `init_view.py`,
  `mailboxes_text.py`, `mcp_server.py`; además `config_cli.py`,
  `init_wizard.py` y `search.py` lo usan directamente. Se recuperan al migrar
  `config.py` (M09), `config_cli.py`/`init_wizard.py` (M10), `search.py` (M11) y
  `cli.py` (M13). Es la regresión temporal aceptada en D-05/R-01; el gate de M03
  solo ejecuta `tests/test_state_v3.py`.

## 5. Siguiente comando

- Reproducir la puerta de M03 en `.worktrees/m03`:
  `python3 scripts/run-test.py one tests/test_state_v3.py`
- Para M11: consumir `StateStore(home)`, `AppState.cursors[driver]` y
  `record_new(..., drivers=healthy)`; `Cursor.last_date_received` sigue siendo
  entero epoch y `Cursor.updated_at` es ISO local (ver propuestas para la
  ambigüedad del ejemplo de la especificación con ISO en `last_date_received`).

## 6. Fallos abiertos

- Ninguno en el ámbito de M03. Las puertas `one`, `cov` (100.0 %) y
  `verify-milestone.py` (`status: PASS`, árbol limpio) pasaron en `f722d00`.
- Los fallos de consumidores fuera de ámbito listados arriba no bloquean la
  puerta de M03 y quedan asignados a M09/M10/M11/M13/M15a–M15e.
