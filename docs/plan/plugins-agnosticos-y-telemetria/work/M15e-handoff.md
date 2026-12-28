# Handoff M15e — migración parcial (2 de 3 módulos) y receta para `tests/test_cli.py`

**Estado:** `tests/test_state.py` y `tests/test_logging.py` migrados y verdes en `e3d57ff`.
`tests/test_cli.py` **no se tocó** (4536 líneas, límite duro ≤ 4536). Puerta de 3 módulos roja solo por su import legado.

## Done

- **Base capturada** en `9935d6e` + brief `b391312`: `run-test.py one` de los 3 módulos → `Ran 3 tests`, `FAILED (errors=3)`.
- **`tests/test_state.py`** (1176 → 949, sin crecer): imports post-extracción (`migrate_uid` eliminado), `AppState.cursors`/`StateLoadInfo` sin `migrated`, `UT-ST-02`, `UT-ST-04`, `UT-ST-05`, `UT-ST-07.01–.05` (validación `schema: 3` y conservación de drivers no instalados), `UT-ST-01`, `UT-ST-08`; `UT-ST-06` (migración `schema: 1 → 2`, retirado en `docs/tests/retired.md`) eliminado con `MigrationTest` y `PeekThroughRunNewTest`. `RunLock`/reintentos intactos.
- **`tests/test_logging.py`** (919 → 965, ≤ 1050): imports `mailquery_plugins.apple_mail.{store,accounts,backend}`, `mailquery_plugins.outlook.com_proxy`; CLI con `BackendRegistry` inyectado (`apple_mail_entry`); `event=start` sin `backend=` y `UT-LOG-03.02` actualizado (AC-179); eventos store/accounts asertados en sus loggers de plugin; watchdog por `PluginContext.log_event` + `_plugin_log_event`; `UT-LOG-04.02`/`05.06` conservan el escenario real de `W_ACCOUNT_LABELS_UNAVAILABLE`.
- **Evidencia y propuestas** escritas; ver `evidencia/M15e.md` y `work/M15e-proposals.md`.

## Pending

- **`tests/test_cli.py`**: migración completa pendiente (≈77 puntos del brief). `run-test.py one tests/test_cli.py` falla hoy en importación:
  1. L29 `from mailquery.backends import apple_mail as apple_mail_mod` y L31 `from mailquery.backends.apple_mail import AppleMailBackend` → `mailquery_plugins.apple_mail.*` (p. ej. `from mailquery_plugins.apple_mail import AppleMailBackend`; `accounts`, `emlx`, `store` si aparecen).
  2. L1854 (inline) `from mailquery.store import open_store` → `from mailquery_plugins.apple_mail.store import open_store`.
  3. L30 `MessageNotFound` sigue existiendo en `mailquery.backends.base` (también exportado por `mailquery.plugins`); no es bloqueante.
- **Puerta de 3 módulos** (`one tests/test_cli.py tests/test_logging.py tests/test_state.py`): roja por `test_cli`; `test_state.py` (57) y `test_logging.py` (36) verdes por separado y juntos (93).
- **Evidencia:** registrar en `M15e.md` resultados/cobertura de `test_cli.py` y skips preexistentes de plataforma/config cuando se migre.

## Next command

```bash
cd /Users/dayler/dev/github/mailquery/.worktrees/m15e
UV_CACHE_DIR=/tmp/mplan-plugins-agnosticos-y-telemetria/uv-cache python3 scripts/run-test.py one tests/test_cli.py
```

(Log a `/tmp/mplan-plugins-agnosticos-y-telemetria/m15e-cli.log`; resumen y fallos, no `-v`.)

## Receta de migración de `tests/test_cli.py` (contrato post-M13)

Patrones ya migrados que sirven de referencia: `tests/test_integration.py` (`IntegrationBase`), `tests/test_cli_unified.py` (`_CliCase`), `tests/test_content_wiring.py`, `tests/fixtures/plugin_harness.py` (`apple_mail_entry`, `apple_mail_spy_entry`, `run_cli`).

