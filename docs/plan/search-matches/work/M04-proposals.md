# M04 — Propuestas a documentos compartidos

M04 no escribe documentos compartidos: estas son las propuestas para que las aplique el orquestador en integración.

## 1. `docs/tests/docs-packaging.md` — quitar `[pendiente]` de `DOC-28`

En la tabla **Tabla: Casos de DOC-28**, sustituir las cuatro filas por:

```text
| .01 | P | `mailquery search --help` contiene `--matches` con el texto literal del contrato (`include a context snippet and hit count for each --text match (requires --text; not valid with --count)`). |
| .02 | P | `README.md` y `README.es.md` documentan `--matches` (`matches` en MCP), las claves `pattern`/`in`/`text`/`hits`, la incompatibilidad con `--count`/ausencia de `--text` y la pauta de evitar `show` por fila o búsquedas repetidas. |
| .03 | P | `skills/mailquery/SKILL.md` documenta `--matches` (`matches` en MCP) y la pauta de usarlo con `--text` en lugar de `show` por fila o repetir `search --text`. |
| .04 | N | Ni `README.md`, ni `README.es.md`, ni `skills/mailquery/SKILL.md` afirman que `snippet` sea la única vista previa de cuerpo en `search` (CL-06). |
```

Es decir: el único cambio es eliminar el prefijo `[pendiente] ` de `.01`–`.04`; el texto restante queda igual.

## 2. `docs/tests/acceptance-matrix.md` — `AC-139`

Añadir/actualizar la fila de `AC-139` para que apunte a los casos nuevos (respetar el formato de columnas de la matriz, que M04 no ha leído):

- AC: `AC-139`.
- Casos de prueba: `DOC-28.01`, `DOC-28.02`, `DOC-28.03`, `DOC-28.04` (`tests/test_packaging.py`).
- Estado: cubierto por M04; el resto de AC-139 (MCP `matches` y `--group-by`/`--max-bytes`) lo cubren M01–M03.

## 3. `docs/changes/search-matches.md` — Documentos consumidores

En `## Documentos consumidores` (estado actual leído en `a8addfb`), sustituir:

```text
- `README.md`: pendiente
- `README.es.md`: pendiente
- `skills/mailquery/SKILL.md`: pendiente
```

por:

```text
- `README.md`: actualizado
- `README.es.md`: actualizado
- `skills/mailquery/SKILL.md`: actualizado
```

Los demás documentos consumidores (`docs/tests/TEST-CATALOG.md`, `docs/tests/acceptance-matrix.md`, `docs/tests/search.md`, `docs/tests/mcp-server.md`, `docs/tests/docs-packaging.md`) los cierra el orquestador según sus propias propuestas/registro.

## 4. `docs/changes/search-matches.md` — verificación de `CL-06` (documentos consumidores)

Aportar como evidencia de `CL-06` (el estado final de la fila lo decide el orquestador, porque `CL-06` también cubre el PRD):

- Comando: búsqueda en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` de afirmaciones de que `snippet` es la única vista previa o forma de ver el cuerpo en `search` (patrones con `only`/`única`/`único` junto a `snippet`, `body preview`, `vista previa`).
- Resultado: sin coincidencias obsoletas.
- Texto obsoleto corregido en esta unidad: la lista de entregas de cuerpo que activan `W_HIDDEN_CONTENT` (`## Body and warnings` en `README.md` / `## Cuerpo y warnings` en `README.es.md`) solo nombraba `--fields snippet`/`--fields body` en `search`/`new`; ahora incluye `--matches` en `search`.
- Los usos restantes de `snippet` son correctos (`--fields snippet` sigue siendo el extracto de fila; `--matches` no provoca lecturas adicionales).
- Queda para el PRD: los textos de `§12.5` (`RC-04`/`RC-05`) que describan las vistas previas del cuerpo deben actualizarse en la conciliación; M04 no escribe `docs/prd/**`.
