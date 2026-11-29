# M04 — Propuestas para el orquestador

Nada de este archivo está aplicado: son cambios en documentos compartidos o de `docs/tests/`, que solo escribe el orquestador.

## Estado propuesto

- Fases 1–4 de `M04-documentacion.md` en 🟢.
- Documentación y `DOC-25` completos; gates de grupo y de estructura verdes. La suite completa del gate depende de que no haya otra suite del lote corriendo a la vez contra el `~/.mailquery` real (ver `M04-evidencia.md`).
- La unidad `docs/changes/filtros-de-exclusion.md` **no** se completa en M04: contribuye a ella sin cerrarla (la conciliación del PRD es de la fase 3).

## `docs/tests/docs-packaging.md`

- Quitar `[pendiente]` de las tres filas de `DOC-25` (`.01`, `.02` y `.03`, líneas 292–294 del archivo actual). Los tres casos están escritos y pasan.

## `docs/changes/filtros-de-exclusion.md`

- "Documentos consumidores" (líneas 195–198): marcar `actualizado` en:
  - `README.md: actualizado`
  - `README.es.md: actualizado`
  - `skills/mailquery/SKILL.md: actualizado`
  - `docs/INTERFACES.md: actualizado`
  - `docs/tests/docs-packaging.md: actualizado` (solo el grupo `DOC-25`; los demás grupos de ese archivo son de M02 y M03).
- **CL-05:** no se puede marcar todavía: `docs/tests/TEST-CATALOG.md`, `acceptance-matrix.md`, `mcp-server.md`, `outlook-data.md` y `search.md` siguen `pendiente` por M02 y M03.
- **CL-06:** el texto de los documentos consumidores ya no existe (`Repetir un flag también es AND` en `docs/INTERFACES.md` y `repeatable flags are AND` en `skills/mailquery/SKILL.md`; búsqueda con espacios normalizados: cero resultados), pero el ítem sigue abierto porque la misma fila incluye el PRD (§12.2), que se concilia en la fase 3.

## Contenido documentado (referencia para la revisión)

- `README.md` y `README.es.md`, sección `### mailquery search`: párrafo **Exclusion filters** / **Filtros de exclusión** con la lista de filtros ampliada, la repetición (se descarta el mensaje que coincide con **cualquiera** de sus valores, frente a los filtros positivos que son AND), que solo existen en `search`, los parámetros MCP `not_from` y `not_subject`, que no acotan `--text` ni `--to`/`--cc` en Windows y la recomendación de patrones de dominio o de dirección completos. Los dos README llevan el mismo contenido y su paridad la comprueba `doc_02`.
- `skills/mailquery/SKILL.md`: misma información en inglés, sustituyendo `repeatable flags are AND`.
- `docs/INTERFACES.md`: puntos 6 y 7 de decisiones técnicas, con filtros positivos y de exclusión separados y las exclusiones fuera del acotamiento de `--text`.