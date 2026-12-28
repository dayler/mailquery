# M13 — CLI (`cli_doctor`, `cli`, `cli_help`), `doctor` y `--version` unificados

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 9 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m13`, creada desde la punta de la rama de lote.
- **Commit base:** `a24992c` (punta batch-4 con el brief M13 actualizado). **Línea base de suite:** no ejecutada en el arranque; R-01 (import de `mailquery.cli` roto en la base) quedó resuelto en este milestone y el gate es el acotado de sus dos módulos de test.
- **Depende de:** M10 (`config_cli`, `init_wizard`, `mailboxes_text`), M12 (`attachments/engine.py`, `search.py`, `search_plugins.py`). **Usado por:** M14a, M14b, M15a–M15e, M18.
- **ACs:** AC-179 (`event=start` sin `backend=` en `cli.py`), AC-181 (paridad de plugin externo en `doctor`), AC-183 (fallos agregados en `cli.py`), AC-184 (`doctor` unificado), AC-185 (`mailboxes --account` exigiendo `<driver>:`), AC-186 (sobre plano de errores en CLI), AC-188 (`--version` sin `backend` ni filtro SO), AC-189 (carga diferida estricta en todos los comandos).

## Objetivo

Unificar `cli.py` y `cli_help.py` sin backend nativo —extrayendo `doctor` a `src/mailquery/cli_doctor.py` (≤ 800 líneas) para reducir el tamaño de `cli.py`—, retirar los shims temporales de D-06, aplicar el sobre plano de errores en CLI y añadir los nuevos tests en `tests/test_cli_unified.py` y `tests/test_doctor.py` (la migración de `test_cli.py`, `test_logging.py` y `test_state.py` se ejecuta en M15e en oleada 10).

## Alcance

- Crear `src/mailquery/cli_doctor.py` (≤ 800 líneas) extrayendo `_run_doctor` y auxiliares de `cli.py`:
  - `checks[]` contiene únicamente los 6 chequeos comunes del núcleo (`python`, `home`, `driver`, `config`, `state`, `lock`).
  - `plugins[]` evalúa todos los plugins declarados en `config.toml` (incluidos `apple_mail` y `outlook`) de forma uniforme; cada plugin fallido/incompatible aparece con `ok: false` en `plugins[]` y emite `W_PLUGIN_UNAVAILABLE` en `warnings` (y en texto).
  - Sin `config.toml` o sin `[scope]`, `plugins` es `[]` sin abrir ningún plugin.
  - Reemplazar la comprobación `windows = sys.platform == "win32"` (de `cli.py:2632`) por una primitiva de `mailquery._platform` (cero `sys.platform` directo en `cli_doctor.py`).
- Actualizar `src/mailquery/cli.py` (sin crecer sobre 3.269 líneas):
  - Eliminar `mail_root`, `accounts_db`, `_platform_override`, el campo `("backend", ...)` en `event=start` (`cli.py:1597–1606`) y toda referencia a `apple_mail`/`outlook`/`native_driver`.
  - `--version`: `mailquery <versión> (Python <x.y.z>; <plataforma>; drivers: <driver> <versión>, ...)` sin `backend` y listando alfabéticamente todos los entry points sin importarlos ni filtrarlos por SO (único uso informativo de plataforma fuera de `_platform.py` e `init_wizard.py`).
  - `mailboxes --account`: exigir `<driver>:` (`E_USAGE` si falta).
  - `_report_error()`: emitir el sobre plano (`ok`, `command`, `code`, `errors`, `hint`) para 1 o N fallos y devolver la cadena serializada.
  - Construir `PluginContext` completo (`driver`, `home`, `tmp_dir`, `short_id`, `native_ids`, `emit_warning`, `log_event`, `abort_on_timeout`).
- Actualizar `src/mailquery/cli_help.py` (234 l.): sus «backend» son frases neutras (L207/L231) y los ejemplos L113–115 ya llevan prefijo `apple_mail:` (generalizar a `<driver>:`); NO contiene `--version` ni `uid` legado. El texto de `<uid>` legado está en `cli.py:668–669` y `tests/help_expectations.py:8` (actualizar ahí).
- Retirar los dos shims temporales de D-06: eliminar `ExcludedStoreError` de `src/mailquery/backends/base.py` y eliminar `src/mailquery/backends/__init__.py`.
- Limpiar el parche legado de `mailquery.cli.default_accounts_db_path` en `tests/mocks/__init__.py` y actualizar `tests/help_expectations.py`.
- Crear `tests/test_cli_unified.py` (≤ 1.050 líneas, `UT-CLI-28`) y actualizar `tests/test_doctor.py` (`UT-DR-11`, ≤ 1.050 líneas).

## Fuera de alcance

- `mcp_server.py` y tests de MCP/integración/humo (M14a–M14b, oleada 10).
- Migración de `tests/test_cli.py`, `tests/test_logging.py` (incluyendo `UT-LOG-03`) y `tests/test_state.py` (M15e, oleada 10) y del resto de tests CLI legados (M15a–M15d, oleada 10).
- `__version__ = "3.0.0a9"`, test AST y documentos consumidores (M16).
- Telemetría (`record_query`, M18).

## Ámbito de escritura

- `src/mailquery/cli_doctor.py` (nuevo, ≤ 800 líneas)
- `src/mailquery/cli.py` (sin crecer)
- `src/mailquery/cli_help.py`
- `src/mailquery/backends/base.py` (retira shim `ExcludedStoreError`)
- Eliminación de `src/mailquery/backends/__init__.py`
- `tests/test_cli_unified.py` (nuevo, ≤ 1.050 líneas)
- `tests/test_doctor.py`
- `tests/mocks/__init__.py`
- `tests/help_expectations.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M13-cli-doctor-version.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M13.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M13-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M13-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-112` (líneas 65–78), `RF-114` (líneas 92–107), `RF-116` (líneas 122–146), `RF-117` (líneas 147–159).
- `AC-183`, `AC-184`, `AC-186`, `AC-188`, `AC-189` (líneas 340–353).

## Puntos de entrada en código

En la punta del lote 4 (reubicados por explorer-b4; buscar por nombre si derivan):

- `src/mailquery/cli.py`: `main` L703, `_main` L729, `_version_line` L274–295 (emite `backend`; llama `BackendRegistry().versions(platform=...)` L289), `build_parser` L309 (`<uid>` legado L668–669), `_native_driver_name` L879, `_platform_override` L1311–1313, `_make_backend` L1316, `_open_drivers` L1384, `_run_mcp` L1459, `_run_command` L1498 (`event=start` L1597–1606, campo `backend` L1602), `_run_attachment` L1974 (llamadas obsoletas L1999–2013), `_run_doctor` L2225 (bloque doctor L2225–3117), `_doctor_totals` L2374, `_report_error` L3118 (`_log_error` L3133). Auxiliares doctor: `_collect_doctor_checks` L2607 (`windows = sys.platform == "win32"` L2632), `_collect_plugin_sections` L2739, `_plugin_checks` L2768, `_record_driver_check` L2959, `_record_config_check` L3002.
- **Imports rotos (R-01) a reparar en M13:** `cli.py` L95–110 importa de `search` `_excluded_store_error` (L101) y `_store_excluded_warning` (L104), ya retirados de `search.py`; `_config_for_driver` (L100) se llama con 3 args (L1999/L2870) vs firma de 2 (`search.py:2448`); `_resolved_scope` (L102) con `native=` (L2001–2003) vs firma `(config, pool, *, with_mailboxes=True)` (`search.py:1402`); `versions(platform=...)` (L289) vs `versions()` sin `platform` (`registry.py:169–174`). Migrar a `search_plugins.open_for_uids(config, registry, drivers, *, command="show", home=None)` (L272), `open_for_command` (L254), `body_from_row` (L338); `PluginUnavailableError.to_payload(command)` es método (L80), no función de módulo. `cli.py:30–32` importa el shim `mailquery.backends` (`backend_class`, `get_backend`) y `ExcludedStoreError`/`MessageNotFound` de `backends.base`; retirar.
- `src/mailquery/_platform.py`: `is_windows()` L39–42 (sustituye `sys.platform == "win32"`).
- `src/mailquery/plugins/api.py` (318 l.): `PluginContext` L207–228 (todos los campos pedidos existen).
- Shims D-06: `ExcludedStoreError` en `backends/base.py:25–33` (docstring `find_message` L272 lo menciona); `backends/__init__.py` existe. Consumidores de `ExcludedStoreError`: `cli.py:31,2009` (retirar en M13); `tests/test_plugins_v1.py:23,310` y `tests/test_outlook.py:2640,2645` (legados, migran en M15a).
- `tests/test_doctor.py` (905 l.): importa en L27–28 `mailquery.backends.get_backend` y `mailquery.backends.apple_mail` (módulo inexistente hoy) → reparar al añadir `UT-DR-11`. `UT-DR-10` vive en `tests/test_outlook.py:1207–1289`, no aquí (mayor activo aquí: UT-DR-09). `tests/test_cli_unified.py` no existe (crear, `UT-CLI-28`).
- `tests/mocks/__init__.py`: target legado `mailquery.cli.default_accounts_db_path` en L91 (L90 es del plugin Apple Mail). `tests/help_expectations.py` (36 l.): texto legado L8, ejemplos L19–21; lo importa `tests/test_cli.py:65`.

## Refactors previos

- **Compensatorio (D-03):** extraer `_run_doctor` y auxiliares a `src/mailquery/cli_doctor.py` para reducir el conteo de líneas de `cli.py`.

## Decisiones aplicables

- **D-03, D-04, D-05:** nuevos tests de CLI en `tests/test_cli_unified.py`; `test_cli.py`, `test_logging.py` y `test_state.py` se migran en M15e; cobertura acotada `-- <tests>` sobre `cli_doctor.py`.

## Fases

**Tabla: Fases de M13**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Crear `cli_doctor.py` con `doctor` unificado y `W_PLUGIN_UNAVAILABLE` | ✅ |
| 2 | Actualizar `cli.py`, `cli_help.py`, retirar shims de D-06 y actualizar `tests/mocks/__init__.py` y `tests/help_expectations.py` | ✅ |
| 3 | Crear `tests/test_cli_unified.py` (`UT-CLI-28`) y actualizar `tests/test_doctor.py` (`UT-DR-11`), evidencia y cierre | ✅ |

## Pruebas

- `UT-DR-11` en `tests/test_doctor.py`: `checks[]` solo comunes, todos los plugins declarados en `plugins[]`, `W_PLUGIN_UNAVAILABLE` en fallo/incompatibilidad y `plugins: []` sin `[scope]`.
- `UT-CLI-28` en `tests/test_cli_unified.py`: sobre plano de error 1/N fallos en CLI, `--version` sin `backend` ni filtro SO, `mailboxes --account` exigiendo `<driver>:` y carga diferida estricta.
- Comando: `python3 scripts/run-test.py one tests/test_cli_unified.py tests/test_doctor.py`

## Documentación

Textos `--help` en `src/mailquery/cli_help.py` (el resto de documentos consumidores en M16).

## Actualizaciones de especificación

Proponer en `work/M13-proposals.md`: avance de `RC-05`, `RC-07`, `RC-18`, `RC-21`, `RC-22`, `RC-23`, `RC-24`, y alta de `UT-DR-11` / `UT-CLI-28` en `docs/tests/doctor.md`, `cli-config.md` y `acceptance-matrix.md`.

## Puertas

- `python3 scripts/run-test.py one tests/test_cli_unified.py tests/test_doctor.py`
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m13-cov.log --include="src/mailquery/cli_doctor.py" -- tests/test_cli_unified.py tests/test_doctor.py` *(la cobertura global de `cli.py` y `cli_help.py` se mide en M16 con la suite completa tras migrar los tests CLI legados en oleada 10).*
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de que `cli.py` no creció y `cli_doctor.py` ≤ 800 líneas.

