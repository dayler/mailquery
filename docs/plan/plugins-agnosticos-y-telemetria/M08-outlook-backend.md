# M08 — `OutlookBackend`, retirada de legados y tests de `outlook`

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 5 / 2. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-2`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m08`, creada desde la punta de la rama de lote.
- **Commit base:** `a3179ea` (punta de `feature/plugins-agnosticos-y-telemetria-batch-2`). **Línea base de suite:** solo grupo acotado: `tests/test_outlook_plugin.py` es nuevo; los 6 módulos de M07 pasaron `py_compile` y `verify-milestone.py` (ver `evidencia/M07.md`).
- **Depende de:** M07 (módulos base de `mailquery_plugins.outlook`). **Usado por:** M09.
- **ACs:** AC-180 (`OutlookBackend` independiente en `src/mailquery_plugins/outlook/`, frontera de imports estricta), AC-187 (`W_STORE_EXCLUDED` y `W_BODY_NOT_LOCAL` vía `emit_warning`/`BodyRow.warnings`).

## Objetivo

Implementar `src/mailquery_plugins/outlook/backend.py` (≤ 800 líneas) y `__init__.py` sobre los módulos de M07 y `mailquery.plugins`, eliminar los archivos legados `outlook.py` y `outlook_com.py` y añadir los nuevos tests en `tests/test_outlook_plugin.py` (`tests/test_outlook.py` legado se migra en M15a).

## Alcance

- Crear `src/mailquery_plugins/outlook/__init__.py` (reexporta `OutlookBackend`) y `src/mailquery_plugins/outlook/backend.py` (≤ 800 líneas):
  - `@classmethod check_compatibility(cls) -> None`: valida Windows + `pywin32`, lanzando `PluginError(Reason.OS_INCOMPATIBLE, plugin_code="E_OUTLOOK_UNSUPPORTED_OS", ...)` o `PluginError(Reason.DEPENDENCY_MISSING, plugin_code="E_OUTLOOK_PYWIN32_MISSING", ...)`.
  - `Capabilities(network=False, readonly="structural", body_local=True, attachments="local", native_order="text", execution="direct")`.
  - Delegar operaciones en `com_proxy`, `com_client`, `mailboxes`, `messages`, `body`, `attachments` de M07.
- Eliminar `src/mailquery/backends/outlook.py` y `src/mailquery/backends/outlook_com.py`.
- Crear `tests/test_outlook_plugin.py` (≤ 1.050 líneas): `check_compatibility()` (no-Windows y sin `pywin32`), `Capabilities.execution == "direct"`, `W_STORE_EXCLUDED` vía `emit_warning`, `AccountRow.excluded_reason`, `Reason.CLIENT_NOT_RUNNING` con `plugin_code="E_OUTLOOK_COM_UNAVAILABLE"` y `PluginContext.abort_on_timeout()`. (`tests/test_outlook.py` legado, que invoca `cli.main`, se migra en M15a tras M13.)

## Fuera de alcance

- `apple_mail` (M06, corre en paralelo en oleada 5) y `pyproject.toml` (M09).

## Ámbito de escritura

- `src/mailquery_plugins/outlook/__init__.py` (nuevo)
- `src/mailquery_plugins/outlook/backend.py` (nuevo)
- Eliminación de: `src/mailquery/backends/outlook.py`, `src/mailquery/backends/outlook_com.py`
- `tests/test_outlook_plugin.py` (nuevo, ≤ 1.050 líneas)
- `docs/plan/plugins-agnosticos-y-telemetria/M08-outlook-backend.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M08.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M08-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M08-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-113` (líneas 79–91), `RF-116` (líneas 122–146), `RF-118` (líneas 160–179).
- `AC-180`, `AC-187` (líneas 334–349).

## Puntos de entrada en código

En `3b5b5f2`:

- `src/mailquery/backends/outlook.py` (se elimina), `src/mailquery/backends/outlook_com.py` (se elimina).

## Refactors previos

Ninguno (`backend.py` delega en los 6 módulos de M07).

## Decisiones aplicables

- **D-02, D-03, D-04, D-05:** nuevos tests en `tests/test_outlook_plugin.py` (no crecer `test_outlook.py`, 7.769 líneas); cobertura acotada `-- <tests>`.

## Fases

**Tabla: Fases de M08**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Crear `outlook/{__init__,backend}.py` y eliminar `outlook.py`/`outlook_com.py` legados | ✅ |
| 2 | Crear `tests/test_outlook_plugin.py` | ✅ |
| 3 | Tests, cobertura, verificación de límites y evidencia | ✅ (cobertura diferida a M09) |

## Pruebas

- Crear `tests/test_outlook_plugin.py`.
- Grupo asignado: `UT-PL-10`, encabezado ``#### UT-PL-10 — `OutlookBackend` como plugin`` en `docs/tests/plugins.md`; casos `[pendiente]` `.01` `check_compatibility()` en no-Windows, `.02` `check_compatibility()` sin `pywin32`, `.03` `Capabilities.execution == "direct"`, `.04` `W_STORE_EXCLUDED` vía `PluginContext.emit_warning`, `.05` `AccountRow.excluded_reason`, `.06` `Reason.CLIENT_NOT_RUNNING` con `plugin_code="E_OUTLOOK_COM_UNAVAILABLE"` y `.07` `PluginContext.abort_on_timeout()`. Métodos `test_ut_pl_10_<caso>_<descripción>`.
- Siguientes IDs libres del prefijo `UT-PL`: `UT-PL-11` (`UT-PL-09` es de M06 en esta oleada).
- Comando: `python3 scripts/run-test.py one tests/test_outlook_plugin.py`

## Documentación

Ninguna (M16 actualiza documentos consumidores).

## Actualizaciones de especificación

Proponer en `work/M08-proposals.md`: avance de `RC-11`, `RC-12`, `RC-25`, `RC-30`.

## Puertas

- `python3 scripts/run-test.py one tests/test_outlook_plugin.py`
- *(La cobertura sobre `src/mailquery_plugins/` se mide desde M09 tras añadir `src/mailquery_plugins` a `[tool.coverage.run].source` en `pyproject.toml`.)*
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-2 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de que los legados fueron eliminados y todos los archivos en `src/mailquery_plugins/outlook/` son ≤ 800 líneas.

## Definición de Hecho

- `OutlookBackend` completo, independiente y ≤ 800 líneas.
- Archivos legados eliminados de `src/mailquery/backends/`.
- `test_outlook_plugin.py` en verde y verificación de cierre en verde.

## Registro de progreso

**Tabla: Registro de progreso de M08**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–3 | `OutlookBackend` y `__init__.py` creados; legados eliminados; `tests/test_outlook_plugin.py` 7/7 OK; `verify-milestone.py` PASS; sin cobertura (diferida a M09); ver `evidencia/M08.md` |
