# Trazabilidad — `search-text-any`

**Tabla: AC → milestone → tests → estado**

| AC | Parte cubierta | Milestone | Tests | Estado |
|---|---|---|---|---|
| AC-129 | `--text-any` OR en una sola pasada (`scan.mode == "text"`, ≤ 1 lectura por candidato), subcadena/comodines, insensible a mayúsculas/acentos, A2/A3, en Apple Mail, Outlook (doble) y plugin | M01 | `UT-SR-25.01`, `UT-SR-25.02`, `UT-SR-25.03`, `UT-SR-25.04` (`tests/test_search_text_any.py`) | ⚪ |
| AC-130 | Combinación `--text` (AND) + `--text-any` (OR); coherencia con `--count`, `--group-by`, `--limit`, `--max-bytes` y deduplicación | M01 | `UT-SR-25.05`, `UT-SR-25.06`, `UT-SR-25.07` (`tests/test_search_text_any.py`) | ⚪ |
| AC-131 | Valores vacíos, solo espacios o invisibles (U+200B) ignorados sin leer cuerpos (`scan.mode == "metadata"`); vacío + válido filtra por el válido; cuerpo no disponible/no legible no coincide | M01 | `UT-SR-25.08`, `UT-SR-25.09`, `UT-SR-25.10` (`tests/test_search_text_any.py`) | ⚪ |
| AC-132 | Límite `[search].max_scan`: `E_SCAN_TOO_LARGE` (exit 4) nombrando `--text-any` (y `--text`/`--to`/`--cc` si aplican) sin leer cuerpos; exclusiones `--not-from`/`--not-subject` no cuentan ni se leen | M01 | `UT-SR-25.11`, `UT-SR-25.12`, `UT-SR-25.13` (`tests/test_search_text_any.py`) | ⚪ |
| AC-133 | `E_USAGE` (exit 2) en `new`, `show`, `attachment`, `mailboxes`, `doctor`; `tools/list` expone `text_any` (`array` de `string` con texto literal) solo en `search`; `tools/call` y `build_argv` equivalentes; `search --help` documenta `--text-any`, ejemplo combinado y pauta anti-inflado | M02 | `UT-MCP-21.01`, `UT-MCP-21.02`, `UT-MCP-21.03`, `UT-MCP-21.04`, `UT-MCP-21.05` (`tests/test_mcp_text_any.py`) | ⚪ |
| AC-133 | `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan `--text-any` (`text_any` en MCP), pauta anti-inflado de contexto y sin textos obsoletos (`CL-06`) | M03 | `DOC-27.01`, `DOC-27.02`, `DOC-27.03`, `DOC-27.04` (`tests/test_packaging.py`) | ⚪ |
