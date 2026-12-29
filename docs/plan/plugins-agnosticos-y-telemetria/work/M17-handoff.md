# Handoff M17 — `[runtime.telemetry]` y `src/mailquery/telemetry.py`

M17 queda **verde** en sus puertas (`one`, `cov` acotada y `verify-milestone.py` PASS) en la rama `feature/plugins-agnosticos-y-telemetria-m17`, base `7735f83`. Sin cambios fuera de ámbito.

## 1. Hecho

- `src/mailquery/config_schema.py`: `TELEMETRY_KEYS`, `TELEMETRY_FORMATS`, dataclass `TelemetryConfig(enabled=False, format="jsonl", max_size_mb=10)`, campo `Config.telemetry`, `"telemetry"` en `RUNTIME_KEYS` y `_parse_telemetry` estricto (`E_CONFIG_INVALID` para claves desconocidas, `enabled` no booleano, `format` fuera de `jsonl`/`csv`, `max_size_mb` no entero/booleano/fuera de `1..1024`).
- `src/mailquery/config.py`: reexporta `TelemetryConfig`, `TELEMETRY_KEYS` y `TELEMETRY_FORMATS`; no importa `mailquery.telemetry` (import perezoso intacto).
- `src/mailquery/config_writer.py`: `"telemetry"` en `_RUNTIME_TABLES` y `_BODY_KEYS["runtime.telemetry"]`; `_KEY_SPECS`/`CONFIG_KEYS` sin cambios (19 opciones; `config list` omite y `get`/`set` fallan con `E_CONFIG_INVALID`). `config_cli.py` no se tocó.
- `src/mailquery/telemetry.py` (378 líneas): construye el evento de 11 claves y escribe/rota en `~/.mailquery/logs/queries.jsonl` o `queries.csv` (`0600`, directorio `0700`, 5 respaldos, apertura/cierre por evento, `OSError` silenciado). `source` se deriva dentro de `record_query` de `MAILQUERY_CALLER == "mcp"`; `run_id` de `current_run_id()`; `version` de `mailquery.__version__`. Sin imports de `mailquery_plugins`, sin `sys.platform`/`platform.system()`.
- `tests/test_telemetry.py` (763 líneas): UT-CFG-13 (validación, exclusión CLI real `config list/get/set`, preservación en `config_writer`) y parte unitaria de UT-LOG-07 (JSONL/CSV, métricas de 6 comandos, errores/warnings estructurados, rotación ×5, cabecera, aislamiento, best-effort). `test_config.py` y `test_config_writer.py` sin cambios.

## 2. Contrato de llamada para M18 (`record_query`)

```python
from mailquery.telemetry import record_query
record_query(
    home=home_path,                 # Path: se usa home / "logs"
    command=command,                # search|new|show|attachment|mailboxes|doctor
    args=raw_argv,                  # list[str] sin nombre de programa
    drivers=drivers,                # orden de config/uid; se deduplica aquí
    duration_ms=duration_ms,        # int
    stdout_text=stdout_text,        # str EXACTO escrito a stdout (incluye "\n")
    exit_code=exit_code,            # int
    code=code,                      # "OK" o "E_*"; en error si falta usa payload["code"]
    errors=errors,                  # líneas crudas del sobre ("core [E_X]: ...", ...) o errores
    warnings=raw_warnings,          # OBLIGATORIO antes de group_warnings; no pasar agrupados
    payload=payload,                # payload del comando en éxito (para métricas)
    telemetry=config.telemetry,     # TelemetryConfig con format y max_size_mb
) -> None
```

Notas para el cableado:
- El guard `if config.telemetry.enabled:` y el import perezoso de `mailquery.telemetry` deben estar en el caller; `record_query` no se llama con `enabled = false`.
- `warnings` debe ser la lista cruda (p. ej. `payload.get("warnings")` antes de `build_success_envelope`/`group_warnings`); con warnings agrupados se perderían los detalles de 2+ `W_PLUGIN_UNAVAILABLE`.
- En éxito `payload` es el payload del comando (search/new/show/attachment/mailboxes) o el cuerpo de doctor con `checks` y `plugins` **sin filtrar** (para contar todos los `ok: false` también con `--failures`). En error no se usan métricas.
- `errors` admite también el sobre de error en `payload["errors"]` como fallback si no se pasa `errors`.
- `stdout_text` debe ser la cadena ya serializada devuelta por `write_json`/`_report_error` o el texto renderizado (`mailboxes --text`, `doctor`), nunca re-serializar.
- No cambiar la firma ni el módulo en M18: el helper de hooks decide el guard; `telemetry.py` ya deriva `source`.

## 3. Puertas ejecutadas

- `python3 scripts/run-test.py one tests/test_telemetry.py tests/test_config.py tests/test_config_writer.py` → 145 tests OK, 0 skip; log `/tmp/mplan-plugins-agnosticos-y-telemetria/m17-one.log`.
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m17-cov.log --include="src/mailquery/telemetry.py,src/mailquery/config_schema.py,src/mailquery/config.py,src/mailquery/config_writer.py" -- tests/test_telemetry.py tests/test_config.py tests/test_config_writer.py` → 145 OK; total 95.6% (`telemetry.py` 99.7%, `config_schema.py` 97.6%, `config_writer.py` 96.6%, `config.py` 87.7%).
- `verify-milestone.py --base feature/plugins-agnosticos-y-telemetria-batch-5 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 --evidence docs/plan/plugins-agnosticos-y-telemetria/evidencia/M17.md --evidence-max-lines 35 --proposals docs/plan/plugins-agnosticos-y-telemetria/work/M17-proposals.md` → PASS.

## 4. Pendiente / siguiente

- M18: cableado perezoso en `cli.py`, `cli_doctor.py`, `output.py` y `mcp_server.py` (helper/hooks fuera de `telemetry.py` si hace falta para no crecer `cli.py`), ampliación e2e de `tests/test_telemetry.py`, test AST en `tests/test_architecture.py` y documentos consumidores (UC 2).
- Scribe: absorber `work/M17-proposals.md` (avance RC-01/04/05/06/07 del spec, alta UT-CFG-13/UT-LOG-07 en `cli-config.md`/`log-output.md`/`acceptance-matrix.md`/`TEST-CATALOG.md`).
- Fallos abiertos: ninguno. Suite completa no ejecutada (reservada a M16/M18).
