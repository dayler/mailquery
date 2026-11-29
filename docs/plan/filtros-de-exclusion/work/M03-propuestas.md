# M03 — Propuestas para el orquestador

Nada de este archivo está aplicado: son cambios en documentos compartidos o de `docs/tests/`, que solo escribe el orquestador.

## Estado propuesto

- Fases 1–3 de `M03-mcp.md` en 🟢.
- Milestone **completo** (tests y gates verdes, evidencia y propuestas confirmadas), pendiente de la verificación del orquestador y de la integración en la rama del lote. Sin cambios en `src/`: el generador de esquemas ya cumple AC-122.
- La unidad `docs/changes/filtros-de-exclusion.md` **no** se completa en M03: contribuye sin cerrarla (M02 y M04 siguen abiertos).

## `docs/tests/mcp-server.md`

- Quitar `[pendiente]` de las tres filas de `UT-MCP-19` (`.01`–`.03`, líneas 263–265 del archivo actual). El contenido enunciado se implementó sin desviaciones.
- Marcar `docs/tests/mcp-server.md` como `actualizado` en "Documentos consumidores" de la unidad (hoy `pendiente`, línea 205).

## `docs/changes/filtros-de-exclusion.md`

- Contribuciones de M03 (no marcar aplicadas; se aplican en la integración con M02–M04 cerrados):
  - **RC-09 (MCP).** Exposición de `not_from` y `not_subject` en `tools/list` de `search` y traducción a `--not-from`/`--not-subject` en `tools/call`, generada del parser (evidencia: UT-MCP-19.01–.03).
  - **AC-122.** Cumplido en la parte MCP; la parte de `E_USAGE` en `new`, `show`, `attachment`, `mailboxes` y `doctor` ya la cubrió `UT-CLI-21.01` (M01).
- "Documentos consumidores": `docs/tests/mcp-server.md: actualizado`.

## Aclaración opcional del AC-122 (decisión del orquestador)

- El AC dice que la llamada equivale a `mailquery search --since=2w --not-from=jira --not-subject="weekly report"`. El argv generado es `search --not-subject=weekly report --not-from=jira --since=2w`, porque `build_argv` sigue el orden en que el parser declara las opciones (`--not-subject` antes que `--not-from` y `--since`). La equivalencia se cumple (las opciones de `argparse` no dependen del orden), así que **no es necesario cambiar el AC**; si el orquestador prefiere el orden del enunciado, habría que reordenar declaraciones del subparser de `search` en `cli.py`, fuera del alcance de M03.