# Handoff M02

- **Estado:** implementación y tests del ámbito completados; puerta de suite con un fallo fuera de alcance.
- **Hecho:**
  - `group_warnings()` conectado en `build_success_envelope()` después de `sanitize_text()`, con `attachments=merged.get("attachments")`; `src/mailquery/output.py` en 1915 líneas (sin crecimiento).
  - Aserciones legadas actualizadas en `tests/test_active_content.py`, `tests/test_content_wiring.py`, `tests/test_outlook.py` y `tests/test_cli.py`; `tests/test_search.py` no necesitó cambios.
  - Evidencia en `evidence/M02.md`; propuestas de catálogo en `work/M02-proposals.md`.
- **Pendiente (fuera del ámbito de escritura):**
  - `tests/test_multidriver.py`, clase `PluginWarningUidTest`, `UT-MD-09.02` (líneas 1205-1210). La respuesta emite `W_EMLX_MISSING (2): graph:P1, apple_mail:83170`; la aserción de `body_warning_search` sigue esperando el aviso individual `W_EMLX_MISSING: no .emlx file for uid graph:P1`.
  - Decisión del orquestador: ampliar el ámbito de M02 para editar ese test o corregirlo en la integración.
- **Siguiente comando (tras autorizar el archivo):**
  - `/Users/dayler/dev/github/mailquery/.venv/bin/python -B -m unittest tests.test_multidriver.PluginWarningUidTest`
  - `python3 scripts/run-test.py suite /tmp/mq-plan-logs/warnings-costly-scan-grouping/m02-suite.log`
- **Fallos abiertos:** `UT-MD-09.02`; los 14 fallos + 2 errores de `test_smoke.py` son de la línea base (`E_PERMISSION`).