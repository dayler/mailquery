# M02 — Superficie ampliada `mailquery.plugins` y protocolo `backends/base.py`

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 2 / 1. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-1`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m02`, creada desde la punta de la rama de lote.
- **Commit base:** 167be65709403d1fa18aa9438664d205de67fb31. **Línea base de suite:** "Ran 2333 tests, OK (skipped=9)".
- **Depende de:** M01 (errores planos, `E_CLIENT_NOT_RUNNING`/`E_CLIENT_BUSY` y validación `W_*`). **Usado por:** M04, M05, M06, M07, M08, M11, M13.
- **ACs:** AC-181 (contrato `PluginContext`, `load_headers`, `body_html`, `excluded_reason`, `Capabilities.execution`), AC-186 (`Reason` + `plugin_code`), AC-187 (`emit_warning`).

## Objetivo

Ampliar `plugin_api = 1` en `mailquery.plugins` y limpiar `backends/base.py` para ofrecer a cualquier plugin paridad total sin privilegios por nombre, dividiendo `plugins/api.py` (876 líneas) en `api.py` + `runtime.py` para cumplir ≤ 800 líneas.

## Alcance

- Actualizar `src/mailquery/backends/base.py`:
  - `BodySource`: reemplazar `emlx_path` por `location: str | None`.
  - `MessageRow`: reemplazar `global_message_id` por `dedupe_key: str | int | None` y eliminar `message_class`.
  - `AccountRow`: eliminar `store_index`, `labelled` y `excluded`; añadir `excluded_reason: NotRequired[str | None]`.
  - `BodyRow`: añadir `body_html: NotRequired[str | None]` y conservar `reply_evidence: NotRequired[bool]`.
  - `MailBackend`: añadir `@classmethod def check_compatibility(cls) -> None` (por defecto no-op) y `load_headers(self, row) -> HeaderRow | None` opcional; eliminar `labels_available`, `excluded_stores()`, `parse_uid()` y `LegacyUid`. Conservar un alias temporal mínimo `ExcludedStoreError` (D-06) hasta que M13 actualice `cli.py` y lo elimine.
- Refactorizar `src/mailquery/plugins/api.py` extrayendo `call_driver`, `wrap_driver`, `AttachmentStreamGuard` y mapeo de errores a `src/mailquery/plugins/runtime.py` (ambos ≤ 800 líneas):
  - Eliminar `RESERVED_DRIVER_NAMES` y toda rama nominal (`apple_mail`/`outlook`).
  - Añadir a `Reason`: `OS_INCOMPATIBLE`, `CLIENT_NOT_RUNNING`, `CLIENT_UNSUPPORTED`, `DEPENDENCY_MISSING`, `STORE_NOT_FOUND`, `SCHEMA_UNSUPPORTED` con su mapeo cerrado (`E_PLUGIN_INCOMPATIBLE`, `E_CLIENT_NOT_RUNNING` exit 6, `E_CLIENT_UNSUPPORTED`, `E_DEPENDENCY_MISSING`, `E_STORE_NOT_FOUND`, `E_SCHEMA_UNSUPPORTED`) y `Reason.BUSY` → `E_CLIENT_BUSY` (exit 5).
  - Añadir `plugin_code: str | None = None` a `PluginError` (validado contra `[A-Z0-9_]{1,64}`; descartado si inválido) y propagarlo en el error mapeado.
  - Añadir `execution: NotRequired[Literal["worker_thread", "direct"]]` (default `"worker_thread"`) a `Capabilities`; usar `execution` en `runtime.py` para decidir hilo aparte vs ejecución directa.
  - Ampliar `PluginContext` con `driver: str`, `home: Path`, `tmp_dir: Path`, `short_id: Callable[[str], str]`, `native_ids: PluginNativeIds | None`, `emit_warning: Callable[[str, str], None]`, `log_event: Callable[..., None]` y `abort_on_timeout: Callable[[float, str], NoReturn]`.
- Actualizar `src/mailquery/plugins/__init__.py` para reexportar la superficie pública completa (incluyendo `MailBackend`, tipos de fila, `Uid`, `MessageNotFound`, `Capabilities`, `DriverMetadata`, `PluginContext`, `PluginError`, `Reason`, `short_id`, `SHORT_ID_ALPHABET`).
- Actualizar `tests/fakes/*.py` si sus fakes implementan `MailBackend` legado.

## Fuera de alcance

- `BackendRegistry` (M04), extracción de `apple_mail`/`outlook` (M05–M08), `search.py` (M11).

