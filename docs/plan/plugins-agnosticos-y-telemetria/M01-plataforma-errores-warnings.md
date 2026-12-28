# M01 — Primitivas de plataforma, errores planos y warnings extensibles

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 1 / 1. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-1`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m01`, creada desde la punta de la rama de lote.
- **Commit base:** ea957b99f32e06293860566e4faacb04a88b57ae. **Línea base de suite:** "Ran 2333 tests, OK (skipped=9)".
- **Depende de:** ninguno. **Usado por:** M02, M03, M04, M10, M11, M13, M16.
- **ACs:** AC-179 (primitivas SO en `_platform.py`), AC-186 (sobre plano de errores y códigos generalizados), AC-187 (catálogo extensible de warnings sin referencias a clientes).

## Objetivo

Crear `src/mailquery/_platform.py` con primitivas puras de portabilidad del runtime, migrar `src/mailquery/errors.py` al sobre JSON plano (`ok`, `command`, `code`, `errors`, `hint`) con `E_CLIENT_NOT_RUNNING` / `E_CLIENT_BUSY`, y hacer `src/mailquery/warnings.py` completamente genérico con soporte de `W_PLUGIN_UNAVAILABLE`.

## Alcance

- Crear `src/mailquery/_platform.py` (≤ 800 líneas) encapsulando únicamente primitivas puras de runtime: bloqueo de descriptores (`fcntl`/`msvcrt`), permisos privados `0600`/`0700`, comprobación de soporte de permisos POSIX (`supports_posix_permissions()`), límite de ruta (`PATH_MAX`/240 B), límite de longitud de `argv` por plataforma (para `mcp_server._check_argv_length`), soporte ANSI en consola y flags de `subprocess` sin ventana en Windows.
- Actualizar `src/mailquery/errors.py`:
  - Reemplazar `E_OUTLOOK_NOT_RUNNING` → `E_CLIENT_NOT_RUNNING` (exit 6), retirar `E_DB_BUSY` (mantener `E_CLIENT_BUSY`, exit 5) y retirar `E_ACCOUNT_LABELS_UNAVAILABLE`.
  - Cambiar `MailqueryError.to_payload(command)` al sobre plano `{ok: False, command, code, errors, hint}` usando `format_error_line(source, code, message, plugin_code=None)` (`"core [<CODE>]: <message>"`, `"<driver> [<CODE>]: <message>"`, `"<driver> [<CODE>|<PLUGIN_CODE>]: <message>"`) y `build_error_payload(command, code, errors, hint)`.
- Actualizar `src/mailquery/warnings.py`:
  - Retirar referencias a códigos de cliente (`W_EMLX_CORRUPT`, `W_EMLX_MISSING`, `W_BODY_NOT_LOCAL`, `W_STORE_EXCLUDED`) y helpers ligados a ellos.
  - Añadir validación de códigos `W_[A-Z0-9_]{1,62}`, constructor `plugin_unavailable_warning(driver, code, message, plugin_code=None)` con formato `"W_PLUGIN_UNAVAILABLE: <driver> [<CODE>]: <message>"` o `"W_PLUGIN_UNAVAILABLE: <driver> [<CODE>|<PLUGIN_CODE>]: <message>"`, y agrupación genérica para cualquier código `W_*` de plugin.

## Fuera de alcance

- `mailquery.plugins` y `backends/base.py` (M02).
- Migrar llamadas a `sys.platform` en `state.py`/`logging_setup.py` (M03), `attachments/paths.py`/`cli_style.py` (M04), `cli.py` (M13), `mcp_server.py` (M14a).
- Actualizar consumidores de `errors.to_payload()` en `cli.py` (M13) y `mcp_server.py` (M14a).

## Ámbito de escritura

- `src/mailquery/_platform.py` (nuevo)
- `src/mailquery/errors.py`
- `src/mailquery/warnings.py`
- `tests/test_warnings.py`
- `tests/test_platform_errors.py` (nuevo)
- `docs/plan/plugins-agnosticos-y-telemetria/M01-plataforma-errores-warnings.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M01.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M01-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M01-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-112` (líneas 65–78) y `RF-116` (líneas 122–146).
- `ADR-59`, `ADR-60` (líneas 194–209).
- `### Arquitectura y diseño de contratos` — ejemplos JSON de error y warning (líneas 245–297).
- `AC-179`, `AC-186`, `AC-187` (líneas 332–349).

## Puntos de entrada en código

En `3b5b5f2` (buscar por nombre si las líneas cambian):

- `src/mailquery/errors.py`: `_EXIT_ERRORS`, `CODE_EXIT`, `MailqueryError.to_payload`.
- `src/mailquery/warnings.py`: `warning_code`, `group_warnings`, `_compact_item`.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04, D-05:** 3 `src/` + 2 `tests/`; validar en verde con `tests.one` y `tests.cov -- <tests>`.

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Crear `_platform.py` con primitivas puras de runtime | ✅ |
| 2 | Actualizar `errors.py` al sobre plano y códigos generalizados | ✅ |
| 3 | Actualizar `warnings.py` a catálogo genérico y `W_PLUGIN_UNAVAILABLE` | ✅ |
| 4 | Tests unitarios, evidencia y verificación de cierre | ✅ |

## Pruebas

- Nuevo grupo `UT-OUT-07` en `tests/test_platform_errors.py` (cubre AC-179, AC-186, AC-187): sobre plano de 1 y N fallos, gramática `core`/`driver`/`driver|plugin_code`, códigos `E_CLIENT_NOT_RUNNING` (exit 6) y `E_CLIENT_BUSY` (exit 5), ausencia de `E_OUTLOOK_NOT_RUNNING`/`E_DB_BUSY`/`E_ACCOUNT_LABELS_UNAVAILABLE`, `W_PLUGIN_UNAVAILABLE`, validación/agrupación genérica de `W_*` y primitivas de `_platform.py`.
- Actualizar `tests/test_warnings.py` para agrupación genérica sin códigos específicos de cliente.
- Comando: `python3 scripts/run-test.py one tests/test_platform_errors.py tests/test_warnings.py`

## Documentación

Ninguna (M16 actualiza los documentos consumidores de UC 1).

## Actualizaciones de especificación

Proponer en `work/M01-proposals.md`: avance parcial de `RC-20`, `RC-25` y alta de `UT-OUT-07` en `docs/tests/log-output.md` y `acceptance-matrix.md`.

## Puertas

- `python3 scripts/run-test.py one tests/test_platform_errors.py tests/test_warnings.py`
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m01-cov.log --include="src/mailquery/_platform.py,src/mailquery/errors.py,src/mailquery/warnings.py" -- tests/test_platform_errors.py tests/test_warnings.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-1 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de que `_platform.py`, `errors.py` y `warnings.py` no contienen referencias a `apple_mail` ni `outlook`.

## Definición de Hecho

- `_platform.py` creado y probado; `errors.py` y `warnings.py` cumplen RF-112 y RF-116.
- `test_platform_errors.py` y `test_warnings.py` en verde y límites de `AGENTS.md` cumplidos.
- Evidencia y propuestas comprometidas en la rama del milestone.

## Registro de progreso

**Tabla: Registro de progreso de M01**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–4 | `_platform.py`, sobre plano en `errors.py`, catálogo genérico en `warnings.py`, `UT-OUT-07` y evidencia; puertas en verde en `e5ccaac` (evidencia en commit posterior). |
