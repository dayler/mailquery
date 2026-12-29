# Handoff M15e — migración completa de los 3 módulos legados

**Estado:** M15e-2 terminado en la rama `feature/plugins-agnosticos-y-telemetria-m15e`; los 3 módulos migrados. Queda 1 known-failure preexistente de `apple_mail` (no enmascarado).

## Done

- **Fase 1:** `tests/test_state.py` (949 líneas) y `tests/test_logging.py` (965) migrados y verdes; `UT-LOG-03.02` exige `event=start` sin `backend=`.
- **Fase 2 (`tests/test_cli.py`, 4229 ≤ 4536):** imports a `mailquery_plugins.apple_mail.*`; `tests/fixtures/cli_harness.py` nuevo (142) con `CliTestCase`, `spy_entry`, `apple_mail_entry_at`, `fixture_registry`, `error_message`; `DispatchTests` y `BackendInjectionTests` reescritos contra `BackendRegistry`; sobre de error plano; uids `<driver>:`; `DoctorTests` lee `checks` de núcleo y `plugins[]`; `UT-DRV-05.02` conservado; duplicados/obsoletos retirados. `src/`/`scripts/`: 0 cambios.
- **Fase 3:** puerta `one tests/test_cli.py tests/test_logging.py tests/test_state.py` → `Ran 284 tests in 22.573s`, `FAILED (failures=1)`; log `/tmp/mplan-plugins-agnosticos-y-telemetria/m15e-one-final.log`.

## Pending / known

- **Known-failure (D-05, M16):** `UT-CLI-22.04` falla en `attachment apple_mail:2714 --index 1` con `E_PLUGIN_FAILED: driver 'apple_mail' returned an invalid result for parse_native_id`: `AppleMailBackend.parse_native_id` devuelve `int` y `runtime.py:591` valida `str` (`base.py:277` admite `int|str`). Sin `skipIf` ni aserciones debilitadas; propuesta de fix en `work/M15e-proposals.md` §2.
- Propuestas de catálogo pendientes de sincronizar por el orquestador/scribe: `work/M15e-proposals.md` §1–§6 (`log-output.md:31`, `attachments-command.md` 02.08, `cli-config.md` UT-CLI-09/10/11/12/16, `plugins.md`/`retired.md` UT-DRV-05, UT-ST-06.06/.07).
- `verify-milestone.py` sobre el commit final: ver resultado en la respuesta final; árbol limpio tras el commit.

## Next command

```bash
UV_CACHE_DIR=/tmp/mplan-plugins-agnosticos-y-telemetria/uv-cache python3 scripts/run-test.py one tests/test_cli.py tests/test_logging.py tests/test_state.py
```
