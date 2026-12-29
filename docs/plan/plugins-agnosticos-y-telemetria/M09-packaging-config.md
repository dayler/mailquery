# M09 — Empaquetado y configuración con prefijo `<driver>:` obligatorio

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 6 / 3. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-3`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m09`, creada desde la punta de la rama de lote.
- **Commit base:** `75735c8` (punta de `feature/plugins-agnosticos-y-telemetria-batch-3`; brief de M09 en `3d63eec`). **Línea base de suite:** no ejecutada en M09 (grupos acotados; 4 `InitAndInstallViewTests` omitidos por D-08 hasta reanudar y regresiones transitorias R-01/D-05 en módulos que importan legados retirados, documentadas en el brief).
- **Depende de:** M03 (`uid.py` y `state.py`), M06 (`mailquery_plugins.apple_mail`), M08 (`mailquery_plugins.outlook`). **Usado por:** M10, M11, M17.
- **ACs:** AC-180 (entry points en `pyproject.toml` y cobertura de `src/mailquery_plugins`), AC-185 (`[scope."<driver>:<cuenta>"]` obligatorio sin inferencia por SO).

## Objetivo

Registrar `apple_mail` y `outlook` en `pyproject.toml` apuntando a `mailquery_plugins.*` (con cobertura incluida) y exigir siempre el prefijo `<driver>:` en `config_schema.py`, `config.py` y `config_writer.py`, retirando toda inferencia por SO y manejando `AccountRow.excluded_reason`.

## Alcance

- `pyproject.toml`:
  - Actualizar `[project.entry-points."mailquery.backends"]` a `apple_mail = "mailquery_plugins.apple_mail:AppleMailBackend"` y `outlook = "mailquery_plugins.outlook:OutlookBackend"`.
  - Incluir `"src/mailquery_plugins"` en `[tool.coverage.run].source` y confirmar empaquetado de `mailquery` y `mailquery_plugins` (el refresco editable `.venv/bin/python -m pip install --no-deps --no-build-isolation -e .` lo ejecuta el orquestador en el checkout principal tras integrar M09, nunca dentro del worktree temporal).
- Actualizar `tests/test_packaging.py` (`test_pkg_01_02`): validar los entry points en `pyproject.toml` directamente y omitir la comprobación contra metadatos editables desactualizados de `.venv` cuando el test corre desde un worktree cuyo `pyproject.toml` difiere de `.venv` (el orquestador ejecuta `test_packaging.py` en el checkout principal justo tras refrescar `.venv/bin/python -m pip install --no-deps --no-build-isolation -e .`).
- Actualizar imports post-extracción en `tests/fakes/plugin.py` y `tests/fakes/run_cli.py`. (`tests/test_config.py`, `tests/test_backends.py` y `tests/test_body_sources.py`, que invocan `cli.main`, se migran en M15a–M15b tras M13.)
- `src/mailquery/config_schema.py`, `src/mailquery/config.py`, `src/mailquery/config_writer.py`:
  - Exigir prefijo `<driver>:` válido (`[a-z0-9_]{1,64}`) en todo bloque `[scope."<driver>:<cuenta>"]`; omitirlo falla con `E_CONFIG_INVALID` (exit 2) y hint mostrando `<driver>:<cuenta>`.
  - Retirar toda referencia a `apple_mail`, `outlook`, `native_driver()` o `sys.platform` (delegar permisos privados a `_platform.py`).
  - Soportar `AccountRow.excluded_reason`: cuando una cuenta declarada en `[scope]` tiene `excluded_reason`, omitirla con warning en lugar de fallar con `E_CONFIG_ACCOUNT_UNKNOWN`.

## Fuera de alcance

- `config_cli.py`, `init_wizard.py`, `mailboxes_text.py` (M10).
- `[runtime.telemetry]` (M17, UC 2).

## Ámbito de escritura

