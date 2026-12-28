# Handoff M10 — `config_cli`, `init_wizard` y `mailboxes_text` sin backend nativo

**Estado:** M10 completo en su ámbito y puerta de cierre en verde en `10daca4`: gate 1 `Ran 15 tests in 0.030s` — `OK`; cobertura acotada de `mailboxes_text.py` 90.5 %; `verify-milestone.py` `status: PASS`, árbol limpio; `tests/test_packaging.py` 38 tests `OK (skipped=1)` con los 2 DOC reanudados. Sin cambios fuera de los 8 archivos del brief. Pendientes de integración en M13/M15b/M16 documentados abajo.

## 1. Hecho

- `src/mailquery/config_cli.py`: import roto L36 y `get_backend` retirados; `run_config`/`_dispatch`/`_run_add` sin `mail_root`, `accounts_db` ni `backend`; `config add`/`remove` exigen `<driver>:` (`E_USAGE` exit 2, hint `<driver>:<cuenta>`, prefijo inválido/no instalado ⇒ `E_DRIVER_UNKNOWN`); `_open_driver` solo por `BackendRegistry` con `PluginContext(driver, native_ids, emit_warning=...)`; `_resolve_account` por contrato M09 y `opaque = driver not in RESERVED_DRIVER_NAMES`; `_native_driver`, `_platform_override`, `_bind`, `_BUILTIN_DRIVERS` retirados; avisos `"<code>: <detail>"` saneados e impresos antes del resultado; epílogos `config`/`add`/`remove` actualizados.
- `src/mailquery/init_wizard.py`: import roto y `get_backend` retirados; `run_init` sin `mail_root`, `accounts_db` ni `backend`; `--account` valida `<driver>:` al inicio (`E_USAGE` exit 2, hint `<driver>:<cuenta>`); plugins abiertos por `BackendRegistry` con sink; comprobaciones de entorno agregadas sobre plugins sanos (se conserva `sys.platform` solo para guías de permisos); `excluded_reason` omite la cuenta y el `W_STORE_EXCLUDED` del plugin se imprime una vez (sin bloque «Excluded stores» ni `_report_excluded_stores`); `_new_key` siempre `<driver>:<ref>`; `_verify` sobre plugins sanos; `_native_driver`, `_platform_override`, `_bind`, `_unique_instances` y caso muerto `E_OUTLOOK_NOT_RUNNING` retirados; epílogo/ayuda actualizados.
- `src/mailquery/mailboxes_text.py`: `_resolve_account` sin `labels_available`; `filter_mailboxes_payload` sin `native_name` y con prefijo obligatorio en `_split_account_ref` (`E_USAGE` exit 2, hint `<driver>:<cuenta>`); `render_mailboxes_text` sin bloque `excluded_stores`; epílogo con `--account` prefijado.
- `tests/test_config_cli_unit.py`: UT-CFG-12 (.01–.15), 519 líneas, `unittest`, sin `cli.main`.
- `evidencia/M10.md`, `work/M10-proposals.md` (avance RC-07/19/22 y alta UT-CFG-12), `M10-config-cli-init-mailboxes.md` (fases y registro).

## 2. Firmas y cambios para M13 (`cli.py` / `cli_help.py`)

**Tabla: Contrato entregado a M13**

| Punto | Antes | Ahora |
|---|---|---|
| `run_config` | `(args, home_path, *, mail_root, accounts_db, backend, registry, compact)` | `(args, home_path, *, registry, compact)` |
| `run_init` | `(args, home_path, *, mail_root, accounts_db, backend, registry, compact, stdin=None, stdout=None)` | `(args, home_path, *, registry, compact, stdin=None, stdout=None)` |
| `filter_mailboxes_payload` | `(payload, account_ref, *, opened, native_name, registry)` | `(payload, account_ref, *, opened, registry)`; `account_ref` exige `<driver>:` |
| `cli.py` llamadas | L844–847, L853–856, L1633–1635 | Actualizar las 3; retirar `native_name`; `mailboxes --account` ya falla con `E_USAGE` en `mailboxes_text` |
| `config_cli`/`init_wizard` | abrían driver nativo con `get_backend`/`backend` | Solo `BackendRegistry`; `config`/`init` no reciben ni abren backend inyectado |

