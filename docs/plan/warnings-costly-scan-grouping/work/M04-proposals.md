# Propuestas M04 — documentos compartidos

Solo el orquestador aplica estos cambios.

## `docs/changes/warnings-costly-scan-grouping.md`

En "Documentos consumidores", marcar como `actualizado`:

- `README.md`
- `README.es.md`
- `skills/mailquery/SKILL.md`

`docs/tests/TEST-CATALOG.md`, `docs/tests/acceptance-matrix.md`, `docs/tests/search.md` y
`docs/tests/log-output.md` siguen pendientes de las demás unidades.

## `docs/tests/docs-packaging.md`

El archivo tiene 334 líneas antes de esta propuesta (tope 300). Aplicar la regla de
partición del `TEST-CATALOG.md` antes de añadir el grupo. Partición sugerida: mover
`DOC-26` a `DOC-28` (documentación de opciones de `search` y consumidores) a
`docs/tests/docs-consumers.md`, dejar `docs-packaging.md` con los grupos de empaquetado
y añadir allí `DOC-29`. Sin partir, el archivo quedaría en ~344 líneas.

**Grupo propuesto:**

```markdown
#### DOC-29 — Documentación de `W_COSTLY_SCAN` y agrupación de warnings

Requisitos: RF-99, RF-100, AC-145 · Archivo: `tests/test_warnings_docs.py`

**Tabla: Casos de DOC-29**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` documenta `W_COSTLY_SCAN` (umbrales 150 y 3000 ms, búsqueda plana, `--group-by` y `--count`, sin estado ni configuración) y el formato `W_CODE (<N>):` para `N >= 2`, incluidos `W_ATTACHMENT_ACTIVE_CONTENT` y `W_STORE_EXCLUDED`, sin afirmar una entrada separada por mensaje repetido. |
| .02 | P | `README.es.md` documenta el mismo contenido en español y mantiene paridad con `README.md` en los códigos y el formato agrupado. |
| .03 | P | `skills/mailquery/SKILL.md` documenta `W_COSTLY_SCAN` (filtrar los resultados recibidos o usar `show`) y el formato `W_CODE (<N>):`. |
```

## `docs/tests/acceptance-matrix.md`

Añadir la fila que falta:

```markdown
| AC-145 | `mailquery --compact` y el servidor MCP devuelven los mismos `warnings[]` con `W_COSTLY_SCAN` y warnings agrupados que la CLI estándar; `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan `W_COSTLY_SCAN` y el formato agrupado | DOC-29.01–.03 (parte documental; completa con las pruebas de paridad `--compact`/MCP) | — |
```

## `docs/tests/TEST-CATALOG.md`

En la tabla de prefijos, fila `DOC`, añadir `tests/test_warnings_docs.py` a la
columna **Archivo**.

## Verificación de `CL-06`

Los tres documentos consumidores editados ya no contienen las frases obsoletas:
`only scope warnings` / `solo los warnings de alcance`, `one per delivered
attachment` / `uno por adjunto` ni afirmaciones equivalentes de una entrada
separada por mensaje repetido. La evidencia lista las búsquedas realizadas.

## Pendiente para el orquestador

- Partir `docs/tests/docs-packaging.md` antes de añadir `DOC-29`.
- Aplicar las marcas de estado de las RC en el cierre, no ahora.