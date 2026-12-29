# Handoff M18 — cableado perezoso CLI/MCP, AST y documentos UC 2

## Hecho

- `src/mailquery/telemetry_hooks.py` (nuevo, 184 líneas): hooks `start`, `doctor_start`, `watch`, `success`, `failure` y `doctor_finish`; guard `if config.telemetry.enabled:` antes de importar `mailquery.telemetry`; solo stdlib en nivel superior.
- `src/mailquery/cli.py` (1943 líneas, sin crecer): contexto perezoso, captura del `str` de `write_json`/`mailboxes --text`, `watch` de sesiones para warnings crudos y fallos, registro de errores y éxitos post-config.
- `src/mailquery/cli_doctor.py` (783 líneas, +0): `run_doctor` recibe `argv`, `_doctor_log_settings` recibe el registro; `_emit_doctor_report` devuelve el texto; `close_logging_handlers` usa `close_logging()` y restablece el `run_id`.
- `src/mailquery/output.py` (1915 líneas, sin crecer): `write_json` devuelve la línea exacta escrita, sin doble serialización.
- `src/mailquery/mcp_server.py`: `SubprocessToolRunner.run()` añade `MAILQUERY_CALLER=mcp` al entorno del hijo.
- `tests/test_telemetry.py` (1048 líneas): UT-LOG-07 e2e (.50–.54), incluidas MCP/env hijo y surface checks.
- `tests/test_architecture.py`: UT-BE-06.05–.06 (frontera perezosa de telemetría, versión `3.0.0a9` y límites de los módulos nuevos).
- `tests/test_output.py`: assertions del retorno de `write_json`.
- `tests/test_mcp_server.py`: aserción de entorno del hijo actualizada sin crecer.
- `docs/INTERFACES.md` y `docs/security/threat-model.md`: documentación de telemetría del núcleo y riesgo aceptado.
- `work/M18-proposals.md`: propuestas RC-01…RC-11, catálogos y matriz.

## Puertas

- `one` (test_telemetry/test_architecture/test_output/test_mcp_server): 155 tests OK.
- Suite completa y cov global: ver `evidencia/M18.md` y logs en `/tmp/mplan-plugins-agnosticos-y-telemetria/m18-{suite,cov}.log`.
- `verify-milestone.py --base feature/plugins-agnosticos-y-telemetria-batch-5`: PASS (ver evidencia).

## Pendiente / siguiente

- Orquestador/scribe: absorber `work/M18-proposals.md` (estado UC 2, RC-01…RC-11, `docs/tests/log-output.md`, `acceptance-matrix.md`, `TEST-CATALOG.md`) y conciliar en lote 5.
- Fallos abiertos: ninguno.
