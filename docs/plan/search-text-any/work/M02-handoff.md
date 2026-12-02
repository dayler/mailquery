# Handoff — M02 (CLI `--text-any`, ayuda y MCP `text_any`)

**Estado propuesto:** done.

## Hecho

- `src/mailquery/cli_help.py` creado; `_SEARCH_EPILOG` movido desde
  `src/mailquery/cli.py` (que lo re-exporta) y actualizado con la semántica OR de
  `--text-any`, la excepción a la regla AND, el ejemplo combinado con `--since
  2mo` y la guía anti-inflado en `Notes:`.
- `--text-any` (`append`, `metavar=PATTERN`, texto literal de la especificación)
  añadido solo al parser de `search`; `--text` referencia `--text-any`;
  `_build_filters()` pasa `text_any=tuple(args.text_any or ())`.
- `SERVER_INSTRUCTIONS` de `src/mailquery/mcp_server.py` documenta `text_any` y
  la guía anti-inflado; `tool_definitions()` y `build_argv()` derivan `text_any`
  sin cambios.
- `tests/test_mcp_text_any.py` con `UT-MCP-21.01`…`UT-MCP-21.05`; dos fragmentos
  de `tests/test_cli.py` actualizados in-place sin cambiar el total de líneas.
- Compuerta final verde: suite 2035 tests / `OK (skipped=9)`, cobertura total
  93.0 %, `git diff --check` limpio, todos los topes de líneas respetados.

## Pendiente

- El orquestador debe aplicar `docs/plan/search-text-any/work/M02-proposals.md`
  en los documentos compartidos e integrar la rama.
- Completar la fila de progreso del brief (hecha en el commit de cierre) y
  reconciliar el estado de `RC-*`/`AC-133` con M03.

## Siguiente comando

`git log --oneline feature/search-text-any-batch-1..feature/search-text-any-m02`
para revisar los commits, y luego la integración habitual del orquestador.

## Fallos abiertos

Ninguno. No hay fallos conocidos ni saltos atribuibles a este milestone; los
saltos 8/9 son los smoke tests dependientes del buzón local real.
