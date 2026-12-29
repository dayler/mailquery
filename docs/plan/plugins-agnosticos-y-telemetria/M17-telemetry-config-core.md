# M17 — Configuración `[runtime.telemetry]` y módulo `src/mailquery/telemetry.py`

- **Especificación:** `docs/changes/telemetria-desarrollo.md` (contribuye sin completarla sola).
- **Oleada / lote:** 12 / 5. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-5`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m17`, creada desde la punta de la rama de lote.
- **Commit base:** `fa5677b` (punta de batch-5 con findings de explorer-b5). **Línea base de suite:** 2569 tests OK, 0 fallos, 11 host skips; cov global 92.9 % (gate runner-b4 del lote 4). Packaging confirmado 38/38 sin skips en el checkout principal (3.0.0a9).
- **Depende de:** M16 (UC 1 completa e integrada en la rama de unidad). **Usado por:** M18.
- **ACs:** AC-192 (esquema `[runtime.telemetry]`, exclusión de `mailquery config`, preservación en `config_writer`), AC-193 (esquema JSONL de 11 claves y `result`), AC-194 (esquema CSV RFC 4180 de 11 columnas con `result` JSON compacto y rotación de 5 respaldos).

## Objetivo

Añadir la configuración manual `[runtime.telemetry]` en `config_schema.py`/`config.py`/`config_writer.py` (excluida de `mailquery config`) e implementar el módulo autocontenido `src/mailquery/telemetry.py` para escritura y rotación best-effort en JSONL y CSV.

## Alcance

- `src/mailquery/config_schema.py`, `src/mailquery/config.py`, `src/mailquery/config_writer.py`:
  - Añadir dataclass inmutable `TelemetryConfig(enabled: bool = False, format: str = "jsonl", max_size_mb: int = 10)`, `TELEMETRY_KEYS = ("enabled", "format", "max_size_mb")`, `TELEMETRY_FORMATS = ("jsonl", "csv")`, `"telemetry"` en `RUNTIME_KEYS` y campo `telemetry: TelemetryConfig` en `Config`.
  - Validar estrictamente `enabled` (`bool`, no `int`), `format` (`"jsonl"` | `"csv"`), `max_size_mb` (`int` en `1..1024`, no `bool`) y rechazar cualquier otra clave con `E_CONFIG_INVALID` (exit 2).
  - Incluir `"telemetry"` en `_RUNTIME_TABLES` y `_BODY_KEYS` de `config_writer.py` para preservar `[runtime.telemetry]` en reescrituras de `config set/add/remove` e `init`, **sin** añadirla a `_KEY_SPECS` (así `mailquery config list` la omite y `get`/`set` la rechazan con `E_CONFIG_INVALID`).
  - `config_cli.py` NO requiere cambios (verificado por explorer-b5): `list` itera `_KEY_SPECS`, `get`/`set` usan `lookup_config_key` y rechazan con `E_CONFIG_INVALID`; `test_config_cli.py` mantiene sus 19 opciones.
  - Sizing ajustado: `config_schema.py` 741 → ≤800 (máx. +59 líneas netas). `TelemetryConfig` y su validación viven en `config_schema.py`; importar `telemetry` al cargar la configuración rompería AC-191 (import perezoso).
- Crear `src/mailquery/telemetry.py` (≤ 800 líneas, cero imports de `mailquery_plugins`, cero `sys.platform`/`platform.system()` directo, usando `_platform.py` para permisos `0600`):
  - `record_query(...) -> None`: construye el registro de 11 claves fijas (`ts`, `run_id`, `version`, `source`, `command`, `args`, `drivers`, `duration_ms`, `response_bytes`, `response_chars`, `result`) sin `ok`, `parsed_args` ni `backend`. `source` se deriva de `MAILQUERY_CALLER` (`"mcp"` si vale `mcp`, si no `"cli"`), para que M18 no tenga que editar `telemetry.py`.
  - `result` siempre incluye `exit_code`, `code` (`"OK"` o `"E_*"`), `errors` (códigos estructurados `"core:<CODE>"`, `"<driver>:<CODE>"`, `"<driver>:<CODE>|<PLUGIN_CODE>"`) y `warnings` (extraída de warnings crudos previos a `group_warnings`, deduplicada preservando orden: `"W_*"` y `"W_PLUGIN_UNAVAILABLE:<driver>:<CODE>[|<PLUGIN_CODE>]"`), más las métricas propias del comando cuando `exit_code == 0` (`search`, `new`, `show`, `attachment`, `mailboxes`, `doctor`).
  - Escritura y rotación best-effort (`0600`, rotación al superar `max_size_mb * 1_048_576` bytes en archivo no vacío, 5 respaldos `.1`..`.5`, abriendo y cerrando por evento): `queries.jsonl` (JSON Lines UTF-8) o `queries.csv` (RFC 4180 UTF-8 con `\n`, cabecera al crear/rotar/archivo vacío de 0 bytes, `args` con `shlex.join`, `drivers` unidos por `,`, `result` como JSON compacto `separators=(",",":")` en 1 columna). Cada formato toca solo su propio archivo; cualquier `OSError` se ignora silenciosamente.

