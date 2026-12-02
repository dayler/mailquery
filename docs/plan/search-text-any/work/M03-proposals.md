# M03 — Propuestas de documentos compartidos

Documentos de solo lectura para este milestone (`REGLAS.md`). Las propuestas se
aplican en la conciliación del orquestador.

## `docs/changes/search-text-any.md`

### `## Documentos consumidores`

Cambiar a `actualizado` las tres entradas del alcance de M03:

```text
- `README.md`: actualizado
- `README.es.md`: actualizado
- `skills/mailquery/SKILL.md`: actualizado
```

### `## Checklist de conciliación`

- **CL-06:** los tres documentos consumidores ya no afirman que `--text` es el
  único filtro de cuerpo ni que repetir cualquier filtro positivo sea siempre
  AND: el README y su versión en español documentan `--text-any` (OR) y su
  combinación AND con `--text`, y la skill escribe «repeating a positive filter
  other than `--text-any` is AND». Queda pendiente la revisión del PRD, que
  corresponde a la fase 3 del plan.

## `docs/tests/docs-packaging.md`

- **DOC-27.01…DOC-27.04:** quitar el sufijo ` [pendiente]` de las cuatro filas
  de la tabla «Casos de DOC-27»: los cuatro casos están implementados en
  `tests/test_packaging.py` (clase `SearchTextAnyDocumentationTests`) y pasan.
- **DOC-25.02:** ajustar la descripción al nuevo texto de la skill, que ahora
  aclara la excepción OR. Redacción propuesta:

  > `.02 | P | `skills/mailquery/SKILL.md` documenta `--not-from`, `--not-subject`, `not_from` y `not_subject`, su repetición (AND salvo `--text-any`, cuya repetición es OR), que solo existen en `search` y la recomendación de patrones completos.`

  La aserción de `test_doc_25_02_the_skill_describes_the_exclusions` en
  `tests/test_integration.py` cambió de `repeating a positive filter is AND` a
  `repeating a positive filter other than `--text-any` is AND`, sin variar el
  número de líneas del archivo.

## `docs/tests/acceptance-matrix.md`

- **AC-133:** la fila ya cita `UT-MCP-21.01–.05, DOC-27.01–.04` y su texto
  cubre `--text-any`, `text_any` y la pauta anti-inflado; no requiere cambio
  textual. Al conciliar, marcarla como verificada por `DOC-27.01–.04` (gates
  `-k doc_27`, `-k doc_26` y `-k doc_25` verdes) una vez que M02 cierre
  `UT-MCP-21.01–.05`.

## Ficheros de este milestone

- `docs/plan/search-text-any/M03-docs-consumidoras-text-any.md`: fase y
  registro de progreso actualizados por el subagente.
- `docs/plan/search-text-any/evidence/M03.md`: evidencia.
