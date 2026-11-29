# M04 — Propuestas para documentos compartidos

Solo el orquestador escribe estos archivos; aquí van los cambios que M04 deja
pendientes de aplicar. Ninguno se ha tocado en la rama del milestone.

## 1. `docs/changes/tope-de-bytes.md` — Documentos consumidores

En la lista de «Documentos consumidores» (hoy L238–L240 del archivo), cambiar
`pendiente` por `actualizado` en las tres filas que M04 deja hechas:

```text
- README.md: actualizado
- README.es.md: actualizado
- skills/mailquery/SKILL.md: actualizado
```

El resto de la lista no cambia: `docs/INTERFACES.md`, `docs/config.example.toml`,
`docs/recipes/` y `docs/security/threat-model.md` siguen `sin cambio`; las filas
de `docs/tests/` las resuelve el orquestador.

## 2. `docs/changes/tope-de-bytes.md` — Checklist de conciliación, RC-07

La fila RC-07 (hoy L222) dice:

```text
| RC-07 | Ayuda, skill y README | `06-requisitos-funcionales.md` | RF-73 | La ayuda de `search`, `new` y `show`, la skill y los README documentan `--max-bytes` y cómo continuar (RF-94). | pendiente |
```

M04 cubre la parte «skill y README». La ayuda ya la dejó M01. Propuesta: cerrar
RC-07 (estado `aplicado`/`verificado`, según el estado que use la tabla) cuando el
orquestador integre M01–M04 y compruebe la fila; no antes, porque la verificación
mira los cuatro consumidores a la vez. Si la tabla distingue contribuciones por
milestone, anotar `M01 (ayuda) + M04 (READMEs y skill)`.

## 3. `docs/tests/docs-packaging.md` — quitar `[pendiente]` de DOC-24

En los tres casos de la tabla «Casos de DOC-24» (hoy L280–L282), quitar el prefijo
`[pendiente] ` y dejar el texto de `Verifica` tal cual: es exactamente lo que
implementan `DOC-24.01`–`DOC-24.03` en `tests/test_integration.py` (clase
`ByteCapDocumentationTests`) y lo que pasan los gates `-k doc_24`.

## 4. Sin más cambios

- No hay que tocar `docs/prd/`, `docs/recipes/`, `docs/INTERFACES.md` ni
  `docs/config.example.toml` por M04.
- No hay que tocar `README.md`/`README.es.md`/`SKILL.md` en la integración: la
  rama `feature/tope-de-bytes-m04` ya los deja con el texto definitivo; si M02 o
  M03 cambian literales de `hint` o `not_delivered[]`, reejecutar `-k doc_24`
  después de integrar y ajustar solo los párrafos afectados.