# M14a — `mcp_server.py` y tests de MCP

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 10 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m14a`, creada desde la punta de la rama de lote.
- **Commit base:** `de1ba2d` (punta de `batch-4` tras integrar M13). **Línea base de suite:** los 4 módulos MCP están rojos por aserciones de sobre anidado (`payload["error"]["code"]`) frente al sobre plano que ya emite `_error_result`; `tests/test_mcp_server.py:30` importa `cli` (R-01 ya reparada en M13, verificar). El resto de la suite legada (integration/content/harness/smoke/CLI) sigue roja por diseño hasta M14b/M15a–e: NO ejecutarla ni tocarla.
- **Depende de:** M13 (`cli.py`, `cli_doctor.py`, `cli_help.py`). **Usado por:** M16, M18.
- **ACs:** AC-183 (errores agregados en MCP), AC-186 (sobre plano de errores y `E_CLIENT_NOT_RUNNING` en `mcp_server.py`), AC-188 (`source.location`, `mailboxes` sin `excluded_stores` en MCP).

## Objetivo

Delegar en `mailquery._platform` los flags de `subprocess` y la comprobación de longitud de `argv` de `src/mailquery/mcp_server.py` (cero `sys.platform` directo), confirmar el sobre plano de errores ya emitido por `_error_result`, y sincronizar las aserciones de contrato de los 4 módulos de tests MCP sin hacer crecer `test_mcp_server.py`.

## Alcance

- Actualizar `src/mailquery/mcp_server.py` (637 líneas, ≤ 800):
  - Sustituir `sys.platform == "win32"` en `SubprocessToolRunner` (L114, `creationflags`) por `_platform.subprocess_window_kwargs()`, y en `_check_argv_length` (L393) por `_platform.command_line_fits()` / `command_line_length()`; valorar delegar `_arg_max` (L418) en `_platform`. Cero `sys.platform` directo al cierre.
  - Confirmar que `_error_result` (L569–574) emite el sobre plano `{ok, command, code, errors, hint}` vía `MailqueryError.to_payload` → `errors.build_error_payload` (ya lo hace; sin cambio salvo que una ruta de error propia lo omita). `_rpc_error` (L581) es error de protocolo JSON-RPC, NO sobre plano: se mantiene.
  - `E_CLIENT_NOT_RUNNING` ya llega por `errors.py`/`plugins/runtime.py`; `E_OUTLOOK_NOT_RUNNING` NO aparece en `mcp_server.py` (su sustitución en tests/SKILL.md es de M14b/M16, fuera de alcance). `serve`/`tool_definitions` no añaden `backend` (confirmar).
- Sincronizar aserciones de contrato en `tests/test_mcp_server.py` (sin crecer sobre 1.979 líneas), `tests/test_mcp_matches.py` (302), `tests/test_mcp_max_bytes.py` (364) y `tests/test_mcp_text_any.py` (316):
  - Sobre anidado → plano: 41 ocurrencias de `["error"]["code"]` (33 + 3 + 2 + 3) a las claves planas `code`/`errors`/`ok`/`command`/`hint`.
  - `<driver>:` obligatorio, `cursors`, `source.location`, retirada de `excluded_stores` en las respuestas MCP (pass-through del hijo).
  - `tests/test_mcp_server.py:30` importa `cli as cli_mod`: verificar que tras M13 el import y los símbolos usados siguen existiendo; ajustar si referencia símbolos retirados.

## Fuera de alcance

- Tests de integración, contenido, harness y humo (M14b, en paralelo en oleada 10).
- Tests CLI legados (M15a–M15e, en paralelo en oleada 10).
- Sustitución de `E_OUTLOOK_NOT_RUNNING` en `tests/test_platform_errors.py`, `tests/test_doctor.py`, `tests/test_smoke.py` y `src/mailquery/data/SKILL.md` (M14b/M16).
- `MAILQUERY_CALLER=mcp` para telemetría (M18, UC 2).

## Ámbito de escritura

- `src/mailquery/mcp_server.py`
- `tests/test_mcp_server.py` (sin crecer)
- `tests/test_mcp_matches.py`
- `tests/test_mcp_max_bytes.py`
- `tests/test_mcp_text_any.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M14a-mcp-server.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M14a.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M14a-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M14a-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `de1ba2d` (reubicar por encabezado si derivan):

- `RF-112` (líneas 65–78), `RF-116` (líneas 122–146), `RF-117` (líneas 147–159), `### Cambios en elementos existentes del PRD` (`RF-84`, líneas 306–310).
- `AC-183`, `AC-186`, `AC-188` (líneas 340–351).

## Puntos de entrada en código

En `de1ba2d` (hallazgos de `work/explorer-b4-findings.md`, sección M14a):

**Tabla: Puntos de entrada de M14a en `src/mailquery/mcp_server.py` (637 líneas)**

