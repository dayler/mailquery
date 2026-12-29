# Handoff M09 — configuración con prefijo obligatorio y empaquetado

**Estado:** M09 completo en su ámbito y puerta de cierre en verde en `7d243ad`: gate 1 `Ran 72 tests in 0.430s` — `OK (skipped=3)`; cobertura acotada de `config_writer.py` 96.6 %; `verify-milestone.py` `status: PASS`, árbol limpio; D-08 reanudado (`tests/test_cli_style.py`: 8 tests, 0 skips, 121 líneas). Los 3 skips de `test_packaging.py` son esperados y se detallan en §5. Sin cambios fuera del ámbito de escritura salvo la resolución (c) aceptada por el orquestador.

## 1. Hecho

- `pyproject.toml`: entry points `apple_mail = "mailquery_plugins.apple_mail:AppleMailBackend"` y `outlook = "mailquery_plugins.outlook:OutlookBackend"`; `[tool.coverage.run].source = ["src/mailquery", "src/mailquery_plugins"]`.
- `src/mailquery/config_schema.py`: `_parse_scopes` exige `<driver>:`; bloque sin prefijo ⇒ `E_CONFIG_INVALID` (exit 2) con hint `<driver>:<cuenta>`; prefijo malformado ⇒ `E_DRIVER_UNKNOWN`; prefijo no instalado ⇒ `E_DRIVER_UNKNOWN`; `ScopeEntry.driver`/`account` siempre cadenas.
- `src/mailquery/config.py`: sin `platform_native_driver`, sin inferencia por SO ni nombres de cliente; `_is_internal_driver` usa `RESERVED_DRIVER_NAMES` (D-07); `resolve_scope` y `declared_drivers`/`driver_in_scope`/`require_driver_in_scope` sin `native=`; `AccountRow.excluded_reason` omite la cuenta declarada sin `E_CONFIG_ACCOUNT_UNKNOWN`; `_unknown_account` no ofrece cuentas excluidas; `_resolve_account` ya no lee `store_index`/`labelled`/`excluded`; se retiran `labels_available`, `E_ACCOUNT_LABELS_UNAVAILABLE` y `_CONSERVATIVE_LABELS_HINT` (etiqueta no resuelta ⇒ `E_CONFIG_ACCOUNT_UNKNOWN`; UUID y prefijo ≥ 8 de drivers reservados resuelven).
- `src/mailquery/config_writer.py`: permisos privados vía `_platform.chmod_private_dir`, `chmod_private_file` y `fchmod_private`; sin `sys.platform`.
- `tests/test_config_writer.py` (UT-CFG-09, 15 tests), `tests/test_config_reorg.py` (UT-CFG-11, 19 tests), `tests/test_packaging.py` (PKG-01/02/03/04, 38 tests), `tests/test_cli_style.py` (D-08, 8 tests), `tests/fakes/plugin.py` (targets `mailquery_plugins.*` y `check_compatibility()` en el doble y en la fábrica), `tests/fakes/run_cli.py` (imports post-extracción; construye `OutlookBackend` con `PluginContext` de test sin sink).
- Resolución (c) del orquestador en `tests/test_packaging.py`: `from mailquery import cli` pasa a guard `try/except ImportError` con `cli = None`; `@unittest.skipIf(cli is None, "the CLI command parser is unavailable")` en `test_doc_17_03_no_six_command_wording` y `test_doc_28_01_search_help_documents_the_flag`; los tests de entry points/PKG corren sin importar `cli`.

## 2. Contrato nuevo para M10, M11, M13 y M15

**Tabla: Cambios de contrato de la configuración**

