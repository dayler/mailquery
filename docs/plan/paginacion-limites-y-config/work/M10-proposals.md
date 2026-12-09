# Propuestas de M10 para documentos compartidos

Solo el orquestador aplica estos cambios. Las filas se proponen tal como deben quedar
tras retirar las marcas `[pendiente]`.

## 1. `docs/tests/docs-packaging.md`

### DOC-11.01

Cambiar la fila `.01` del grupo DOC-11 para que verifique el tope de `100` grupos:

**Tabla: Fila DOC-11.01 propuesta**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --help` describe `--group-by` con sus ocho claves (incluida `thread`), `--count` y el tope de `100` grupos. |

### DOC-01.03

Sin cambios: ya dice `[commands.attachments]` y coincide con la aserción actual.

### DOC-19.01

**Tabla: Fila DOC-19.01 propuesta**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` y `README.es.md` documentan `[runtime.lock]` con `retries`, `initial_delay_ms` y `backoff_factor`, sus valores por defecto 5, 150 y 2, sus rangos y `retries = 0`; el bloque TOML se parsea bajo la raíz `runtime`. |

### DOC-20.01

Sustituir «el truncado al pasar de 50 hilos» por «el truncado al pasar de 100 grupos
(threads)».

### DOC-24.01 y DOC-24.02

**Tabla: Filas DOC-24.01 y DOC-24.02 propuestas**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` y `README.es.md` documentan `--max-bytes` (`max_bytes` en MCP), la continuación con `--cursor`/`next_cursor` en `search`, el avance parcial del cursor en `new`, `not_delivered[]` en `show` y el tope automático `commands.mcp.max_bytes` en MCP; la cláusula de exclusión de `--count` incluye `--max-bytes` y no contiene `` `--fields`, `--group-by` or `--limit` `` en `README.md` ni `` `--fields`, `--group-by` ni `--limit` `` en `README.es.md`. |
| .02 | P | `skills/mailquery/SKILL.md` documenta `--max-bytes`, `max_bytes`, `--cursor`/`next_cursor`, el cursor parcial en `new` y `not_delivered[]` en `show`, incluye `--max-bytes` en la exclusión de `--count` y ya no contiene `` `--fields`, `--group-by` or `--limit` `` ni `--count cannot be combined with --fields, --group-by or --limit`. |

### DOC-32.01–.08

Retirar `[pendiente]` de las ocho filas. La fila `.06` debe reflejar el código real:
la versión es visible en `mailquery --version`, en `serverInfo.version` de
`mcp serve` y en la clave `version` del payload de `doctor --json` (con y sin
`--failures`). Texto propuesto:

**Tabla: Filas DOC-32.01 a DOC-32.08 propuestas**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `skills/mailquery/SKILL.md` es idéntico a `src/mailquery/data/SKILL.md` y documenta `--cursor`, `next_cursor`, los límites `500`/`200`, `100` grupos, `40000` en MCP, `--max-bytes 32768` para el shell y las 3 raíces de `config.toml`. |
| .02 | P | `docs/config.example.toml` es idéntico a `src/mailquery/data/config.example.toml` y solo usa `[scope]`, `[commands]` y `[runtime]` (incluido `[commands.mcp] max_bytes = 40000`). |
| .03 | P | `README.md` y `README.es.md` documentan `--cursor`, `next_cursor`, `--raw-cursor`, los límites `500`/`200`/`100`, `commands.mcp.max_bytes`, las 3 raíces y ejemplos de `mailquery config`. |
| .04 | P | Cero textos obsoletos en `README*`, `SKILL.md`, `docs/INTERFACES.md`, `docs/recipes/*`, `docs/security/threat-model.md` y `scripts/install.*`. |
| .05 | P | Las ayudas `--help` (raíz, `search`, `mcp`, `mcp serve`, `init`, `config`) reflejan los nuevos límites, `--cursor`, `--raw-cursor`, `commands.mcp.max_bytes = 40000` y las rutas de 3 raíces. |
| .06 | P | `mailquery.__version__ == "3.0.0a8"`, visible en `mailquery --version`, en `serverInfo.version` de `initialize` de `mcp serve` y en la clave `version` de `doctor --json` (con y sin `--failures`, y también cuando el doctor de Outlook agota su tiempo); `"3.0.0a8"` no aparece en `README*`, `SKILL.md`, `INTERFACES.md` ni `docs/prd/`. |
| .07 | P | Todos los comandos `mailquery search` de ejemplo en `README*` y `SKILL.md` siguen incluyendo `--since` y usan sintaxis válida. |
| .08 | P | `sh -n scripts/install.sh` (y `shellcheck` si está instalado) pasa sin errores tras la actualización. |

## 2. `docs/tests/TEST-CATALOG.md`

En la fila del prefijo `DOC`, retirar `[pendiente]` después de
`tests/test_docs_paginacion_config.py`.

## 3. `docs/tests/acceptance-matrix.md`

Reemplazar la fila de `AC-178` por:

**Tabla: Fila AC-178 propuesta para la matriz de aceptación**

| Criterio | Qué exige | Casos | Goldens |
|---|---|---|---|
| AC-178 | Ayudas `--help`, `SERVER_INSTRUCTIONS` y esquema de `mcp serve`, `SKILL.md` (y copia embebida), `config.example.toml` (y copia embebida), ambos README, `docs/INTERFACES.md`, recetas, threat model, catálogo `docs/tests/` y suite actualizados y en verde; la versión alpha vigente incrementada es visible en `mailquery --version` y `serverInfo.version`, sin repetirse en el PRD ni en la documentación | DOC-06, DOC-18.02, DOC-19.02, INS-SMOKE-01, DOC-32.01–.08, DOC-11.01 | — |

## 4. `docs/changes/paginacion-limites-y-config.md` — estados finales

**Tabla: Estados propuestos de los documentos consumidores**

| Documento | Estado propuesto |
|---|---|
| `README.md` | actualizado |
| `README.es.md` | actualizado |
| `docs/config.example.toml` | actualizado (verificado idéntico y en 3 raíces) |
| `src/mailquery/data/config.example.toml` | actualizado (verificado idéntico) |
| `skills/mailquery/SKILL.md` | actualizado |
| `src/mailquery/data/SKILL.md` | actualizado |
| `docs/INTERFACES.md` | actualizado |
| `docs/recipes/01-new-mail-digest.md` | actualizado |
| `docs/recipes/02-search-invoices.md` | actualizado |
| `docs/security/threat-model.md` | actualizado |
| `docs/tests/TEST-CATALOG.md` | actualizado |
| `docs/tests/acceptance-matrix.md` | actualizado |
| `docs/tests/docs-packaging.md` | actualizado |
| `docs/tests/groups.md` | sin cambio por M10 (DOC-11 vive en `docs-packaging.md`) |
| Resto de `docs/tests/*` | sin cambio por M10 (los cubre la conciliación del lote) |

`CL-06` puede marcarse como verificado para los documentos consumidores de esta
unidad: DOC-32.04 pasa.

## 5. Contradicciones detectadas

- **Resuelta en la parte B:** el brief pide `doctor --json` con la versión; el payload de
  `doctor` ya incluye la clave `version` con `mailquery.__version__`, con y sin
  `--failures`, y DOC-32.06 lo verifica.
- El brief ubica `DOC-11.01` en `docs/tests/groups.md`; el grupo DOC-11 está en
  `docs/tests/docs-packaging.md`.