## 3. Pendientes por archivo y milestone

**Tabla: Migraciones fuera del ámbito de M10**

| Archivo / documento | Punto | Cambio requerido | Milestone |
|---|---|---|---|
| `src/mailquery/cli.py` | L844–847, L853–856 (`run_config`/`run_init` con `mail_root`/`accounts_db`/`backend`), L1633–1635 (`filter_mailboxes_payload` con `native_name`) | Usar las firmas nuevas; construir/retirar el backend nativo según M13; retirar `native_name` | M13 |
| `src/mailquery/cli_help.py` | Ayuda de `mailboxes --account` y `attachment`, ejemplos/`Notes` raíz | Exigir `<driver>:` y retirar `uid` legado/backend nativo (los epílogos de `config`/`init`/`mailboxes` ya están en M10) | M13 |
| `tests/test_config_cli.py`, `tests/test_init_wizard.py`, `tests/test_mailboxes_cli.py` | Fixtures sin prefijo, `backend=`/`mail_root=`/`accounts_db=`, `excluded_stores()`, `backend.labels_available`, `native_name`, bloque «Excluded stores», `(native)` | Migrar a `[scope]` prefijado, `BackendRegistry(entry_points=...)`, `AccountRow.excluded_reason` + `emit_warning`, firmas nuevas y nueva salida de `init`/`config` | M15b |
| `tests/test_packaging.py` | Guard tolerante de `cli` y `skipIf` de DOC-17.03/DOC-28.01 | Ya no son necesarios (los 2 DOC corren; 38 tests OK, 1 skip de metadatos editables); retirar guard/`skipIf` | M13/M15 |
| `docs/tests/cli-config.md` y `docs/tests/acceptance-matrix.md` | Alta UT-CFG-12; avance de AC-185/AC-188 | Aplicar propuestas de `work/M10-proposals.md` | Orquestador/M16 |
| `docs/prd/12.05-3`, `12.07-2-ayuda.md`, `12-cli.md`, `15-configuracion.md` | Ejemplos con `excluded_stores`, ayuda y contrato sin prefijo | Aplicar avance RC-07/19/22 en M16 | M16 |
| `src/mailquery/search.py` | `W_STORE_EXCLUDED`/`W_ACCOUNT_LABELS_UNAVAILABLE` por sink, `resolve_scope` sin `native=` | M11 (paralelo; ámbitos disjuntos) | M11 |

## 4. Siguiente comando

```bash
python3 scripts/run-test.py one tests/test_config_cli_unit.py
```

Para el cierre consolidado, el mismo comando de verificación del brief (worktree limpio):

```bash
python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-3 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4
```

## 5. Fallos abiertos (esperados, R-01)

- **R-01 (integración `cli.py`):** hasta M13, `mailquery config add/remove`, `mailquery init` y `mailquery mailboxes --account` invocados por `cli.main` fallan por firmas retiradas (`mail_root`/`accounts_db`/`backend`/`native_name`). `tests/test_packaging.py` pasa (38 OK, 1 skip) y `mailquery.cli` importa.
- **R-01 (tests legados):** `tests/test_config_cli.py`, `tests/test_init_wizard.py` y `tests/test_mailboxes_cli.py` siguen rojos hasta su migración en M15b (tras M13), por el contrato anterior.
- **Cobertura:** `config_cli.py` e `init_wizard.py` no se miden en M10; `mailboxes_text.py` 90.5 %.
- **Sin bloqueo:** no hay contradicciones que impidan continuar; la interpretación de `metadata.get("internal")`/`RESERVED_DRIVER_NAMES` está en `evidencia/M10.md` §Implementación.
