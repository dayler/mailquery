# Trazabilidad — search-matches

**Tabla: AC → milestone → tests → estado**

| AC | Parte | Milestone | Tests | Estado |
|---|---|---|---|---|
| AC-134 | `matches[]` en `messages[]` (macOS, Windows, plugin), orden de múltiples `--text`, sin lecturas adicionales, ausente sin `--matches` | M02 | `UT-SR-26.01`…`UT-SR-26.06` | ⚪ |
| AC-135 | Comodines envolventes e internos no codiciosos, ventana ~80/~120 en una línea con límites de palabra y `…`, `hits` exactos no solapados con acentos/combinantes/NFKD/`casefold` (`ß`, `ﬁ`) | M01, M02 | `UT-SR-25.01`…`UT-SR-25.08`, `UT-SR-26.07` | ⚪ |
| AC-136 | Clasificación `in: "quoted"` en respuestas omitidas por `strip_quoted_text`, `"body"` en texto propio y reenviados (`FW:`/marca de reenvío), invariante con/sin `--keep-quoted` | M01, M02 | `UT-SR-25.09`…`UT-SR-25.12`, `UT-SR-26.08` | ⚪ |
| AC-137 | Modos de URL (`neutralize`, `keep`, `strip`, `--strip-links`) en `matches[].text`, URLs sin partir en bordes, `W_HIDDEN_CONTENT` y señales A5 (incluidas coincidencias en texto citado) | M01, M02 | `UT-SR-25.13`…`UT-SR-25.15`, `UT-SR-27.01`…`UT-SR-27.04` | ⚪ |
| AC-138 | Validación previa `E_USAGE` (exit 2) sin abrir store (`--matches` sin `--text`, `--text` vacío/invisible, `--matches --count`), rechazo en otros subcomandos, rechazo de `--fields match`/`matches`, `--fields all` no incluye `matches` | M02 | `UT-SR-28.01`…`UT-SR-28.07` | ⚪ |
| AC-139 | `--group-by` + `--matches` y `--max-bytes` + `--matches` | M02 | `UT-SR-27.05`…`UT-SR-27.06` | ⚪ |
| AC-139 | MCP `tools/list` (`matches: boolean` solo en `search`) y `tools/call` equivalente a CLI | M03 | `UT-MCP-21.01`…`UT-MCP-21.05` | ⚪ |
| AC-139 | `search --help`, `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan `--matches` (`matches` en MCP) y su pauta de uso | M04 | `DOC-27.01`…`DOC-27.04` | ⚪ |
