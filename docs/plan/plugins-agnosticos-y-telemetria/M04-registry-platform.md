# M04 — Registro dinámico de entry points y migración a `_platform.py`

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 3 / 1. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-1`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m04`, creada desde la punta de la rama de lote.
- **Commit base:** `5c3617c89c8ccc00a96b724f8939f1ea8c20ca2a`. **Línea base de suite:** "Ran 2333 tests, OK (skipped=9)".
- **Depende de:** M02 (`mailquery.plugins` y `check_compatibility()`). **Usado por:** M05, M06, M07, M08, M09, M11, M13.
- **ACs:** AC-182 (descubrimiento por entry points y `check_compatibility()`), AC-188 (`--version` sin filtro por SO), AC-189 (carga diferida estricta).

## Objetivo

Eliminar toda noción de driver interno o filtro por SO en `backends/registry.py`, invocar `cls.check_compatibility()` antes de instanciar cada plugin, reducir `backends/__init__.py` a un shim temporal mínimo (D-06, eliminado en M13) y migrar `attachments/paths.py` y `cli_style.py` a `_platform.py`.

## Alcance

- Actualizar `src/mailquery/backends/registry.py`:
  - Eliminar `INTERNAL_TARGETS`, `INTERNAL_CAPABILITIES`, `_internal_available`, `self.platform`, `RawDriver.internal` y toda comprobación contra `RESERVED_DRIVER_NAMES`.
  - Descubrir drivers exclusivamente por entry points `mailquery.backends` (`importlib.metadata.entry_points(group=ENTRY_POINT_GROUP)`), sin respaldo estático especial.
  - Listar todos los drivers descubiertos en orden alfabético por metadata sin importarlos ni filtrarlos por SO (para `--version`).
  - Al cargar un driver solicitado: si no existe entry point, lanzar `E_DRIVER_UNKNOWN` (exit 2); si existe, importar el símbolo, validar `plugin_api` y `capabilities` (incluyendo `execution`), invocar `cls.check_compatibility()` antes de instanciar `cls(context)` y propagar errores estructurados (`code`, `plugin_code`, `message`, `hint`) para degradación parcial o fallo total.
- Reducir `src/mailquery/backends/__init__.py` a un shim temporal mínimo (D-06) que solo conserva stubs de compatibilidad para imports legados de `cli.py`/`config_cli.py`/`init_wizard.py` hasta que M13 lo elimine definitivamente; `registry.py` nunca importa `backends/__init__.py`.
- Reemplazar consultas directas a `sys.platform` en `src/mailquery/attachments/paths.py` y `src/mailquery/cli_style.py` por funciones de `mailquery._platform`.

## Fuera de alcance

- Extracción de `apple_mail` y `outlook` a `src/mailquery_plugins/` (M05–M08).
- Actualización de `pyproject.toml` (M09).

## Ámbito de escritura

- `src/mailquery/backends/registry.py`
- `src/mailquery/backends/__init__.py` (shim temporal hasta M13)
- `src/mailquery/attachments/paths.py`
- `src/mailquery/cli_style.py`
- `tests/test_registry_dynamic.py` (nuevo, ≤ 1.050 líneas)
- `tests/test_cli_style.py` (actualizar parches de `sys.platform` hacia `mailquery._platform`)
- `docs/plan/plugins-agnosticos-y-telemetria/M04-registry-platform.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M04.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M04-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M04-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-112` (líneas 65–78), `RF-114` (líneas 92–107), `RF-117` (líneas 147–159).
- `### Elementos que se eliminan` (líneas 314–324).
- `AC-182`, `AC-188`, `AC-189` (líneas 338–353).

## Puntos de entrada en código

En `3b5b5f2` (buscar por nombre):

- `src/mailquery/backends/registry.py`: `INTERNAL_TARGETS`, `INTERNAL_CAPABILITIES`, `_internal_available`, `BackendRegistry`.
- `src/mailquery/backends/__init__.py` (se reduce a shim temporal mínimo hasta M13).
- `src/mailquery/attachments/paths.py` y `src/mailquery/cli_style.py` (usos de `sys.platform`).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03, D-04, D-05, D-06:** nuevos tests unitarios en `tests/test_registry_dynamic.py` (`test_backends.py` y `test_plugins.py` legados se migran en M15a); shim temporal en `backends/__init__.py` hasta M13.

## Fases

**Tabla: Fases de M04**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Limpiar `registry.py` (solo entry points, `check_compatibility()`, sin filtro SO) | ✅ |
| 2 | Reducir `backends/__init__.py` a shim temporal mínimo (D-06) y migrar `attachments/paths.py` y `cli_style.py` a `_platform.py` | ✅ |
| 3 | Tests (`UT-PL-08` en `test_registry_dynamic.py` y actualización de `test_cli_style.py`), evidencia y cierre | ✅ |

## Pruebas

- Nuevo grupo `UT-PL-08` en `tests/test_registry_dynamic.py`: descubrimiento exclusivo por entry points, lista alfabética sin importar ni filtrar por SO, `E_DRIVER_UNKNOWN` en driver no instalado, invocación de `check_compatibility()` previa a `cls(context)` y propagación de `plugin_code` en `Reason.OS_INCOMPATIBLE`.
- Actualizar `tests/test_cli_style.py` (parches de plataforma vía `mailquery._platform`).
- Comando: `python3 scripts/run-test.py one tests/test_registry_dynamic.py tests/test_cli_style.py`

## Documentación

Ninguna (M16 actualiza documentos consumidores).

## Actualizaciones de especificación

Proponer en `work/M04-proposals.md`: avance de `RC-06`, `RC-24`, retirada de `UT-BE-01` (si corresponde) y alta de `UT-PL-08` en `docs/tests/plugins.md`, `state-backends.md`, `retired.md` y `acceptance-matrix.md`.

## Puertas

- `python3 scripts/run-test.py one tests/test_registry_dynamic.py tests/test_cli_style.py`
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m04-cov.log --include="src/mailquery/backends/registry.py,src/mailquery/attachments/paths.py,src/mailquery/cli_style.py" -- tests/test_registry_dynamic.py tests/test_cli_style.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-1 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero `sys.platform` en los módulos tocados y de que `registry.py` no importa `backends/__init__.py`.

## Definición de Hecho

- `registry.py` opera 100 % por entry points sin referencias a clientes ni SO.
- `backends/__init__.py` reducido a shim temporal mínimo (D-06); `paths.py` y `cli_style.py` usan `_platform.py`.
- Tests del ámbito en verde y límites cumplidos.

## Registro de progreso

**Tabla: Registro de progreso de M04**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–3 | `registry.py` opera solo por entry points, invoca `check_compatibility()` antes de `cls(context)` y propaga errores estructurados; shim mínimo en `backends/__init__.py`; `paths.py` y `cli_style.py` usan `_platform.py`; `tests/test_registry_dynamic.py` (50 tests, UT-PL-08) y `test_cli_style.py` actualizado (8 tests, 4 omitidos temporalmente mientras `config.py` siga roto por M03); evidencia y propuestas en commit posterior. Puertas en verde en `067afcc` (`one` 58 tests, 4 omitidos; `cov` 100.0 %; `verify-milestone.py` PASS). |
