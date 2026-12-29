# M18 — Cableado perezoso en CLI/MCP, AST y documentos de telemetría (UC 2)

- **Especificación:** `docs/changes/telemetria-desarrollo.md` (**completa esta unidad**).
- **Oleada / lote:** 13 / 5. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-5`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m18`, creada desde la punta de la rama de lote.
- **Commit base:** (entregado por el orquestador al lanzar; punta de batch-5 tras el merge de M17). **Línea base de suite:** 2569 tests OK, 0 fallos, 11 host skips; cov global 92.9 % (gate lote 4). **Contrato de cableado y firma de `record_query`:** `work/M17-handoff.md` (leer entero).
- **Depende de:** M17 (`TelemetryConfig` y `src/mailquery/telemetry.py`). **Usado por:** ninguno (cierra el plan antes de verificación y conciliación).
- **ACs:** AC-191 (coste cero con `enabled = false`), AC-192 (sin exposición en CLI/MCP/`SKILL.md`), AC-193 (JSONL punta a punta en éxito y error post-config), AC-194 (CSV punta a punta), AC-195 (`source: "mcp"` vs `"cli"`, comandos excluidos y best-effort), AC-196 (cobertura automática de plugins, AST en verde y `__version__` intacto).

## Objetivo

Conectar `src/mailquery/telemetry.py` de forma estrictamente perezosa en `cli.py`, `cli_doctor.py`, `output.py` y `mcp_server.py` (sin doble serialización, manteniendo `cli.py` y `output.py` sin crecer, y sin cambios en `mailquery.plugins` ni `src/mailquery_plugins/*`), ampliar los tests punta a punta y AST, y actualizar los documentos consumidores de UC 2.

## Alcance

- `src/mailquery/output.py` (sin crecer): cambiar `write_json(payload: dict, compact: bool = False) -> str` para devolver la línea exacta escrita a `stdout` (incluido el `\n` final) sin serialización adicional (manteniendo conteo de líneas neutro).
- `src/mailquery/mcp_server.py`: en `SubprocessToolRunner.run()`, añadir `MAILQUERY_CALLER=mcp` al `env` del subproceso hijo (marca puramente informativa; nunca activa telemetría).
- `src/mailquery/cli.py` (sin crecer), `src/mailquery/cli_doctor.py` (solo +17 líneas netas) y módulo nuevo `src/mailquery/telemetry_hooks.py` (siempre importable, pequeño, ≤800):
  - El hook vive en `telemetry_hooks.py`: guard `if config.telemetry.enabled:` + import perezoso de `mailquery.telemetry`; `cli.py` sustituye líneas existentes SIN crecer (no importar telemetry arriba en `cli.py`: rompería AC-191). `cli_doctor.py` solo admite +17 líneas (hook doctor + `_emit_doctor_report` devolviendo `str`).
  - Evaluar el guard al cerrar `_run_command` (`cli.py` L1164; returns de error post-config L1196/1211/1290/1305 y de éxito L1334/1361; captura de salida L1310–1317) y `run_doctor` (`cli_doctor.py` L110, llamado desde `cli.py:805`; el símbolo `_run_doctor` NO existe), tanto en éxito como en cualquier error post-config (`E_TIME_OUT_OF_RANGE`, `E_INCLUDE_MAILBOX_DISABLED`, `E_LOCKED`, `E_PERMISSION`, errores de drivers/plugins y `E_INTERNAL`), reutilizando el `str` devuelto por `write_json()` / `_report_error()` o el texto renderizado en `mailboxes --text` / `doctor`.
  - Cuando `enabled` es `False`, nunca importar `mailquery.telemetry`, nunca leer `MAILQUERY_CALLER`, nunca medir `len()`/`.encode("utf-8")` ni crear archivos.
  - Cuando `enabled` es `True`, importar `mailquery.telemetry` de forma diferida y llamar a `record_query(...)` pasando warnings crudos previos a `group_warnings` (`group_warnings` corre en `output.build_success_envelope`, `output.py:1885`; `payload["warnings"]` aún crudo en `cli.py:1335` antes del wrap; en errores: `session.warnings` / `run.warnings`).
  - No registrar `init`, `config`, `skill`, `mcp install`, el proceso padre `mcp serve` ni fallos previos a cargar `config.toml`.
- Ampliar `tests/test_telemetry.py` (`UT-LOG-07` punta a punta, ≤ 1.050 líneas; los asserts nuevos de `MAILQUERY_CALLER=mcp` van aquí, NO en `test_mcp_server.py`) y EXTENDER el grupo existente `UT-BE-06` de `tests/test_architecture.py` (no crear otro): confirmar que `telemetry.py`/`telemetry_hooks.py` cumplen la frontera AST y que `__version__ == "3.0.0a9"` permanece intacto.
- Actualizar documentos consumidores de UC 2: `docs/INTERFACES.md` (telemetría exclusiva del núcleo, sin protocolo de plugins) y `docs/security/threat-model.md` (riesgo aceptado de argumentos de búsqueda en `queries.{jsonl,csv}` bajo `0600` cuando se activa manualmente). Confirmar que `SKILL.md`, `config.example.toml`, `README.md` y `README.es.md` no mencionan ni exponen `[runtime.telemetry]`.

## Fuera de alcance

- `src/mailquery_plugins/*`, `src/mailquery/plugins/*`, `src/mailquery/__init__.py` (no se tocan).
- Conciliación de `docs/prd/*.md` (ejecutada por el orquestador tras cerrar lote 5).

## Ámbito de escritura

