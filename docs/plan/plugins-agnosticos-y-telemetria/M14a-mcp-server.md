# M14a — `mcp_server.py` y tests de MCP

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 10 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m14a`, creada desde la punta de la rama de lote.
- **Commit base:** (entregado por el orquestador al lanzar). **Línea base de suite:** (entregada por el orquestador al lanzar).
- **Depende de:** M13 (`cli.py`, `cli_doctor.py`, `cli_help.py`). **Usado por:** M16, M18.
- **ACs:** AC-183 (errores agregados en MCP), AC-186 (sobre plano de errores y `E_CLIENT_NOT_RUNNING` en `mcp_server.py`), AC-188 (`source.location`, `mailboxes` sin `excluded_stores` en MCP).

## Objetivo

Actualizar `src/mailquery/mcp_server.py` al sobre plano de errores, `E_CLIENT_NOT_RUNNING` y `_platform.py`, y sincronizar la suite de tests de MCP (`test_mcp_server.py`, `test_mcp_matches.py`, `test_mcp_max_bytes.py`, `test_mcp_text_any.py`) sin hacer crecer `test_mcp_server.py`.

## Alcance

- Actualizar `src/mailquery/mcp_server.py` (≤ 800 líneas):
  - Emitir el sobre plano de errores (`ok`, `command`, `code`, `errors`, `hint`) en errores propios de MCP.
  - Sustituir `E_OUTLOOK_NOT_RUNNING` por `E_CLIENT_NOT_RUNNING`.
  - Delegar flags de `subprocess` y la comprobación de límite de longitud de `argv` (`_check_argv_length`) a `mailquery._platform` (cero `sys.platform` directo).
- Sincronizar aserciones de contratos (sobre plano de error, `<driver>:` obligatorio, `cursors`, `source.location`, retirada de `excluded_stores`) en `tests/test_mcp_server.py` (sin crecer sobre 1.979 líneas), `tests/test_mcp_matches.py`, `tests/test_mcp_max_bytes.py` y `tests/test_mcp_text_any.py`.

## Fuera de alcance

- Tests de integración, contenido, harness y humo (M14b, en paralelo en oleada 10).
- Tests CLI legados (M15a–M15e, en paralelo en oleada 10).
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

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-112` (líneas 65–78), `RF-116` (líneas 122–146), `### Cambios en elementos existentes del PRD` (`RF-84`, líneas 306–310).
- `AC-183`, `AC-186`, `AC-188` (líneas 340–351).

## Puntos de entrada en código

En `3b5b5f2`:

- `src/mailquery/mcp_server.py`: `SubprocessToolRunner` y formateo de errores.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04, D-05:** 1 archivo en `src/` + 4 archivos de tests MCP; cobertura acotada `-- <tests>` sobre `mcp_server.py`.

## Fases

**Tabla: Fases de M14a**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `src/mailquery/mcp_server.py` (sobre plano, `E_CLIENT_NOT_RUNNING`, `_platform.py`) | ⚪ |
| 2 | Sincronizar `test_mcp_server.py` (sin crecer) y `test_mcp_{matches,max_bytes,text_any}.py` | ⚪ |
| 3 | Tests, cobertura, verificación de límites y evidencia | ⚪ |

## Pruebas

- Comando: `python3 scripts/run-test.py one tests/test_mcp_server.py tests/test_mcp_matches.py tests/test_mcp_max_bytes.py tests/test_mcp_text_any.py`

## Documentación

Ninguna (M16 actualiza documentos consumidores).

## Actualizaciones de especificación

Proponer en `work/M14a-proposals.md`: avance de `RC-35`.

## Puertas

- `python3 scripts/run-test.py one tests/test_mcp_server.py tests/test_mcp_matches.py tests/test_mcp_max_bytes.py tests/test_mcp_text_any.py`
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m14a-cov.log --include="src/mailquery/mcp_server.py" -- tests/test_mcp_server.py tests/test_mcp_matches.py tests/test_mcp_max_bytes.py tests/test_mcp_text_any.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero `sys.platform` directo en `mcp_server.py` y que `test_mcp_server.py` no creció.

## Definición de Hecho

- `mcp_server.py` usa sobre plano de errores, `E_CLIENT_NOT_RUNNING` y `_platform.py`.
- Los 4 módulos `test_mcp_*.py`, cobertura de `mcp_server.py` y verificación de cierre en verde.

## Registro de progreso

**Tabla: Registro de progreso de M14a**

| Fecha | Fase | Nota |
|---|---|---|