## Fuera de alcance

- Cableado en `cli.py`, `cli_doctor.py`, `output.py` y `mcp_server.py` (M18).
- Documentos consumidores de UC 2 (M18).

## Ámbito de escritura

- `src/mailquery/config_schema.py`
- `src/mailquery/config.py`
- `src/mailquery/config_writer.py`
- `src/mailquery/telemetry.py` (nuevo, ≤ 800 líneas)
- `tests/test_telemetry.py` (nuevo, ≤ 1.050 líneas)
- `tests/test_config.py` (sin crecer)
- `tests/test_config_writer.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M17-telemetry-config-core.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M17.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M17-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M17-proposals.md`

## Especificación

Rangos de `docs/changes/telemetria-desarrollo.md` en `3b5b5f2`:

- `RF-119` (líneas 45–59), `RF-120` (líneas 61–77), `RNF-24` (líneas 79–89).
- `### Arquitectura y diseño de contratos` (líneas 100–145).
- `AC-192`, `AC-193`, `AC-194` (líneas 166–170).

## Puntos de entrada en código

Verificados por explorer-b5 en la punta actual (reubicar por nombre si cambió):

- `src/mailquery/config_schema.py`: `RUNTIME_KEYS` L103, `Config` L199.
- `src/mailquery/config.py`: `_parse_runtime` L285.
- `src/mailquery/config_writer.py`: `_RUNTIME_TABLES` L35, `_BODY_KEYS` L37, `_KEY_SPECS` L99.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04, D-05:** tríada de configuración `[runtime.telemetry]` + módulo autocontenido `telemetry.py`; cobertura acotada `-- <tests>`.

## Fases

**Tabla: Fases de M17**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Implementar `TelemetryConfig`, validación y preservación en `config_schema.py`, `config.py` y `config_writer.py` | ✅ |
| 2 | Implementar `src/mailquery/telemetry.py` (esquema 11 claves, JSONL/CSV, rotación × 5, best-effort) | ✅ |
| 3 | Crear `tests/test_telemetry.py` (`UT-CFG-13`, `UT-LOG-07` unitario), evidencia y cierre | ✅ |

## Pruebas

- `UT-CFG-13` en `tests/test_telemetry.py`: validación estricta de `enabled`/`format`/`max_size_mb`, rechazo de claves/tipos/rangos inválidos (`E_CONFIG_INVALID`), exclusión de `config list/get/set` y preservación en `config_writer`.
- `UT-LOG-07` (parte unitaria) en `tests/test_telemetry.py`: 11 claves en JSONL y CSV, métricas `result` de los 6 comandos, extracción de `errors` y warnings crudos con 2+ `W_PLUGIN_UNAVAILABLE`, cabecera en archivo nuevo/vacío/rotado, rotación de 5 respaldos, aislamiento entre formatos y supresión best-effort de `OSError`.
- Comando: `python3 scripts/run-test.py one tests/test_telemetry.py tests/test_config.py tests/test_config_writer.py`

## Documentación

Ninguna (M18 actualiza `docs/INTERFACES.md` y `docs/security/threat-model.md`).

## Actualizaciones de especificación

Proponer en `work/M17-proposals.md`: avance de `RC-01`, `RC-04`, `RC-05`, `RC-06`, `RC-07` de `telemetria-desarrollo.md` y alta de `UT-CFG-13` / `UT-LOG-07` en `docs/tests/cli-config.md`, `log-output.md` y `acceptance-matrix.md`.

## Puertas

- `python3 scripts/run-test.py one tests/test_telemetry.py tests/test_config.py tests/test_config_writer.py`
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m17-cov.log --include="src/mailquery/telemetry.py,src/mailquery/config_schema.py,src/mailquery/config.py,src/mailquery/config_writer.py" -- tests/test_telemetry.py tests/test_config.py tests/test_config_writer.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-5 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de que `telemetry.py` ≤ 800 líneas y no modifica `src/mailquery_plugins/*` ni `mailquery.plugins`.

## Definición de Hecho

- `[runtime.telemetry]` validado, preservado y excluido de `mailquery config`.
- `src/mailquery/telemetry.py` completo y probado en JSONL y CSV.
- Tests del ámbito y verificación de cierre en verde.

## Registro de progreso

**Tabla: Registro de progreso de M17**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-29 | 1–3 | Configuración `[runtime.telemetry]`, módulo `telemetry.py`, tests unitarios y propuestas listas. |
