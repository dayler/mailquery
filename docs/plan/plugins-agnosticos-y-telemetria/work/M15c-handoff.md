# Handoff M15c — estado, pendientes y siguiente comando

## Hecho

- 6 de 8 módulos migrados al contrato agnóstico y en verde (130 tests): `test_search_limits.py` (11), `test_show_native_id.py` (10), `test_search_cursor.py` (15), `test_search_text_any.py` (13), `test_search_matches.py` (21), `test_multidriver.py` (60).
- Límites respetados: `test_multidriver.py` 1591 ≤ 1596; los otros 5 ≤ 1050. `test_search.py` (3876) y `test_group_count.py` (1830) sin tocar.
- Cero cambios en `src/` y `scripts/`. Evidencia, propuestas y este handoff comprometidos en la rama.
- Patrones de migración ya establecidos en la rama (reutilizar):
  - `BackendRegistry` sin `platform=`; `cli.main(argv, home=...)` sin `mail_root`/`accounts_db`/`backend`; parchear `cli_mod.BackendRegistry` para inyectar el registry.
  - Apple Mail fixture: `AppleMailBackend(None, mail_root=fx.mail_root, accounts_db=fx.accounts_db, tmp_root=fx.home / "tmp")`, `capabilities = {**AppleMailBackend.capabilities, "execution": "direct"}`, entry `apple_mail_spy_entry(backend)` y `backend.close = lambda: None` + cleanup `AppleMailBackend.close` (reutiliza el backend entre comandos; el core cierra el plugin al final de cada sesión).
  - Outlook: constructor `OutlookBackend(PluginContext(home=..., tmp_dir=...), outlook_app=fake, registry=..., security_center=..., pywin32=True, tmp_root=...)`; ver helper `_outlook_spy_entry` en `tests/test_search_text_any.py`.
  - Errores planos: `payload["code"]`, `payload["errors"][0]`, `payload["hint"]`.
  - Firmas: `search.run_search(config, filters, registry=..., ...)`, `search.run_new(config, state, registry=..., ...)`, `search.run_show(config, uid, driver=..., registry=..., ...)`, `search.run_mailboxes(config, registry=..., fields=...)`.
  - `new`/estado: `StateStore(home)` sin segundo argumento; escribir schema 3 con `cursors` por driver (`last_date_received`, `last_uid` y `emitted_uids` prefijados con el driver, `lookback_seconds`, `updated_at` ISO); `payload["cursors"][driver] = {"previous", "current"}` ISO. Ver helpers `seed_cursor`/`_cursor` en `tests/test_multidriver.py`.
  - `excluded_stores` eliminado; `event=start` sin `backend=`; `cli_mod._close_logging_handlers` → `cli_mod.close_logging_handlers`; `build_matches` se parchea en `mailquery.search_plugins`; scopes con prefijo `apple_mail:`/`outlook:`; `show` con uid prefijado; `source.location` sustituye a `source.emlx_path`.

## Pendiente

1. **`tests/test_group_count.py`** (1830 líneas, NO CRECER ≤1830):
   - Imports 28-31 (`mailquery.emlx`, `mailquery.backends.get_backend`; `emlx` puede quedar sin uso o pasar a `mailquery_plugins.apple_mail.emlx`).
   - `_plugin_registry` 86-93: quitar `platform=sys.platform`; valorar incluir entry Apple Mail fixture si se usa con configs Apple.
   - `_HomeCase` 147-185: `_close_logging_handlers` (156, 195), `run_cli(..., backend=)` (158-169), `outlook_backend` con `get_backend` (175-185) → `OutlookBackend` + spy entry.
   - `_AppleCase.run_cli` 207-220: quitar `mail_root`/`accounts_db` e inyectar registry con `apple_mail_spy_entry`/`apple_mail_entry(self.fx)`; `run_error` 227 → `payload["code"]`.
   - `_PluginCase.config`/`run_core` 249-272: `run_search(config, filters, registry=...)` (sin `drivers`/`native`).
   - Errores anidados: 673, 686-688, 701-705, 731-752, 857-877, 907, 922-934 → plano (`code`, `errors[0]`, `hint`).
   - Configs `[scope]` sin prefijo: 71 (`TWO_ACCOUNT_CONFIG`), 409-411, 1008, 1043, 1053, 1072, 1083, 1103, 1124, 1194, 1487 → `apple_mail:`/`outlook:`/driver correspondiente.
   - Llamadas directas `search.run_search(backend, config, ...)` en 1009-1207 (hoy firma antigua y configs sin prefijo) → migrar a `run_search(config, filters, registry=...)` con backend/registry de fixture o dobles; revisar mocks `mailquery.store.open_store` (717) y `cli_mod.main(...)` (725, 1746).
