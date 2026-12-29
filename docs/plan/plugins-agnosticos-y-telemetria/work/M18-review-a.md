# Review M18 — Pass A (código / tests / ACs)

**Veredicto: APPROVE** — sin issues bloqueantes.

- **Base verificada:** `71f91c8` → HEAD `9761486`; 15 archivos, +798/−72, coinciden con el encargo. Worktree limpio.
- **Alcance respetado:** sin cambios en `src/mailquery/plugins/*` ni `src/mailquery_plugins/*`; `docs/changes/` y `docs/prd/` intactos.

## Verificación por AC

- **AC-191 (coste cero `enabled=false`):** OK. `telemetry_hooks.py` solo importa stdlib arriba (`time`, `collections.abc`, `pathlib`, `typing`); `start`/`doctor_start` devuelven `None` antes de importar telemetría, leer `MAILQUERY_CALLER`, medir o crear archivos. Import perezoso `from mailquery.telemetry import record_query` solo en `_write`. `cli.py` importa `telemetry_hooks` (no `telemetry`); `config.py` no importa telemetría. UT-LOG-07.50 lo valida en subproceso (`mailquery.telemetry` fuera de `sys.modules`, `MAILQUERY_CALLER` protegido, sin `queries.*`).
- **AC-192 (sin exposición):** OK. `SKILL.md` y `docs/config.example.toml` sin la palabra `telemetry`; `README.md`/`README.es.md` sin `runtime.telemetry` (grep confirmado). Exclusiones (`init`, `config`, `skill`, `mcp install`, padre `mcp serve`, fallos pre-config) cubiertas en UT-LOG-07.54.
- **AC-193/194 (e2e JSONL/CSV):** OK. `write_json` devuelve la línea exacta escrita (`print(line := serialize_json_line(...), end="", flush=True)`), sin doble serialización; `cli.py` reutiliza ese `str` (`write_json`/`mailboxes --text`/`doctor`). `warnings` pasan crudos pre-`group_warnings` (`payload.get("warnings")` en éxito; `session.warnings`+`error.failures` en error); `_structured_warnings` no reagrupa. `_current_run_id` se restablece a `"-"` en `close_logging()` delegado por `close_logging_handlers()`.
- **AC-195 (`source: mcp`):** OK. `SubprocessToolRunner.run()` inyecta `MAILQUERY_CALLER=mcp` al env del hijo; best-effort `OSError` en `telemetry.py` (`record_query`/escritura). Assert nuevo en `tests/test_telemetry.py`; `test_mcp_server.py` solo actualiza la aserción de env (1976 líneas, sin crecer).
- **AC-196 (UT-BE-06 extendido):** OK. `test_architecture.py` amplía UT-BE-06 con `.05` (frontera AST perezosa de `telemetry.py`/`telemetry_hooks.py`) y `.06` (`__version__ == "3.0.0a9"` + límites). `__version__` intacto (`src/mailquery/__init__.py:11`); plugins sin cambios.

## Límites (verificados)

| Archivo | base | head | límite |
|---|---|---|---|
| `cli.py` | 1943 | 1943 | sin crecer ✓ |
| `output.py` | 1915 | 1915 | sin crecer ✓ |
| `cli_doctor.py` | 783 | 783 | +0 ≤ +17 ✓ |
| `telemetry_hooks.py` | — | 184 | ≤800 ✓ |
| `test_telemetry.py` | 763 | 1048 | ≤1050 ✓ |
| `test_mcp_server.py` | 1976 | 1976 | sin crecer ✓ |
| `test_architecture.py` | 204 | 275 | ≤1050 ✓ |
| `test_output.py` | 109 | 112 | ≤1050 ✓ |

Sin líneas >120 chars; `verify-milestone.py` PASS; `git diff --check` limpio; sin citas prohibidas en comentarios `src/`.

## Known failures / no masking

`test_doc_15_08` (reconciliation) y `test_doc_15_10` (consumers) leen solo `docs/changes/*.md` (unidades de cambio) y `docs/prd/`. M18 no toca ninguno de ambos; `arquitectura-plugins-agnostica.md` (UC1) está en `implementado` con filas RC y documentos consumidores `pendiente` (estado del cierre del lote 4). Son fallos preexistentes en la base `71f91c8`, no alterados ni enmascarados por M18; la conciliación `reconcile-uc1` los resuelve.

## No blocking

- Sin skips nuevos ni aserciones debilitadas (solo la aserción de env de `test_mcp_server.py` realineada, y reformateo cosmético de 1 línea en `setUp` de `test_telemetry.py`).
- Evidencia compacta (13 ≤ 35 líneas); propuestas de shared docs delegadas correctamente al orquestador/scribe.
