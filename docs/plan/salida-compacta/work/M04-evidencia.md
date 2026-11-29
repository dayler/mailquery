# Evidencia cruda — M04 (documentación)

- **Commit base:** `3bd0c2b` (lote 1 con M01, M02 y M03). **Rama:** `feature/salida-compacta-m04`.
- **Grupos solos:** `-k doc_22 -k doc_14 -k doc_15` → `Ran 26 tests`, `OK`; `tests.test_integration` → 94 tests, `OK`.
- **`git diff --check`:** limpio. **Alcance:** `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`, `tests/test_integration.py` (solo grupo `DOC-23`).
- **Cambios:** opciones globales de los README con `--compact` y su párrafo (una sola línea, sin sangría, antes del subcomando, sin efecto en texto ni en `mcp serve`), `mailbox` como `"<etiqueta>/<path>"` en filas y en `--group-by mailbox`, salida compacta automática en `mcp serve` sin parámetro `compact`, y `dumps_json`/`write_json(..., compact=False)` en `docs/INTERFACES.md`.
- **Tests nuevos:** `DOC-23.01`–`.02` (AC-75, RF-73, RF-87, RF-92, RF-93).
- **Textos obsoletos de `CL-06`:** ninguno en `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md` ni las recetas (`"mailbox": {"account":`, `{"account": <cuenta>, "path": <ruta>}`, `returns the same JSON as the CLI`).
- **Paridad de los README:** las mismas secciones y ejemplos en inglés y en español.