| Punto | Antes | Ahora |
|---|---|---|
| `ScopeEntry` | `driver`/`account` podían ser `None` (driver nativo) | `driver: str` y `account: str` siempre presentes; `account_ref` devuelve `account` o `key`; bloque sin prefijo ⇒ `E_CONFIG_INVALID` |
| `resolve_scope` | `native=` opcional; bloques sin prefijo al driver nativo | `resolve_scope(config, backend, excluded=None, *, drivers=None, with_mailboxes=True)`; `backend` se cataloga por su `.driver`; todo bloque usa `entry.driver` |
| `excluded` de `resolve_scope` | Recibía `{label, path, reason}` de stores excluidos | Se acepta por compatibilidad, pero una cuenta con `excluded_reason` se omite sin añadir entrada: el warning lo emite el plugin |
| `declared_drivers` / `driver_in_scope` / `require_driver_in_scope` | Aceptaban `native=` | Sin `native=`; orden de declaración, sin duplicados |
| `_resolve_account` | `(key, accounts, labels_available, *, opaque=False)`; leía `store_index`/`labelled`/`excluded` | `(key, accounts, *, opaque=False)`; lee `uuid`/`label`/`email`/`excluded_reason` |
| `AccountRow.excluded_reason` | `excluded` (legado) | Cuenta declarada omitida del resultado, sin `E_CONFIG_ACCOUNT_UNKNOWN` y sin ofrecerse en hints; no se añade a `excluded` |
| Labels | `backend.labels_available`; `E_ACCOUNT_LABELS_UNAVAILABLE` | Sin atributo ni error en la tríada; `W_ACCOUNT_LABELS_UNAVAILABLE` lo emite el plugin; etiqueta no resuelta ⇒ `E_CONFIG_ACCOUNT_UNKNOWN` |
| Nombres de driver | `_INTERNAL_DRIVERS = {"apple_mail", "outlook"}` | `RESERVED_DRIVER_NAMES` de `mailquery.plugins.api` (D-07); alias a retirar en M13/M15 |

## 3. Pendientes por archivo y milestone

**Tabla: Migraciones fuera del ámbito de M09**

| Archivo | Punto | Cambio requerido | Milestone |
|---|---|---|---|
| `src/mailquery/config_cli.py` | L36 (`from mailquery.uid import ..., platform_native_driver`), L324 (`entry.driver or platform_native_driver()`), L550 (`_native_driver`) | Retirar el import roto y el default por SO; exigir `<driver>:` en `config add`/`remove` e `init --yes --account`; construir `PluginContext(emit_warning=...)`; quitar `get_backend` | M10 |
| `src/mailquery/init_wizard.py` | L35/L705 (`platform_native_driver`), L166/L337–L346 (`get_backend`, `registry.info`, `metadata.get("internal")`, `registry.open`) | Retirar import/default por SO; abrir cada plugin con el registro; construir `PluginContext` con sink | M10 |
| `src/mailquery/mailboxes_text.py` | L12/L63 (`_is_internal_driver`, `_resolve_account`) | Adaptar a `_resolve_account(key, accounts, opaque=...)`; sin `labels_available` | M10 |
| `src/mailquery/search.py` | `_native_driver` (L341), `_resolved_scope` (L1451: pasa `native=` y `excluded=`), `_driver_pool`, `_activation_warnings`/`_labels_warnings` (`labels_available`), `_store_excluded_warning`, claves legadas `labelled`/`excluded` | Consumir el contrato nuevo; quitar `native=`/`excluded=`; construir y cablear `PluginContext(emit_warning=...)` para que `W_STORE_EXCLUDED`/`W_ACCOUNT_LABELS_UNAVAILABLE` entren por el sink; no reañadir `W_STORE_EXCLUDED` desde `excluded` | M11 |
| `src/mailquery/cli.py` | `_native_driver_name` (L879), `require_driver_in_scope(..., native=)` (L1071/L1091), `declared_drivers(config, native=)` (L1378/L2755/L2977), `resolve_scope(..., native=...)` (L2876), `entry.driver is not None`/`entry.driver != native` (L3072), `_record_config_check`/`_plugin_config_check`, `backend.labels_available`/`a.get("labelled")`/`a.get("excluded")` (L3040–L3045) | Consumir el contrato nuevo; construir y cablear `PluginContext` y el sink; retirar el shim `backends/__init__.py` | M13 |
| `tests/test_packaging.py` | Guard de `mailquery.cli` y `@unittest.skipIf` de `test_doc_17_03_no_six_command_wording` / `test_doc_28_01_search_help_documents_the_flag` | Cuando `cli → config_cli` importe (M10/M13), retirar el guard y los `skipIf` dejando el import estricto; verificar los 2 tests DOC | M13/M15 |
| `tests/fakes/run_cli.py` | `PluginContext` de test y parches `com_proxy.CALL_TIMEOUT_SECONDS` / `mailboxes.get_drive_type` | Los tests de timeout de `tests/test_outlook.py` deben migrar a `OutlookBackend` + estas costuras | M15a |
| `tests/test_config.py`, `tests/test_config_cli.py`, `tests/test_init_wizard.py`, `tests/test_cli.py`, `tests/test_doctor.py`, `tests/test_multidriver.py`, `tests/test_group_count.py`, `tests/test_search*.py`, `tests/test_mailboxes_cli.py`, etc. | Fixtures `[scope]` sin prefijo; `declared_drivers(native=)`; `labels_available`/`E_ACCOUNT_LABELS_UNAVAILABLE`; `excluded`/`excluded_stores()`; `get_backend` | Migrar a `<driver>:` obligatorio, `excluded_reason`, avisos por sink y registro por entry points | M15a/M15b/M15e |
| `src/mailquery/plugins/api.py` | `RESERVED_DRIVER_NAMES` | Retirada final del alias cuando `config.py`/consumidores dejen de usarlo | M13/M15 |
| `docs/config.example.toml`, `docs/tests/*.md`, `docs/prd/15-configuracion.md` | Ejemplos y contrato sin prefijo / con driver nativo | Actualizar a `<driver>:<cuenta>` y al contrato nuevo (propuestas en `work/M09-proposals.md`) | M16 |