2. **`tests/test_search.py`** (3876 líneas, NO CRECER ≤3876):
   - Imports 33-47 (`emlx`, `AccountLabels`, `AppleMailBackend`, `open_store`), `MailqueryError`/`StateStore` se quedan; `tests.mocks.accounts_db_unavailable` sigue sirviendo.
   - `SearchFixtureTest.setUp` 311-321 y helpers `seed_state` 336-363 (schema 2 con `cursor`/`emitted_uids` → schema 3 con `cursors` por driver, `StateStore(self.fx.home)`); `run_search` 375-379.
   - `run_cli` 3734-3752 (quitar `mail_root`/`accounts_db`/`backend`, inyectar registry).
   - Llamadas directas a `search.run_new` (1028, 1064, 1274), `search.run_show` (1373, 1411, 1575, 1599, 2226, 2258, 2317, 2368, 2386, 2416, 2426, 2485, 2554, 2558), `search.run_mailboxes` (1599...), `search.run_search` (377, 714-900, 1005, 2261, 2321, 2442, 2512, 2898) y construcciones directas `open_store`/`AccountLabels`/`AppleMailBackend` (313-320, 1054-1065, 1554-1562, 2063, 2205-2226, 2247-2267, 2312-2328, 2411-2443).
   - Cursor de `new` en 355, 1072-1356, 2723, 2929 → `cursors` por driver + anillo por driver; `{"count",...,"cursor",...}` 1112 → `cursors`.
   - `source.emlx_path` 1458-1486 → `source.location`; `excluded_stores` 1611-1613 → ausencia/W_STORE_EXCLUDED; `mock.patch("mailquery.emlx.*")` 1730/1746 → `mailquery_plugins.apple_mail.emlx.*` (o el módulo que corresponda en el plugin).
   - Errores anidados 3344-3346, 3758-3876 → plano; `BackendRegistry(... platform=...)` 2683, 2895, 3121, 3487, 3855, 3868 sin `platform`; `_close_logging_handlers` 3734.
3. Tras migrar ambos: ejecutar la suite completa de 8 módulos y la puerta `verify-milestone.py` + `git status --short && git diff --check`, registrar el resumen en `evidencia/M15c.md` (actualizar el estado parcial) y, si aparecen bugs preexistentes de `apple_mail`, registrarlos como known-failure y añadirlos a `work/M15c-proposals.md` sin enmascararlos.

## Siguiente comando

```bash
python3 scripts/run-test.py one tests/test_group_count.py tests/test_search.py
```

Luego:

```bash
python3 scripts/run-test.py one tests/test_search.py tests/test_group_count.py tests/test_multidriver.py tests/test_search_matches.py tests/test_show_native_id.py tests/test_search_cursor.py tests/test_search_limits.py tests/test_search_text_any.py
python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check
```

## Fallos abiertos

- `tests/test_group_count.py`: `ImportError: cannot import name 'emlx' from 'mailquery'`.
- `tests/test_search.py`: `ImportError: cannot import name 'emlx' from 'mailquery'` (y, tras quitar ese, quedan `mailquery.accounts` / `mailquery.store` / `mailquery.backends.apple_mail` en los imports 34-47).
- Gate global: falla por esos 2 módulos (132 tests ejecutados, 130 OK, 2 errores de importación); `git diff --check` limpio; límites de líneas respetados.
