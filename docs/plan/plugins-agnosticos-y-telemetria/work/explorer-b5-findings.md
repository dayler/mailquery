# Hallazgos pre-oleada lote 5 (explorer-b5)

- **Rol:** explorer de solo lectura (sin cambios en `src/`, `tests/` ni docs compartidos; sin suites; packaging sí por brief).
- **Rama/punta:** `feature/plugins-agnosticos-y-telemetria-batch-5` @ `c5b4c8b`.

## Preflight (base `feature/plugins-agnosticos-y-telemetria-batch-5`)
- **wave 12 (M17):** PASS; entry_points 3/3 files exist, 5/5 symbols verified; next_free_ids `RF-113, AC-191, UT-08, PKG-05`.
- **wave 13 (M18):** WARN; entry_points 4/4 files exist, 4/5 symbols verified (`_run_doctor` not found in `src/mailquery/cli_doctor.py`); legacy_over_limit `src/mailquery/cli.py=1943`, `src/mailquery/output.py=1915`; next_free_ids `RF-113, AC-191, UT-08, PKG-05`.

## Entry points reales
- M17 OK: `config_schema.RUNTIME_KEYS` (L103) / `Config` (L199); `config._parse_runtime` (L285); `config_writer._RUNTIME_TABLES` (L35) / `_BODY_KEYS` (L37) / `_KEY_SPECS` (L99).
- M18: `output.write_json` L1907 hoy `-> None` (debe pasar a `-> str`); `mcp_server.SubprocessToolRunner.run` L98 (env en L108); `cli._run_command` L1164 y `_report_error` L1835; **`cli_doctor.run_doctor` L110 (llamado en `cli.py:805`); no existe `_run_doctor`**.

## IDs
- **UT-CFG-12 ocupado** en `docs/tests/cli-config.md:417` → `tests/test_config_cli_unit.py` (casos .01–.15). Siguiente libre: **UT-CFG-13** (libre). El brief M17 (L75/L79/L89) y `TRAZABILIDAD.md` (AC-192) dicen UT-CFG-12 → corregir a UT-CFG-13.
- **UT-LOG-07 libre** (último activo UT-LOG-06). **UT-BE-06 existe** (`docs/tests/state-backends.md:50`, `tests/test_architecture.py`) → ampliar, no crear.

## Sizing (wc -l real en c5b4c8b)

| Fichero | Actual | Regla/tope | Observación |
|---|---:|---:|---|
| `src/mailquery/cli.py` | 1943 | sin crecer | >800; 4 returns de error post-config (L1196,1211,1290,1305), éxito L1334/L1361, salida L1310–1317 |
| `src/mailquery/output.py` | 1915 | sin crecer | >800; `write_json` L1907 debe devolver `str` |
| `src/mailquery/cli_doctor.py` | 783 | ≤800 | solo +17 líneas; `_emit_doctor_report` L141 debe devolver `str` |
| `src/mailquery/config_schema.py` | 741 | ≤800 | +59 líneas |
| `src/mailquery/config.py` | 658 | ≤800 | +142 líneas |
| `src/mailquery/config_writer.py` | 628 | ≤800 | +172 líneas |
| `src/mailquery/mcp_server.py` | 611 | ≤800 | margen amplio |
| `tests/test_config.py` | 1662 | sin crecer (>1050) | no añadir casos nuevos aquí |
| `tests/test_mcp_server.py` | 1976 | sin crecer (>1050) | no añadir asserts nuevos aquí |
| `tests/test_architecture.py` | 204 | ≤1050 | margen |
| `tests/test_output.py` | 109 | ≤1050 | margen |
| `tests/test_config_writer.py` | 427 | ≤1050 | margen |

## Gaps y recomendaciones — M17
- **ID:** reemplazar UT-CFG-12 por UT-CFG-13 en brief (L75/L79/L89); proponer corrección de `TRAZABILIDAD.md` AC-192.
- **Sin cambio en `config_cli.py`:** `list` itera `CONFIG_KEYS` (`_KEY_SPECS`) y `get/set` usan `lookup_config_key`, que lanza `E_CONFIG_INVALID` si no está en `_KEY_SPECS`; `tests/test_config_cli.py:131` espera 19 opciones y sigue siendo 19 al excluir telemetría. Scope M17 suficiente.
- **Sizing:** `config_schema.py` solo tiene +59 líneas; mantener `TelemetryConfig`/validación en `config_schema.py` (importar telemetry al cargar config rompería AC-191). Vigilar desborde.
- **Gap de contrato:** el brief no dice de dónde sale `source`; especificar que `record_query` lee `os.environ.get("MAILQUERY_CALLER")` en la llamada (`"mcp"` si es `mcp`, si no `"cli"`). Si no, M18 tendría que editar `telemetry.py` (fuera de su scope).
- Primitivas disponibles: `_platform.chmod_private_file/chmod_private_dir/fchmod_private`; patrón de logs en `logging_setup.py:106–108`.
- Baseline sin exposición: 0 hits de `runtime.telemetry|queries.jsonl|queries.csv` en `README.md`, `README.es.md`, `SKILL.md`, `config.example.toml`, `docs/INTERFACES.md`, `docs/security/threat-model.md`.

## Gaps y recomendaciones — M18
- **Entry point:** corregir `_run_doctor` → `run_doctor` en brief/alcance (también aparece `_run_doctor` en el spec L106/L118; proponer ajuste).
- **Scope:** `src/mailquery/telemetry.py` no está en el ámbito de escritura aunque el alcance permite delegar helper ahí → añadirlo.
- **Bloqueo estructural de sizing:** el guard/hook en `cli.py` debe cubrir 4 returns de error post-config (L1196,1211,1290,1305) + 2 de éxito (L1334,L1361) y capturar la salida (L1310–1317) manteniendo `cli.py` sin crecer; `cli_doctor.py` solo admite +17 líneas (hook de doctor + `_emit_doctor_report` devolviendo `str`). Recomendación: añadir al scope un módulo pequeño siempre importable (p. ej. `src/mailquery/telemetry_hooks.py`) que contenga `if config.telemetry.enabled:` + import perezoso de `mailquery.telemetry` + llamada; `cli.py` sustituye líneas existentes (`_report_error`/`write_json`) sin crecer y `cli_doctor.py` llama al helper. No evaluar el guard importando telemetry arriba en `cli.py` (rompe AC-191).
- **Warnings crudos:** `group_warnings` corre dentro de `output.build_success_envelope` (`output.py:1885`); `payload["warnings"]` aún es crudo en `cli.py:1335` y antes de `_success_payload`/render de doctor. El hook debe recibir la lista cruda capturada antes de agrupar (en errores: `session.warnings`/`run.warnings`). Sin scope extra.
- **Tests:** `test_mcp_server.py` está sobre 1050 y no puede crecer; cualquier assert nuevo de `MAILQUERY_CALLER=mcp` va en `tests/test_telemetry.py` o en línea existente.
- **Split recomendado:** no dividir milestones; revisar briefs M17/M18 (IDs, símbolo, scopes, módulo de hooks) antes de lanzar.

## Packaging (checkout principal, sin editar)
- Checkout `/Users/dayler/dev/github/mailquery`, rama `feature/plugins-agnosticos-y-telemetria` @ `57e1d69`, `__version__ = "3.0.0a9"`.
- `python3 scripts/run-test.py one tests/test_packaging.py`: exit 0, `Ran 38 tests in 0.360s`, `OK`; **38/38 OK, 0 skipped** (ningún skip condicional). Log: `/tmp/mplan-plugins-agnosticos-y-telemetria/explorer-b5-packaging.log`.