- `src/mailquery/output.py` (sin crecer)
- `src/mailquery/mcp_server.py`
- `src/mailquery/cli.py` (sin crecer)
- `src/mailquery/cli_doctor.py` (solo +17 líneas netas)
- `src/mailquery/telemetry_hooks.py` (nuevo, ≤800)
- `src/mailquery/telemetry.py` (helpers de cableado si hacen falta; mantener ≤800 y el contrato de M17)
- `docs/INTERFACES.md`
- `docs/security/threat-model.md`
- `tests/test_telemetry.py`
- `tests/test_architecture.py`
- `tests/test_output.py`
- `tests/test_mcp_server.py` (sin crecer; 1976 > 1050, asserts nuevos de `MAILQUERY_CALLER=mcp` van en `tests/test_telemetry.py`)
- `docs/plan/plugins-agnosticos-y-telemetria/M18-telemetry-wiring-docs-uc2.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M18.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M18-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M18-proposals.md`

## Especificación

Rangos de `docs/changes/telemetria-desarrollo.md` en `3b5b5f2`:

- `RF-119` (líneas 45–59), `RF-120` (líneas 61–77), `RNF-24` (líneas 79–89).
- `### Arquitectura y diseño de contratos` (líneas 100–145).
- `AC-191`, `AC-192`, `AC-193`, `AC-194`, `AC-195`, `AC-196` (líneas 164–174).
- `## Documentos consumidores` y `CL-06`, `CL-10`, `CL-11` (líneas 215–241).

## Puntos de entrada en código

Verificados por explorer-b5 en la punta del lote 5 (reubicar por nombre si cambió):

- `src/mailquery/output.py`: `write_json` L1907 (hoy `-> None`; debe pasar a `-> str` devolviendo la línea exacta escrita).
- `src/mailquery/mcp_server.py`: `SubprocessToolRunner.run` L98; el env del subproceso hijo se construye en L108.
- `src/mailquery/cli.py`: `_run_command` L1164, `_report_error` L1835.
- `src/mailquery/cli_doctor.py`: `run_doctor` L110 (llamado desde `cli.py:805`).

## Refactors previos

Ninguno (mantener el hook en `cli.py` y `output.py` neutro en conteo de líneas, delegando la lógica auxiliar al módulo nuevo `telemetry_hooks.py` y a `telemetry.py`).

## Decisiones aplicables

- **D-03, D-04, R-03:** `cli.py` y `output.py` no pueden crecer sobre su conteo de líneas en la base del lote 5.

## Fases

**Tabla: Fases de M18**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `output.py` (`write_json -> str`), `mcp_server.py` (`MAILQUERY_CALLER=mcp`) y guard perezoso en `cli.py` / `cli_doctor.py` | ✅ |
| 2 | Ampliar `tests/test_telemetry.py` (coste cero, CLI/MCP, errores post-config, plugins sin cambios) y `tests/test_architecture.py` | ✅ |
| 3 | Actualizar `docs/INTERFACES.md` y `docs/security/threat-model.md` | ✅ |
| 4 | Suite completa, cobertura global ≥ 85 %, verificación de límites, evidencia y propuestas de cierre de UC 2 | ✅ |

## Pruebas

- Ampliar `UT-LOG-07` en `tests/test_telemetry.py` cubriendo AC-191 (`"mailquery.telemetry" not in sys.modules` y sin lectura de `MAILQUERY_CALLER` con `enabled = false`), AC-192 (sin exposición en CLI/MCP/`SKILL.md`), AC-193/AC-194 punta a punta en los 6 comandos y errores post-config (`E_TIME_OUT_OF_RANGE`, `E_INCLUDE_MAILBOX_DISABLED`, `E_LOCKED`, `E_INTERNAL`), AC-195 (`source: "mcp"` vs `"cli"`, comandos excluidos y best-effort) y AC-196 (plugin externo sin cambios).
- Suite completa (`tests.suite`) y cobertura global (`tests.cov`) ≥ 85 %.

## Documentación

`docs/INTERFACES.md` y `docs/security/threat-model.md`. Confirmar que `SKILL.md`, `config.example.toml`, `README.md` y `README.es.md` no exponen `[runtime.telemetry]`.

## Actualizaciones de especificación

Proponer en `work/M18-proposals.md`: marcar `RC-01…RC-11` de `telemetria-desarrollo.md` como `implementado`, `docs/INTERFACES.md` y `docs/security/threat-model.md` como `actualizado`, estado de UC 2 → `implementado`, y actualizar `docs/tests/log-output.md` y `acceptance-matrix.md`.

## Puertas

- `python3 scripts/run-test.py one tests/test_telemetry.py tests/test_architecture.py tests/test_output.py tests/test_mcp_server.py`
- `python3 scripts/run-test.py suite /tmp/mplan-plugins-agnosticos-y-telemetria/m18-suite.log`
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m18-cov.log`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-5 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de coste cero (`enabled = false`), AST en verde, `__version__ == "3.0.0a9"` intacto, cero cambios en `src/mailquery_plugins/*` y `src/mailquery/plugins/*`, y que `cli.py` y `output.py` no crecieron.

## Definición de Hecho

- Suite completa en verde (0 fallos nuevos), cobertura combinada ≥ 85 %, `test_architecture.py` y `test_readonly.py` en verde.
- UC 2 lista para pasar a `implementado` y ambas UCs listas para verificación independiente y conciliación local en el lote 5.

## Registro de progreso

**Tabla: Registro de progreso de M18**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-29 | 1–4 | Cableado perezoso, tests e2e/AST, docs consumidores, puertas y propuestas listas. |
