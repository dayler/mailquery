# Handoff M15a

- **Estado:** INCOMPLETO — M15a-2 con migración estructural de `test_outlook.py` (7767 líneas, ≤7769), `tests/fakes/run_cli.py` y `tests/fixtures/outlook_cli_harness.py`; 0 cambios en `src/`.
- **Rama/worktree:** `feature/plugins-agnosticos-y-telemetria-m15a`, `.worktrees/m15a`.
- **Tool calls usados:** ~100 (presupuesto agotado; no iniciar más trabajo de migración).

## Hecho (M15a-2)

- `test_outlook.py`: imports a `mailquery_plugins.outlook`/`BackendRegistry`/harness; `_OutlookCliCase` y `_OutlookCommandCase` inyectan registro con `BackendRegistry` fake (factory reconstruye `OutlookBackend` sobre el `PluginContext` del núcleo); `_backend`/`_app`/`_oc` migrados; scopes `outlook:`; errores planos; `W_STORE_EXCLUDED`/`excluded_reason`; doctor dividido (`checks` núcleo + `plugins[].checks`); schema 3/cursors; `quote_segments` vía `body_from_row`; helpers extraídos al harness para no crecer.
- `tests/fakes/run_cli.py`: inyecta `registry_for(home, fake)` y parchea `mailboxes.get_drive_type`; ya no usa `cli.main(..., backend=...)`.
- `tests/fixtures/outlook_cli_harness.py`: `context_for`, `outlook_backend`, `entry_for`, `registry_for`, `run_cli`, `run_with_backend`, `error_message`, `assert_internal`, `uid_of_entry`, `scope_toml`, helpers de fixtures.

## Pendiente

1. Completar aserciones mecánicas restantes en `test_outlook.py` (ver fallos del último log filtrado): warnings esperados `W_STORE_EXCLUDED` en tests de candidates/default (`_SHARED`/`_matrix_store_warning`), `OutlookDoctorTests` (helpers ya devuelven `__core__`/`__plugins__`/`__warnings__` pero faltan expectativas), logs OL-29 (`drivers=outlook`, línea de conexión ya no aparece 6 veces), `OL-20` clave `location`/source, `OL-37` test de fuente com_proxy, `OL-25` warnings, `OL-31.05` comparación Apple (golden/Apple bug), `OL-32/35/36/40` ya en known failures de núcleo.
2. **Known failures de núcleo (D-05, no enmascarar)** registrados en `evidencia/M15a.md` y brief: watchdog timeout Outlook (~10 tests, hang ~60s), `MessageNotFound` swallow (~15), `parse_native_id` no llamado en show (~20), `com_call_failed`→`E_PLUGIN_FAILED` (OL-03.04/35.11/40.05), goldens de error TC-09.03/04 (fuera de write scope). Propuestas M16 en `work/M15a-proposals.md` §6.
3. **Gate:** no re-ejecutado completo tras el último pase; último filtrado (303 no-hang) en `/tmp/mplan-plugins-agnosticos-y-telemetria/m15a2-final-filtered.log` (`Ran 303 tests in 12.965s; FAILED (failures=80, errors=4, skipped=1)`). Ejecutar `python3 scripts/run-test.py one tests/test_outlook.py tests/test_plugins.py tests/test_backends.py tests/test_body_sources.py tests/test_uid.py` (los timeout tardan ~60s cada uno y fallan known) y `verify-milestone.py ...`.
4. Bugs apple_mail preexistentes (fase 1) siguen enrutados a M16.

## Próximo comando

```bash
cd /Users/dayler/dev/github/mailquery/.worktrees/m15a
python3 scripts/run-test.py one tests/test_outlook.py tests/test_plugins.py tests/test_backends.py tests/test_body_sources.py tests/test_uid.py
```
