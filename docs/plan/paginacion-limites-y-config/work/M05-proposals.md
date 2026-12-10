# Propuestas — M05

Cambios para los documentos compartidos. El orquestador los aplica al integrar; este archivo no modifica `docs/tests/`.

## `docs/tests/cli-config.md`

**Tabla: Reemplazos propuestos en cli-config**

| Ubicación | Texto actual | Texto propuesto |
|---|---|---|
| `UT-CLI-15` `.02` | `retry later ([lock] in ~/.mailquery/config.toml sets the retries)` | `retry later ([runtime.lock] in ~/.mailquery/config.toml sets the retries)` |
| `UT-CLI-15` `.06` | `con cualquier [lock]` | `con cualquier [runtime.lock]` |
| `UT-CLI-15` `.07` | `doubling each time ([lock] in config.toml)` | `doubling each time ([runtime.lock] in config.toml)` |
| `UT-CLI-22` título | `tope [search].max_age en la CLI` | `tope [commands.search].max_age en la CLI` |
| `UT-CLI-22` `.03` | `con [search].max_age = "none"` | `con [commands.search].max_age = "none"` |
| `UT-CLI-22` `.06` | `Con [search].max_age inválido` | `Con [commands.search].max_age inválido` |
| `UT-CLI-22` `.07` | `documenta ... [search].max_age` | `documenta ... [commands.search].max_age` |
| `UT-CFG-05` título | `[logging].json` | `[runtime.logging].json` |

Fuera de esta propuesta, `UT-CFG-03`, `UT-CFG-04`, `UT-CFG-07`, `UT-CFG-08` y `UT-CFG-11.09`–`.15` siguen describiendo el shim heredado y se actualizan al retirarlo en M06.

## `docs/tests/content-wiring.md`

**Tabla: Reemplazos propuestos en content-wiring**

| Ubicación | Texto actual | Texto propuesto |
|---|---|---|
| `UT-CW-09` `.02` | `` `[content].url_display = "keep"` ⇒ `keep`; `"strip"` ⇒ `strip`. `` | `` `[commands].url_display = "keep"` ⇒ `keep`; `"strip"` ⇒ `strip`. `` |

## `docs/tests/docs-packaging.md`

**Tabla: Reemplazos propuestos en docs-packaging**

| Caso | Texto actual | Texto propuesto |
|---|---|---|
| `DOC-06.01` | `defaults documentados y [attachments] comentada` | `defaults documentados y [commands.attachments] comentada` |
| `DOC-06.02` | `las tablas [content] y [lock] entre las secciones documentadas permitidas` | `las tablas [commands] y [runtime.lock] entre las secciones documentadas permitidas ([commands], [runtime] y [scope])` |
| `DOC-06.04` | `el bloque comentado # [content]` | `el bloque comentado # [commands]` |
| `DOC-06.05` | `Dentro del bloque comentado # [attachments]` | `Dentro del bloque comentado # [commands.attachments]` |
| `DOC-18.02` | `dentro del bloque comentado [logging]` | `dentro del bloque comentado [runtime.logging]` |
| `DOC-19.02` | `su sección [lock] declara` | `su sección [runtime.lock] declara` |
| `DOC-26.01` | `declara max_age = "1y" en [search]` y `al descomentar [search]` | `declara max_age = "1y" en [commands.search]` y `al descomentar [commands.search]` |

`DOC-18.01`, `DOC-19.01` y `DOC-26.02`–`.03` siguen citando `README.md`, `README.es.md` y `SKILL.md`, que conservan el esquema heredado hasta M10.

## `docs/tests/acceptance-matrix.md`

**Tabla: Cambios propuestos en la matriz de aceptación**

| Fila | Cambio |
|---|---|
| `AC-178` | Sustituir `[pendiente] DOC-32.01–.08, DOC-06, DOC-18.02, DOC-19.02, INS-SMOKE-01, DOC-11.01` por `[parcial] DOC-06, DOC-18.02, DOC-19.02 e INS-SMOKE-01 cubiertos; [pendiente] DOC-32.01–.08, DOC-11.01`. |

`AC-176` no cambia: la cobertura completa de `UT-CFG-11.09`–`.15` llega con M06. `AC-34`, `AC-43` y `AC-128` ya nombran las rutas nuevas y no requieren cambios.