- `pyproject.toml`
- `src/mailquery/config_schema.py`
- `src/mailquery/config.py`
- `src/mailquery/config_writer.py`
- `tests/test_config_writer.py`
- `tests/test_config_reorg.py`
- `tests/test_packaging.py`
- `tests/fakes/plugin.py`
- `tests/fakes/run_cli.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M09-packaging-config.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M09.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M09-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M09-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-113` (líneas 79–91), `RF-115` (líneas 108–121), `RF-118` (`AccountRow.excluded_reason`, líneas 176–179).
- `AC-180`, `AC-185` (líneas 334–345).

## Puntos de entrada en código

En `3b5b5f2`:

- `pyproject.toml` (L35–63).
- `src/mailquery/config_schema.py`, `src/mailquery/config.py`, `src/mailquery/config_writer.py`.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04, D-05:** tríada de configuración + `pyproject.toml`; cobertura acotada `-- <tests>`.

## Fases

**Tabla: Fases de M09**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `pyproject.toml` (entry points y `coverage.run.source`) | ✅ |
| 2 | Exigir `<driver>:` obligatorio y soportar `excluded_reason` en `config_schema.py`, `config.py` y `config_writer.py` | ✅ |
| 3 | Actualizar `test_config*` y `test_packaging.py`, evidencia y cierre | ✅ |

## Pruebas

- Actualizar `tests/test_config_writer.py`, `tests/test_config_reorg.py` (añadiendo aserciones unitarias explícitas para `[scope."cuenta"]` sin prefijo → `E_CONFIG_INVALID` con exit 2 y hint mostrando `<driver>:<cuenta>`, y para `AccountRow.excluded_reason` omitiendo la cuenta declarada con warning en lugar de fallar con `E_CONFIG_ACCOUNT_UNKNOWN`), `tests/test_packaging.py` (`PKG-01`) y `tests/fakes/{plugin,run_cli}.py`.
- Comando: `python3 scripts/run-test.py one tests/test_config_writer.py tests/test_config_reorg.py tests/test_packaging.py`

## Documentación

Ninguna (M16 actualiza `docs/config.example.toml` y READMEs).

## Actualizaciones de especificación

Proponer en `work/M09-proposals.md`: avance de `RC-04`, `RC-06`, `RC-29`.

## Puertas

- `python3 scripts/run-test.py one tests/test_config_writer.py tests/test_config_reorg.py tests/test_packaging.py`
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m09-cov.log --include="src/mailquery/config_writer.py" -- tests/test_config_writer.py tests/test_config_reorg.py` *(la cobertura global de `config_schema.py`, `config.py` y `src/mailquery_plugins/` se mide en M16 con la suite completa).*
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-3 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero referencias a `apple_mail`, `outlook` ni `sys.platform` en los 3 módulos de configuración.

## Definición de Hecho

- `pyproject.toml` registra ambos plugins desde `mailquery_plugins.*` e incluye cobertura.
- Todo `[scope]` exige `<driver>:` con `E_CONFIG_INVALID` + hint si falta.
- Tests del ámbito y verificación de cierre en verde.

## Registro de progreso

**Tabla: Registro de progreso de M09**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–3 | `pyproject.toml`: entry points `mailquery_plugins.*` y `src/mailquery_plugins` en `coverage.source`. `config_schema.py`/`config.py`: prefijo `<driver>:` obligatorio (sin prefijo ⇒ `E_CONFIG_INVALID` exit 2 con hint `<driver>:<cuenta>`), sin inferencia por SO, `AccountRow.excluded_reason` omitido sin duplicar `W_STORE_EXCLUDED`, `RESERVED_DRIVER_NAMES` (D-07), retirada de `E_ACCOUNT_LABELS_UNAVAILABLE`. `config_writer.py`: permisos privados vía `_platform.py`. `test_packaging.py` valida entry points en `pyproject.toml`, omite metadatos editables desactualizados en worktree y usa guard tolerante de `cli` para los 2 DOC tests (resolución (c) del orquestador). D-08 reanudado: `tests/test_cli_style.py` 121 líneas, 8 tests, 0 skips. Puertas en `7d243ad`: gate 1 `Ran 72 tests OK (skipped=3)`; cov `config_writer.py` 96.6 %; `verify-milestone.py` PASS. |