| Elemento | Línea | Nota |
|---|---:|---|
| `SubprocessToolRunner` | 98 | `sys.platform == "win32"` en L114 (`creationflags`) → `_platform.subprocess_window_kwargs()` |
| `_check_argv_length` | 390 | `sys.platform == "win32"` en L393; `_MAX_WINDOWS_COMMAND_LINE` en L72 → `_platform.command_line_fits()` |
| `_arg_max` | 418 | Candidato a delegar en `_platform.command_line_length()` |
| `_usage` | 426 | Construye `MailqueryError("E_USAGE", ...)` |
| `_tools_call` | 500–547 | Validación → `_error_result`; errores del hijo → texto del hijo (ya plano) |
| `_internal_result` | 563 | `E_INTERNAL` |
| `_error_result` | 569–574 | `error.to_payload(tool)` + `dumps_json`; sobre plano ya emitido |
| `_rpc_error` | 581 | Error JSON-RPC `{-326xx}` (protocolo, no sobre plano) |
| `_default_parser` | 624–630 | Import diferido `from mailquery.cli import build_parser` (L627); `build_parser` sigue en `cli.py:273` tras M13 |

- **`errors.py`:** `build_error_payload` L114–151 (sobre plano `{ok, command, code, errors, hint}`), `format_error_line` L90–111, `MailqueryError.to_payload` L186–194; `E_CLIENT_NOT_RUNNING` en L58.
- **`_platform.py`:** `is_windows()` L39–42, `command_line_length()` L183, `command_line_fits()` L205, `subprocess_window_kwargs()` L258.
- **Tests MCP:** `test_mcp_server.py` 1979 (tope, NO-CRECEN), `test_mcp_matches.py` 302, `test_mcp_max_bytes.py` 364, `test_mcp_text_any.py` 316. UT-MCP máximo activo 27 ⇒ siguiente libre **UT-MCP-28**; M14a sincroniza aserciones existentes y no propone IDs nuevos salvo necesidad justificada.

## Refactors previos

- M13 reparó los imports de `cli.py` (R-01) y extrajo `cli_doctor.py`; `build_parser` permanece en `cli.py:273`. El import diferido de `mcp_server.py:627` sigue siendo válido.

## Decisiones aplicables

- **D-04, D-05:** 1 archivo en `src/` + 4 archivos de tests MCP; cobertura acotada `-- <tests>` sobre `mcp_server.py`. Suite completa y cobertura global reservadas a M16/M18.

## Fases

**Tabla: Fases de M14a**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Delegar `sys.platform` de `mcp_server.py` en `_platform`; confirmar sobre plano y ausencia de `backend` | ✅ |
| 2 | Sincronizar `test_mcp_server.py` (sin crecer) y `test_mcp_{matches,max_bytes,text_any}.py` (sobre plano, `<driver>:`, `cursors`, `source.location`, sin `excluded_stores`) | ✅ |
| 3 | Tests, cobertura, verificación de límites y evidencia | ✅ |

## Pruebas

- Comando: `python3 scripts/run-test.py one tests/test_mcp_server.py tests/test_mcp_matches.py tests/test_mcp_max_bytes.py tests/test_mcp_text_any.py`

## Documentación

Ninguna (M16 actualiza documentos consumidores).

## Actualizaciones de especificación

Proponer en `work/M14a-proposals.md`: avance de `RC-35` y de los RC de contrato MCP que apliquen (sobre plano, `E_CLIENT_NOT_RUNNING`, `_platform`). No modificar documentos compartidos.

## Puertas

- `python3 scripts/run-test.py one tests/test_mcp_server.py tests/test_mcp_matches.py tests/test_mcp_max_bytes.py tests/test_mcp_text_any.py`
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m14a-cov.log --include="src/mailquery/mcp_server.py" -- tests/test_mcp_server.py tests/test_mcp_matches.py tests/test_mcp_max_bytes.py tests/test_mcp_text_any.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero `sys.platform` directo en `mcp_server.py`, de que `test_mcp_server.py` no creció (≤ 1979) y de que las 41 aserciones anidadas quedaron planas.

## Definición de Hecho

- `mcp_server.py` delega en `_platform.py` (cero `sys.platform` directo), emite sobre plano de errores y no añade `backend`.
- Los 4 módulos `test_mcp_*.py` en verde, cobertura acotada de `mcp_server.py` y verificación de cierre en verde; `test_mcp_server.py` ≤ 1979.

## Registro de progreso

**Tabla: Registro de progreso de M14a**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-06-06 | — | Brief refrescado por el orquestador con hallazgos de explorer-b4: base `de1ba2d`; `_error_result` ya emite sobre plano (confirmar), `E_OUTLOOK_NOT_RUNNING` ausente en `mcp_server.py` (sustitución → M14b/M16); trabajo real = delegación `_platform` (L114/L393) + sincronizar 41 aserciones anidadas en 4 módulos; `build_parser` sigue en `cli.py:273`. |
| 2026-12-28 | 1–2 | `_platform` delegado (cero `sys.platform` en `mcp_server.py`); 4 módulos MCP sincronizados con config prefijada, registro inyectado y sobre plano; 119 tests en verde (`aecbb0a`). Hallazgo fuera de ámbito: hilo SQLite de `AppleMailBackend` con `worker_thread` en el CLI real y `parse_native_id` (`int` vs validador `str`). |
| 2026-12-28 | 3 | Gate 1 `Ran 119 OK`; cobertura `mcp_server.py` 93.5%; `verify-milestone` PASS (`clean: True`); evidencia, handoff y propuestas redactados. |
