# Revisión M17 — Pass A (código/tests/ACs)

**Veredicto:** APPROVE — sin issues bloqueantes.

**Alcance revisado:** `git diff 7735f83..d980a64` = 8 archivos, +1325/−2 (base real `7735f83`, padre de `d980a64`). La punta de `batch-5` avanzó después con 3 commits del orquestador (`3547a80`, `7c504b6`, `9a684e5`) que tocan `execution-log.jsonl`, el brief M18 y `telemetria-desarrollo.md`; ninguno pertenece a M17. El diff de M17 no modifica documentos compartidos. `git diff --check` limpio.

## AC-192 — validación, exclusión y preservación

- `_parse_telemetry` (`config_schema.py`): clave desconocida → `_unknown_key` (`E_CONFIG_INVALID`); `enabled` exige `isinstance(bool)`; `format` restringido a `TELEMETRY_FORMATS`; `max_size_mb` vía `_parse_int` que rechaza `bool`, no-entero y rango `1..1024`. `[runtime] telemetry = 1` (no tabla) → `E_CONFIG_INVALID`.
- `config_writer._KEY_SPECS` intacto (19 entradas, sin telemetría); `_RUNTIME_TABLES` += `"telemetry"` y `_BODY_KEYS["runtime.telemetry"]`. `config list --json` mantiene 19 opciones; `get/set runtime.telemetry.*` → exit 2 `E_CONFIG_INVALID` sin escribir; reescrituras preservan `[runtime.telemetry]` en orden y una sección inválida no reescribe. Verificado por `test_ut_cfg_13_01..06`.

## AC-193 — JSONL 11 claves

- `record_query` emite exactamente 11 claves (`ts`, `run_id`, `version`, `source`, `command`, `args`, `drivers`, `duration_ms`, `response_bytes`, `response_chars`, `result`), sin `ok`/`backend`/`parsed_args`. `source` deriva de `MAILQUERY_CALLER == "mcp"`. `result` = `exit_code` + `code` (`"OK"`/`"E_*"`) + `errors` estructurados (`core:<C>`, `<driver>:<C>`, `<driver>:<C>|<P>`) + `warnings` deduplicadas en orden (2+ `W_PLUGIN_UNAVAILABLE` sin pérdida) + métricas de los 6 comandos solo en éxito. `response_bytes`/`response_chars` exactos (incluido `\n`). Verificado por `test_ut_log_07_01..18`.

## AC-194 — CSV RFC 4180 y rotación

- `args` con `shlex.join`, `drivers` unidos por `,`, `result` JSON compacto `separators=(",",":")` en 1 columna, terminador `\n` sin `\r`, cabecera de 11 columnas al crear/vacío/rotar. Rotación ×5 (`.1`..`.5`), umbral estrictamente mayor, sin rotar vacío; `OSError` silenciado (try en `record_query`). Aislamiento entre formatos. Verificado por `test_ut_log_07_20..23`, `30..33`, `40..44`.

## Autocontenido y límites

- `telemetry.py` (378 ≤ 800): 0 imports de `mailquery_plugins`, 0 `sys.platform`/`platform.system()`, permisos `0600`/`0700` vía `_platform.fchmod_private`/`chmod_private_dir`.
- `config.py` NO importa `mailquery.telemetry` (solo reexporta `TelemetryConfig`/`TELEMETRY_KEYS`/`TELEMETRY_FORMATS` desde `config_schema`): AC-191 perezoso intacto.
- Límites: `config_schema.py` 781 ≤ 800 (+40 neto, presupuesto +59); `test_telemetry.py` 763 ≤ 1050; `test_config.py` 1662 y `test_config_writer.py` 427 sin crecer. Sin líneas > 120 (verificado); anidamiento ≤ 4 (`verify-milestone.py` PASS).

## No enmascarar

- Sin `skip`/`expectedFailure` en `test_telemetry.py`; aserciones estrictas (no debilitadas). Comentarios de `src/` sin citas de planes/IDs; tests citan `UT-CFG-13`/`UT-LOG-07` y ACs (permitido).

## Observaciones no bloqueantes

- `_command_metrics` para `doctor` cuenta `ok: false` en `checks` y `plugins[*].checks` sin filtrar (alineado con handoff M18). El contrato `record_query` de `work/M17-handoff.md` coincide con la firma real.