## Definición de Hecho

- `doctor`, `--version`, `cli.py` y `cli_help.py` cumplen RF-112, RF-114, RF-116 y RF-117.
- Tests del ámbito y verificación de cierre en verde.

## Registro de progreso

**Tabla: Registro de progreso de M13**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–3 | `src/mailquery/cli_doctor.py` (nuevo, 780 líneas): `doctor` unificado solo con los 6 chequeos comunes en `checks[]` y todos los plugins declarados en `plugins[]` (sección `{driver, checks}` con `doctor_checks()`, `config` propio, `plugin` fallido y `W_PLUGIN_UNAVAILABLE`; sin `[scope]`, `plugins: []` sin abrir nada). `src/mailquery/cli.py` (1947 líneas, sin crecer desde 3269): CLI sobre `BackendRegistry`/`search_plugins`, `--version` agnóstico alfabético desde metadata sin importar ni filtrar por SO, `event=start command= drivers=` sin `backend=`, `--account` con `<driver>:` vía `mailboxes_text`, sobre plano de error para 1/N fallos, `show`/`attachment` con fallos agregados de drivers, `_report_error` con línea de plugin para `plugin_code`, carga diferida estricta. `cli_help.py` (234 líneas) con epílogo de `doctor` y ejemplos `<driver>:<native_id>`; retirados `ExcludedStoreError`, `src/mailquery/backends/__init__.py` y parche legado de `tests/mocks/__init__.py`; `tests/help_expectations.py` alineado byte a byte. `tests/test_cli_unified.py` (453 líneas, `UT-CLI-28.01–.15`) y `tests/test_doctor.py` reescrito (1036 líneas, `UT-DR-01–09`, `UT-DR-11.01–.06`, `DOC-12`). Puertas: gate 1 `Ran 50 tests in 1.199s` — `OK`; cobertura acotada de `cli_doctor.py` 85.6%; `verify-milestone.py` PASS (clean, 8 archivos Python comprobados); `attachment --help` coincide byte a byte con `help_expectations`. Propuestas en `work/M13-proposals.md`; evidencia en `evidencia/M13.md`. |