## Ámbito de escritura

- `src/mailquery/backends/base.py`
- `src/mailquery/plugins/__init__.py`
- `src/mailquery/plugins/api.py`
- `src/mailquery/plugins/runtime.py` (nuevo)
- `tests/test_plugins_v1.py` (nuevo, ≤ 1.050 líneas)
- `tests/fakes/*.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M02-plugins-api-base.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M02.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M02-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M02-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-116` (líneas 122–146) y `RF-118` (líneas 160–179).
- `ADR-59`, `ADR-60` (líneas 194–209).
- `AC-181`, `AC-186`, `AC-187` (líneas 336–349).

## Puntos de entrada en código

En `3b5b5f2` (buscar por nombre):

- `src/mailquery/backends/base.py`: `AccountRow`, `MessageRow`, `BodySource`, `BodyRow`, `MailBackend`.
- `src/mailquery/plugins/__init__.py`.
- `src/mailquery/plugins/api.py`: `RESERVED_DRIVER_NAMES`, `Reason`, `Capabilities`, `PluginContext`, `PluginError`.

## Refactors previos

- **Compensatorio (D-03):** extraer `call_driver`, `wrap_driver`, `AttachmentStreamGuard` y `map_plugin_error` de `src/mailquery/plugins/api.py` (876 líneas) a `src/mailquery/plugins/runtime.py`, preservando reexportaciones tanto en `mailquery.plugins` como en `mailquery.plugins.api` (requerido por `tests/test_native_ids.py`).

## Decisiones aplicables

- **D-03, D-04, D-05, D-06:** nuevos tests van en `tests/test_plugins_v1.py` (`test_plugins.py` legado se migra en M15a tras M13); shim temporal `ExcludedStoreError` hasta M13.

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Limpiar `backends/base.py` | ✅ |
| 2 | Dividir `plugins/api.py` + `plugins/runtime.py` y ampliar `Reason`, `PluginError`, `Capabilities`, `PluginContext` | ✅ |
| 3 | Reexportar superficie completa en `plugins/__init__.py` y adaptar `tests/fakes/` | ✅ |
| 4 | Tests (`UT-PL-07`, `UT-ERR-05` en `test_plugins_v1.py`), evidencia y cierre | ✅ |

## Pruebas

- Nuevos grupos en `tests/test_plugins_v1.py`:
  - `UT-PL-07`: reexportaciones de `mailquery.plugins`, `PluginContext` completo (`short_id`, `native_ids`, `emit_warning`, `log_event`, `abort_on_timeout`), `check_compatibility()` y `Capabilities.execution` (`"worker_thread"` vs `"direct"`).
  - `UT-ERR-05`: 6 nuevas razones de `Reason`, `PluginError.plugin_code` válido e inválido, mapeo `BUSY` → `E_CLIENT_BUSY` y `CLIENT_NOT_RUNNING` → `E_CLIENT_NOT_RUNNING`.
- Comando: `python3 scripts/run-test.py one tests/test_plugins_v1.py`

## Documentación

Ninguna (M16 actualiza `docs/INTERFACES.md`).

## Actualizaciones de especificación

Proponer en `work/M02-proposals.md`: avance de `RC-06`, `RC-09`, `RC-13`, `RC-20` y alta de `UT-PL-07` / `UT-ERR-05` en `docs/tests/plugins.md`, `plugin-runtime.md` y `acceptance-matrix.md`.

## Puertas

- `python3 scripts/run-test.py one tests/test_plugins_v1.py`
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m02-cov.log --include="src/mailquery/backends/base.py,src/mailquery/plugins/*.py" -- tests/test_plugins_v1.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-1 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de que `plugins/api.py` y `plugins/runtime.py` quedan ≤ 800 líneas y `test_plugins.py` no creció.

## Definición de Hecho

- `mailquery.plugins` exporta la superficie completa de RF-118 sin `RESERVED_DRIVER_NAMES`.
- `backends/base.py` libre de campos/métodos específicos de cliente.
- `test_plugins_v1.py` en verde y verificación de límites en verde.

## Registro de progreso

**Tabla: Registro de progreso de M02**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–4 | `base.py` limpio, división `api.py`/`runtime.py`, superficie completa, `UT-PL-07` y `UT-ERR-05`; puertas en verde en `5293323` (evidencia en commit posterior). `RESERVED_DRIVER_NAMES` queda como alias de compatibilidad fuera de `__all__` hasta M05–M13; `ExcludedStoreError` se mantiene como shim hasta M13. |
