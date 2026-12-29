# Handoff M15a

- **Estado:** COMPLETO (M15a-2) — aserciones mecánicas terminadas en `test_outlook.py` (7767 líneas, sin crecer); 0 cambios en `src/`. Quedan solo known failures de núcleo/apple enrutados a M16, sin enmascarar.
- **Rama/worktree:** `feature/plugins-agnosticos-y-telemetria-m15a`, `.worktrees/m15a`.
- **Tool calls usados:** ~55 (dentro del presupuesto de 100).

## Hecho (M15a-2)

- `test_outlook.py`: imports a `mailquery_plugins.outlook`/`BackendRegistry`/harness; `_OutlookCliCase` y `_OutlookCommandCase` inyectan registro con `BackendRegistry` fake (factory reconstruye `OutlookBackend` sobre el `PluginContext` del núcleo); `_backend`/`_app`/`_oc` migrados; scopes `outlook:`; errores planos; `W_STORE_EXCLUDED`/`excluded_reason`; doctor dividido (`checks` núcleo + `plugins[].checks`); schema 3/cursors; `quote_segments` vía `body_from_row`; helpers extraídos al harness para no crecer.
- `tests/fakes/run_cli.py`: inyecta `registry_for(home, fake)` y parchea `mailboxes.get_drive_type`; ya no usa `cli.main(..., backend=...)`.
- `tests/fixtures/outlook_cli_harness.py`: `context_for`, `outlook_backend`, `entry_for`, `registry_for`, `run_cli`, `run_with_backend`, `error_message`, `assert_internal`, `uid_of_entry`, `scope_toml`, helpers de fixtures.
- Relanzamiento #1: cerradas las aserciones mecánicas restantes: warnings `W_STORE_EXCLUDED` en candidates/default/body/new (`_matrix_store_warning`/`_SHARED`; stores excluidos solo en `warnings`, no en `accounts`); `OutlookDoctorTests` (`__core__`/`__plugins__`/`__warnings__`, detalle `E_OUTLOOK_COM_UNAVAILABLE`, texto `8/12`); logs OL-29 (`drivers=outlook`, 1 línea de conexión, `code=E_USAGE`); OL-20 `location`; OL-37 comprueba `READONLY_MEMBERS`; OL-25 warnings; OL-31.05 uid `apple_mail:`; `run_new`, `TABLE_CHUNK_ROWS` (`outlook.messages`), `Session` en errores COM, warning S/MIME sin doble prefijo, quote plain con `plain_text_quotes`, boundary con `body_html`, OL-32.03 cache en home del test.

## Gate y fallos abiertos

- `one` (5 módulos): `Ran 456 tests in 331.458s; FAILED (failures=82, skipped=1)` — log `/tmp/mplan-plugins-agnosticos-y-telemetria/m15a2-r1-gate-final.log`. Todos los fallos son known failures de D-05; 1 skip preexistente de host.
- Known failures de núcleo (M16): watchdog timeout (~10), `MessageNotFound` swallow (`OL-35.*`, `OL-34.04`, `OL-31.06`, `OL-40.01/05`), `parse_native_id` no llamado en show (`OL-32.01/02/04–06`, `OL-36.02/03`), `com_call_failed`→`E_PLUGIN_FAILED` (`OL-03.04`, `OL-35.11`, `OL-40.05`, `test_com_internal_error_*`), goldens `TC-09.03/09.04` (fuera de write scope).
- apple_mail preexistentes (fase 1): `parse_native_id` int|str (UT-UID-03.01, 18 UT-AM, `OL-31.05` attachment) y fallback `HTMLBody`→`Body` (UT-BOD-02.06).
- `verify-milestone.py` ejecutado en el commit de cierre; evidencia actualizada.

## Próximo comando

```bash
cd /Users/dayler/dev/github/mailquery/.worktrees/m15a
python3 scripts/run-test.py one tests/test_outlook.py tests/test_plugins.py tests/test_backends.py tests/test_body_sources.py tests/test_uid.py
```
