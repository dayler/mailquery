# M06 — `AppleMailBackend`, retirada de legados y tests de `apple_mail`

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 5 / 2. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-2`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m06`, creada desde la punta de la rama de lote.
- **Commit base:** `a3179ea` (punta de `feature/plugins-agnosticos-y-telemetria-batch-2`). **Línea base de suite:** solo grupos acotados: `tests/test_store.py`, `tests/test_emlx.py` y `tests/test_accounts.py` migrados y en verde por M05 (121 tests OK); `tests/test_apple_mail_plugin.py` es nuevo. La suite completa no se ejecuta: sus fallos transitorios R-01/D-05 (`mailquery.config` ImportError, CLI legado roto, built-ins no descubribles hasta entry points de M09) son por diseño y quedan fuera de M06.
- **Depende de:** M05 (módulos `store`, `emlx`, `accounts` de `mailquery_plugins.apple_mail`). **Usado por:** M09.
- **ACs:** AC-180 (`AppleMailBackend` independiente en `src/mailquery_plugins/apple_mail/`, frontera de imports estricta), AC-187 (`W_ACCOUNT_LABELS_UNAVAILABLE` vía `PluginContext.emit_warning` y `W_EMLX_*` por `BodyRow.warnings`).

## Objetivo

Implementar `src/mailquery_plugins/apple_mail/backend.py` (≤ 800 líneas) y `__init__.py` consumiendo exclusivamente `mailquery.plugins`, eliminar los 4 archivos legados de Apple Mail de `src/mailquery/`, actualizar `tests/mocks/__init__.py` y añadir los nuevos tests en `tests/test_apple_mail_plugin.py`.

## Alcance

- Crear `src/mailquery_plugins/apple_mail/__init__.py` (reexporta `AppleMailBackend`) y `src/mailquery_plugins/apple_mail/backend.py` (≤ 800 líneas, solo `mailquery.plugins` + stdlib + módulos hermanos):
  - `@classmethod check_compatibility(cls) -> None`: valida macOS o lanza `PluginError(Reason.OS_INCOMPATIBLE, plugin_code="E_APPLE_MAIL_UNSUPPORTED_OS", ...)`.
  - `Capabilities(network=False, readonly="structural", body_local=True, attachments="local", native_order="numeric", execution="worker_thread")`.
  - `BodySource.location`, `MessageRow.dedupe_key`, `BodyRow.body_html` + `reply_evidence`, `load_headers()`, `PluginContext.emit_warning("W_ACCOUNT_LABELS_UNAVAILABLE", ...)` (retirando `labels_available` y `E_ACCOUNT_LABELS_UNAVAILABLE`), `PluginError` con `plugin_code` para `Reason.BUSY`, `Reason.STORE_NOT_FOUND`, `Reason.SCHEMA_UNSUPPORTED`, `Reason.PERMISSION`.
- Eliminar los 4 archivos legados de `src/mailquery/`: `backends/apple_mail.py`, `store.py`, `emlx.py`, `accounts.py`.
- Actualizar `tests/mocks/__init__.py` (import de `REQUIRED_COLUMNS` desde `mailquery_plugins.apple_mail.store` y parcheo de `mailquery_plugins.apple_mail.accounts`).
- Crear `tests/test_apple_mail_plugin.py` (≤ 1.050 líneas): `check_compatibility()` en no-macOS, `W_ACCOUNT_LABELS_UNAVAILABLE` vía `emit_warning`, `BodySource.location`, `dedupe_key`, `PluginError(plugin_code=...)`. (`tests/test_body_sources.py` legado se migra en M15a.)

## Fuera de alcance

- Parche de `mailquery.cli` en `tests/mocks/__init__.py` (se limpia en M13 cuando `cli.py` retira `accounts_db`).
- Plugin `outlook` (M08, corre en paralelo en oleada 5) y `pyproject.toml` (M09).

## Ámbito de escritura

- `src/mailquery_plugins/apple_mail/__init__.py` (nuevo)
- `src/mailquery_plugins/apple_mail/backend.py` (nuevo)
- Eliminación de: `src/mailquery/backends/apple_mail.py`, `src/mailquery/store.py`, `src/mailquery/emlx.py`, `src/mailquery/accounts.py`
- `tests/test_apple_mail_plugin.py` (nuevo)
- `tests/mocks/__init__.py`
- `tests/test_store.py` (solo la clase `PluginImportBoundaryTests`; ampliación de ámbito autorizada por el orquestador para corregir el test de frontera de AC-180)
- `docs/plan/plugins-agnosticos-y-telemetria/M06-apple-mail-backend.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M06.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M06-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M06-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-113` (líneas 79–91), `RF-116` (líneas 122–146), `RF-118` (líneas 160–179).
- `AC-180`, `AC-187` (líneas 334–349).