1. **Harness `_CliTestCase.run_cli` (L159–183):** `cli.main` ya solo acepta `(argv, *, home=)`; eliminar `mail_root=`, `accounts_db=`, `backend=`. Inyectar registro con `mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry)` y `BackendRegistry(entry_points=[apple_mail_entry(self.fx)])`; `home=self.fx.home`. El repo tiene `DEFAULT_CONFIG` con bloques `[scope."apple_mail:..."]`; escribir configuración cuando el test necesite cuentas/plugins.
2. **Inyección de dobles:** usar `apple_mail_spy_entry(backend)` para dobles con driver `apple_mail` (p. ej. `FakeAttachmentBackend`, `_MessageNotFoundBackend`) o `FakeEntryPoint(driver, plugin=factory)` con `driver`, `plugin_api`, `capabilities`, `native_order` y `check_compatibility = staticmethod(lambda: None)` (el registro invoca `check_compatibility` antes de instanciar; `FakeAttachmentBackend` no lo implementa). Config con `[scope."<driver>:<cuenta>"]`. El `driver` del doble debe coincidir con el nombre del entry.
3. **`get_backend` / internals retirados:** `cli_mod.get_backend` y `cli_mod.run_mailboxes` ya no existen; `run_search`, `run_new`, `run_show` cambiaron de firma. `DispatchTests` (L819–966) y `BackendInjectionTests` (L969–1088) prueban internals eliminados: reescribir contra `BackendRegistry` o retirar lo duplicado por `tests/test_cli_unified.py`/`test_doctor.py`/`test_integration.py` (decisión del orquestador si implica retirar casos; sin IDs nuevos). `run_mailboxes` mockeado → ejecutar `mailboxes` real con plugin o inyectar registro.
4. **Sobre de error plano:** `payload["error"]["code"]` → `payload["code"]`; `payload["error"]["hint"]` → `payload["hint"]`; `payload["error"]["message"]` ya no existe: derivar de `payload["errors"][0]` con gramática `core [<CODE>]: <msg>` / `<driver> [<CODE>|<PLUGIN>]: <msg>` (o helper local). Afecta `assert_error` (L206) y ~100 referencias `["error"]`. `failed[]` de `show` con `ok: true` conserva su formato por elemento (revisar `_failed_entry` en `cli.py`); comparaciones `second["error"] == payload["error"]` (L3657) deben pasar a `code`/`errors`/`hint`.
5. **UIDs con `<driver>:` obligatorio:** `show`/`attachment`/`--account`/`--uid` deben llevar prefijo; p. ej. L916 `["show","83143"]`, L1975, L1989, L2590, L2908, L3043 → `apple_mail:<n>` (helper `prefixed_uid`; en dobles `f"apple_mail:{backend.native_uid}"`). `--version` (L2080) sin campo `backend`; formato `mailquery <ver> (Python …; …; drivers: apple_mail 3.0.0, …)` con `entry_points` y `version` del `FakeEntryPoint`.
6. **Doctor (L1235–1849):** `checks[]` solo núcleo (`python`, `home`, `driver`, `config`, `state`, `lock`); `accounts_db`, `mail_root`, `store`, `schema`, etc. pasan a `doctor_checks()` del plugin dentro de `plugins[]`; `_doctor(...)` con `mail_root=`/`accounts_db=` debe construir el entry de `apple_mail` con esas rutas (o sobre el fixture) en vez de kwargs de `cli.main`. Ver `tests/test_doctor.py` para aserciones ya migradas.
7. **Attachment (L2426+):** `AttachmentTestBase.run_attachment` pasa `backend=`; envolverlo en spy entry y quitar `mail_root/accounts_db/backend` de `run_cli`; `plugin_registry` (L2469) usa `FakeEntryPoint(..., plugin=backend)` con instancia sin `check_compatibility` → `E_PLUGIN_INCOMPATIBLE`; usar factory con `check_compatibility`. `AttachmentLogTests` L3461 espera `event=start command=attachment backend=apple_mail drivers=apple_mail` → sin `backend=`.
8. **Log y `emlx_path`:** L1018 espera `backend=injected` en log → el arranque ya solo registra `command=`/`drivers=`; L1984 `assertIn("emlx_path", message["source"])` → `source.location` (`emlx_path` generalizado a `location`). `tests.mocks.accounts_db_unavailable` sigue existiendo; los tests de `doctor` con `accounts_db=` deben ir a `plugins[]`/`doctor_checks()`.
9. **Límites:** `test_cli.py` no puede crecer (>4536): reemplazos 1:1 o recortes; sin nuevos IDs de test (siguiente libre `UT-LOG-07`); comentarios de test solo citan RF/AC del PRD y UT/TC del catálogo (nunca milestones/IDs de plan). `verify-milestone.py` + `run-test.py one tests/test_cli.py` y registrar fallos/cobertura/skips en `M15e.md`.
10. **NO-ENMASCARAR:** si aparece alguno de los 3 bugs preexistentes de `apple_mail` (afinidad SQLite, `parse_native_id` str-only, `recipients()` uid str vs int), no debilitar aserciones ni añadir `skipIf`: dejarlo como known-failure en `M15e.md` y anotarlo en `work/M15e-proposals.md` (D-05 → M16).

## Open failures

- `ERROR: test_cli` (importación) en la puerta de 3 módulos; único fallo actual (1 error, 94 tests).
- `verify-milestone.py` verde sobre los archivos Python cambiados (`e3d57ff`); tras el commit de evidencia se reejecuta y el árbol debe quedar limpio.
- No hay fallos abiertos en `test_state.py`/`test_logging.py`.
