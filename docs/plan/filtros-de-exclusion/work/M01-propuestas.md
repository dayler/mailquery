# M01 — Propuestas para el orquestador

Nada de este archivo está aplicado: son cambios en documentos compartidos o de `docs/tests/`, que solo escribe el orquestador.

## Estado propuesto

- Fases 1–4 de `M01-motor-cli.md` en 🟢.
- Milestone **completo** (código, tests, gates y cobertura verdes), pendiente de la verificación del orquestador y de la integración en la rama del lote.
- La unidad `docs/changes/filtros-de-exclusion.md` **no** se completa en M01: contribuye sin cerrarla (M02, M03 y M04 siguen abiertos).

## `docs/tests/search.md`

- Quitar `[pendiente]` de las 14 filas de `UT-SR-23` (`.01`–`.14`, líneas 276–289 del archivo actual).
- Revisar el enunciado del grupo: dice "Filtros de exclusión en `search` sobre Apple Mail", pero los casos se ejecutan sobre el doble de plugin con filas a medida (el fixture de Apple Mail no tiene `jira`, `hubspot`, `statuspage`, `weekly report` ni U+200B). Opciones: (a) cambiar el enunciado a "sobre el núcleo de `search` (doble de plugin)", ampliando lo que se declara probado, o (b) mantenerlo y registrar la desviación aprobada. Decisión del orquestador.
- Marcar `docs/tests/search.md` como `actualizado` en "Documentos consumidores" de la unidad cuando se aplique esta propuesta.

## `docs/tests/cli-config.md`

- Quitar `[pendiente]` de `UT-CLI-21.01` y `UT-CLI-21.02` (líneas 281–282).

## `docs/tests/attachments-command.md`

- Quitar `[por actualizar]` de `UT-ATC-09.04` (línea 173): el test se actualizó según D-05 y ya pasa. Su "Verifica" (ningún texto de ayuda retirado) sigue siendo correcto; el test ahora exige además los textos nuevos del epílogo.

## `docs/changes/filtros-de-exclusion.md`

- "Documentos consumidores": `docs/tests/search.md: actualizado`. `docs/tests/cli-config.md` y `docs/tests/attachments-command.md` también cambiaron, pero no figuran en esa lista; valorar añadirlos o registrarlos como consumidores de la unidad.
- Filas de conciliación a las que contribuye M01 (no marcarlas aplicadas: se aplican en la integración, con M02–M04 cerrados):
  - **RC-02:** exclusiones fuera de `scan.candidates`, `scan.messages_read` y `[search].max_scan`; no acotan `--text` (evidencia: UT-SR-23.11–.13).
  - **RC-03 (parte `search --help`):** textos literales de "Ayuda" y epílogo con la distinción positiva/exclusión (evidencia: UT-CLI-21.02, UT-ATC-09.04).
  - **RC-04:** RF-95 implementado en el núcleo y en el parser de `search`.
  - **RC-05:** opciones `--not-from`/`--not-subject` y su repetición.
  - **RC-06:** términos de los filtros: AND dentro de `--not-subject`, valor único en `--not-from`, repetición OR en exclusiones; el PRD §12.2 ("Repetir un flag también es AND") queda superado por el texto nuevo del epílogo.
  - **RC-07:** orden de aplicación con los filtros de metadatos, antes de `--limit`, `--group-by`, `--count` y `--max-bytes` (evidencia: UT-SR-23.07–.09).
  - **RC-08:** A2 sobre patrón y valor comparado de ambas exclusiones (evidencia: UT-SR-23.06 y A2 de `matches`/`_filter_terms`).
- "Desviaciones aprobadas" (si el orquestador acepta el vehículo de prueba): registrar que UT-SR-23 se ejecuta sobre el doble de plugin y no sobre el fixture nativo de Apple Mail.

## Otros documentos (sin cambios de M01)

- `docs/tests/acceptance-matrix.md`: las filas AC-117…AC-122 ya citan `UT-SR-23` y `UT-CLI-21`; no hay columna de milestone que actualizar.
- `docs/tests/TEST-CATALOG.md`: no mantiene estado por caso; no requiere cambio.
- `README*.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`, `docs/tests/docs-packaging.md`, `docs/tests/mcp-server.md` y `docs/tests/outlook-data.md`: fuera de M01 (M02–M04).