## Puntos de entrada en código

En `3b5b5f2`:

- `src/mailquery/backends/apple_mail.py` (1.026 líneas, origen del portado y se elimina).
- `tests/mocks/__init__.py` (import de `store` y parcheo de `accounts`).

## Refactors previos

Ninguno (mantener `backend.py` ≤ 800 líneas delegando en los módulos de M05).

## Decisiones aplicables

- **D-02, D-04, D-05:** conmutación atómica y borrado de archivos legados de Apple Mail; cobertura acotada `-- <tests>`.
- **Ampliación de ámbito autorizada (orquestador):** `tests/test_store.py` solo en `PluginImportBoundaryTests`. AC-180 y RF-113 limitan la frontera a «ningún módulo de `mailquery_plugins` importa módulos de `mailquery` fuera de `mailquery.plugins`»; no prohíben dependencias opcionales de terceros. El test marcaba los imports perezosos de pywin32 de `outlook/com_client.py`; se admiten `win32com`, `pythoncom` y `pywintypes` como raíces opcionales, se conserva intacta la comprobación de `mailquery`, y se corrigieron docstring y nombre del método (`test_plugin_modules_import_only_public_plugin_api`). `test_store.py` pasa de 835 a 843 líneas (≤1.050).

## Fases

**Tabla: Fases de M06**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Crear `apple_mail/{__init__,backend}.py` sobre `mailquery.plugins` y módulos de M05 | ✅ |
| 2 | Eliminar los 4 archivos legados de `src/mailquery/` | ✅ |
| 3 | Actualizar `tests/mocks/__init__.py` y crear `tests/test_apple_mail_plugin.py` | ✅ |
| 4 | Tests, cobertura, verificación de límites y evidencia | ✅ |

## Pruebas

- Crear `tests/test_apple_mail_plugin.py`.
- Grupo asignado: `UT-PL-09`, encabezado ``#### UT-PL-09 — `AppleMailBackend` como plugin`` en `docs/tests/plugins.md`; casos `[pendiente]` `.01` `check_compatibility()` en no-macOS, `.02` `W_ACCOUNT_LABELS_UNAVAILABLE` vía `PluginContext.emit_warning`, `.03` `BodySource.location`, `.04` `MessageRow.dedupe_key` y `.05` `PluginError` con `plugin_code` (`BUSY`, `STORE_NOT_FOUND`, `SCHEMA_UNSUPPORTED`, `PERMISSION`). Métodos `test_ut_pl_09_<caso>_<descripción>`.
- Siguientes IDs libres del prefijo `UT-PL`: `UT-PL-11` (`UT-PL-10` es de M08 en esta oleada).
- Comando: `python3 scripts/run-test.py one tests/test_apple_mail_plugin.py tests/test_store.py tests/test_emlx.py tests/test_accounts.py`

## Documentación

Ninguna (M16 actualiza documentos consumidores).

## Actualizaciones de especificación

Proponer en `work/M06-proposals.md`: avance de `RC-11`, `RC-12`, `RC-25`.

## Puertas

- `python3 scripts/run-test.py one tests/test_apple_mail_plugin.py tests/test_store.py tests/test_emlx.py tests/test_accounts.py`
- *(La cobertura sobre `src/mailquery_plugins/` se mide desde M09 tras añadir `src/mailquery_plugins` a `[tool.coverage.run].source` en `pyproject.toml`.)*
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-2 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de eliminación de los 4 archivos legados y frontera de imports estricta en `src/mailquery_plugins/apple_mail/`.

## Definición de Hecho

- `AppleMailBackend` completo, independiente y ≤ 800 líneas.
- Archivos legados eliminados de `src/mailquery/`.
- Tests del ámbito en verde y verificación de cierre en verde.

## Registro de progreso

**Tabla: Registro de progreso de M06**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–4 | `apple_mail/{__init__,backend}.py` creados (795 líneas) y 4 legados eliminados; `tests/mocks` y `tests/test_apple_mail_plugin.py` (27 tests) en su sitio; `verify-milestone.py` PASS; cobertura diferida a M09. Ampliación de ámbito autorizada: corregido `PluginImportBoundaryTests` en `tests/test_store.py` (frontera AC-180 solo de `mailquery`; dependencias opcionales pywin32 admitidas); puerta de tests 148/148 OK. |