## 4. Deuda de wiring del sink de warnings (M10/M11/M13)

- M09 **no** construye ni cablea `PluginContext(emit_warning=...)` en `src/`; solo `tests/fakes/run_cli.py` (ayuda de test de los timeouts legados) crea un `PluginContext` con sink por defecto no-op para instanciar `OutlookBackend`.
- Al cablear en `config_cli.py`/`init_wizard.py` (M10), `search.py` (M11) y `cli.py` (M13): `emit_warning(code, detail)` añade `"<code>: <detail>"` (o `"<code>"` si `detail` está vacío) a la lista `warnings` de la operación, sanitizando el texto. `W_STORE_EXCLUDED` y `W_ACCOUNT_LABELS_UNAVAILABLE` llegan exclusivamente por ese sink.
- `resolve_scope` omite la cuenta con `excluded_reason` sin añadir entrada a `excluded`; no se debe fabricar un segundo `W_STORE_EXCLUDED` ni agruparlo como `(2)`: el plugin ya lo emite al clasificar el perfil (primera llamada a `accounts()`/`mailboxes()`), con detalle `<etiqueta> at <ruta> is excluded: <reason>` o `<etiqueta> is excluded: <reason>`.

## 5. Skips esperados y fallos abiertos

- `tests/test_packaging.py` (`Ran 38 tests`, `OK (skipped=3)`):
  - `test_pkg_01_02_...`: ejecuta sus aserciones sobre `pyproject.toml` y metadatos inyectados y omite la comparación con `importlib.metadata` porque los metadatos editables del worktree están desactualizados (`mailquery.backends.*`); el orquestador refresca `.venv` en el checkout principal tras integrar M09 y ejecuta `tests/test_packaging.py` allí.
  - `test_doc_17_03_no_six_command_wording` y `test_doc_28_01_search_help_documents_the_flag`: `mailquery.cli` no importa hasta que M10/M13 arreglen `config_cli.py`; el guard reanuda solos ambos tests cuando el import funciona (verified con un shim en proceso: `Ran 38 tests OK (skipped=1)`).
- Ningún fallo abierto dentro del ámbito de M09.
- Fuera del ámbito y por diseño (R-01/D-05): los módulos legados que importan backends retirados o usan el contrato antiguo (`tests/test_config.py`, `test_outlook.py`, `test_attachments.py`, `test_cli.py`, etc.) siguen fallando hasta M10–M15.

## 6. Siguiente comando

- Reproducir la puerta de M09 en `.worktrees/m09` (commit `7d243ad`):
  - `python3 scripts/run-test.py one tests/test_config_writer.py tests/test_config_reorg.py tests/test_packaging.py` → `Ran 72 tests`, `OK (skipped=3)`
  - `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m09-cov.log --include="src/mailquery/config_writer.py" -- tests/test_config_writer.py tests/test_config_reorg.py` → 96.6 %
  - `python3 scripts/run-test.py one tests/test_cli_style.py` → `Ran 8 tests`, `OK`
  - `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-3 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`
- Tras integrar M09: refrescar el editable en el checkout principal (solo orquestador) y ejecutar `python3 scripts/run-test.py one tests/test_packaging.py` para confirmar `importlib.metadata` (PKG-01.02 sin el skip de worktree).
