# Handoff M15a

- **Estado:** INCOMPLETO — 4/5 módulos migrados en el commit `600ee2b`; `tests/test_outlook.py` revertido a la línea base (7769 líneas, sin cambios). `src/` sin cambios.
- **Rama/worktree:** `feature/plugins-agnosticos-y-telemetria-m15a`, `.worktrees/m15a`.
- **Tool calls usados:** ~100 (presupuesto agotado; no se inició más trabajo de migración de `test_outlook.py`).

## Hecho

| Módulo | Resultado | Fallos restantes |
|---|---|---|
| `tests/test_uid.py` | `Ran 14`, `FAILED (failures=1)` | `UT-UID-03.01`: bug preexistente `parse_native_id` (`int` vs `str`) |
| `tests/test_backends.py` | `Ran 39`, `FAILED (failures=18)` | 18 subtests Apple `attachment`/`show` por el mismo `parse_native_id` |
| `tests/test_body_sources.py` | `Ran 31`, `FAILED (failures=1)` | `UT-BOD-02.06`: fallback `HTMLBody`→`Body` del plugin Outlook |
| `tests/test_plugins.py` | `Ran 59`, `OK` | ninguno |
| `tests/test_outlook.py` | `Ran 313`, `FAILED (failures=8, errors=285, skipped=1)` | línea base sin migrar |

Gate: `python3 scripts/run-test.py one tests/test_outlook.py tests/test_plugins.py tests/test_backends.py tests/test_body_sources.py tests/test_uid.py` → `Ran 456 tests ... FAILED (failures=28, errors=285, skipped=1)`; log `m15a-gate.log`. Todos los fallos/errores restantes salvo los 285 errores legados de `test_outlook.py` están justificados por los dos bugs preexistentes enrutados a M16.

## Pendiente

1. **`tests/test_outlook.py` completo** (fase 2 del brief). No es mecánico; requiere rediseño de harness y ~200 aserciones. Evidencia detallada en `evidencia/M15a.md` («`tests/test_outlook.py` — estado y bloqueo»).
2. **Corregir `tests/fakes/run_cli.py:99`** (fuera del ámbito de escritura de M15a): llama `cli.main(cli_argv, home=home, backend=backend)`, pero `cli.main` ya no acepta `backend=`. Debe inyectar un `BackendRegistry` con entry point (como `tests/fixtures/plugin_harness.py:outlook_entry`) y un `config.toml` con `[scope."outlook:<cuenta>"]`. Sin esto fallan 9 tests de subproceso de `test_outlook.py` (6 timeout, 2 doctor failures, 1 not running).
3. **Cobertura:** no ejecutada (no hay `src/` tocado; D-05 la difiere a M16/M18). Si el orquestador la exige, comando en `evidencia/M15a.md`.
4. **Bugs preexistentes a M16** (no tocar en M15a):
   - `parse_native_id` `int` vs `str`: `src/mailquery_plugins/apple_mail/backend.py:317-318`, `src/mailquery/plugins/runtime.py:591`; explica 1 fallo en `test_uid.py` y 18 en `test_backends.py`.
   - Fallback `HTMLBody`→`Body`: `src/mailquery_plugins/outlook/body.py:60-81` (docstring L67 anuncia el fallback; L75-80 no lo implementa cuando solo falla `HTMLBody`); explica 1 fallo en `test_body_sources.py`.

## Hallazgos para quien retome `test_outlook.py`

Puntos que descubrí al intentar la migración mecánica (WIP revertido; no hay diff que revisar):

- `_oc()` → `mailquery_plugins.outlook.com_proxy`; `_app()` → `com_client.connect`; `get_drive_type` se parchea en `mailquery_plugins.outlook.mailboxes`.
- `_backend(fake, **overrides)` → `OutlookBackend(PluginContext(home=..., tmp_dir=..., driver="outlook", native_ids=PluginNativeIds(home, "outlook")), outlook_app=fake, registry=fake.registry, security_center=fake.security_center, pywin32=None, ...)`.
- CLI: `cli.main(argv, home=...)` solo; inyectar `BackendRegistry(entry_points=[entry])` con `FakeEntryPoint`; para que funcionen `warnings` (`W_STORE_EXCLUDED`) y la caché de ids, la factory del entry point debe reconstruir el `OutlookBackend` con el `PluginContext` que entrega el núcleo (no reutilizar el backend preconstruido con su contexto). Config por defecto para casos con perfil por defecto: `[scope."outlook:ana.perez@example.com"]`; el resto de scopes necesita prefijo `outlook:` (los `_scope_toml` / inline `[scope."..."]` actuales no lo tienen).
- Uid impreso: `outlook:<part>` (los helpers `_uid()`/`uid_of` devuelven hoy solo la parte). Estado schema 3: `payload["cursors"]["outlook"]...` (no `payload["cursor"]`); comparar con `output.iso_timestamp` si aplica.
- Errores: sobre plano (`payload["code"]`, `["errors"]`, `["hint"]`); `assert_error` debe esperar `mailquery: core [E_CODE]: ...` (no `mailquery: E_CODE: ...`). `E_OUTLOOK_NOT_RUNNING` → `E_CLIENT_NOT_RUNNING`.
- Log: `event=start ... drivers=outlook` (no `backend=outlook`).
- API retirada en tests: `excluded_stores()`/`payload["excluded_stores"]` → cuentas con `excluded_reason` en `accounts()` + `W_STORE_EXCLUDED` en `payload["warnings"]`; `labels_available`, `parse_uid` (usar `backend.parse_native_id`/`resolve_uid` del core); `doctor` ahora `payload["plugins"][i]["checks"]` (core checks: `python`, `home`, `driver`, `config`, `state`, `lock`; plugin Outlook: `pywin32`, `object_model_guard`, `outlook`, `readonly_strategy`, `stores`; `config`/`plugin` añadidos por el núcleo al plugin); timeout del doctor cambia el texto de checks no evaluados.
- Internos usados por tests: `_uid_part` → `_messages.uid_part`; `_assign_parts` → `_messages.assign_parts`; `_store_folders`/`_profile`/`_walked`/`_folder_object` viven en `backend._mailboxes`; `backend._items` ya no existe; `backend._cache()` es `context.native_ids`; el esquema SQLite de la caché cambió (`cache_native_ids` → tabla de `PluginNativeIds`; revisar `src/mailquery/native_ids.py`).
- `OutlookReadOnlyProxyTests` (89 errores en el intento) depende de la allow-list y forma del proxy COM; hay que revisar `com_proxy`/`com_client` frente a las aserciones de miembros y `READONLY_MEMBERS`.
- Límite: el archivo no puede crecer (>7769). Los helpers nuevos deben vivir en un fixture permitido (`tests/fixtures/plugin_harness.py` o módulo nuevo) o compensarse retirando aserciones obsoletas; el brief actual no incluye esos archivos en el ámbito de escritura.

## Próximo comando

```bash
cd /Users/dayler/dev/github/mailquery/.worktrees/m15a
python3 scripts/run-test.py one tests/test_outlook.py tests/test_plugins.py tests/test_backends.py tests/test_body_sources.py tests/test_uid.py
```

Para retomar solo `test_outlook.py`: `python -B -m unittest tests.test_outlook > /tmp/mplan-plugins-agnosticos-y-telemetria/m15a-test_outlook.log 2>&1` y trabajar por clase (`tests.test_outlook.OutlookDetectionTests`, etc.).
