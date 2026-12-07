# Propuestas M09 — Cierre de `init-y-config-cli`

Propuestas para los documentos compartidos; las aplica el orquestador al integrar. M09 completa la unidad `init-y-config-cli`: versión, promoción de comandos, documentos consumidores y verificación MCP.

## Conciliación con el PRD

**Tabla: Estado propuesto de las filas de conciliación**

| ID | Estado propuesto |
|---|---|
| RC-01 | implementado |
| RC-02 | implementado |
| RC-03 | implementado |
| RC-04 | implementado |
| RC-05 | implementado |
| RC-06 | implementado |
| RC-07 | implementado |
| RC-08 | implementado |
| RC-09 | implementado |
| RC-10 | implementado |
| RC-11 | implementado |

## Documentos consumidores

**Tabla: Estado propuesto de los documentos consumidores**

| Documento | Estado propuesto |
|---|---|
| `README.md` | actualizado |
| `README.es.md` | actualizado |
| `skills/mailquery/SKILL.md` | actualizado |
| `docs/INTERFACES.md` | actualizado |

Estado propuesto de la unidad `init-y-config-cli`: **implementado**.

## Catálogo de pruebas

**Tabla: Definiciones propuestas para `docs/tests/`**

| Grupo | Caso | Descripción | Criterio |
|---|---|---|---|
| DOC-31 | `.01` | `README.md` y `README.es.md` documentan `mailquery init`, `mailquery config` y `mailquery mailboxes --text`/`--account`. | AC-161 |
| DOC-31 | `.02` | `skills/mailquery/SKILL.md` y `docs/INTERFACES.md` documentan `init`, `config` y `mailboxes --text`/`--account`; la skill prohíbe al agente ejecutar `init` y `config set/add/remove`. | AC-161 |
| DOC-31 | `.03` | `mailquery.__version__` es la alpha actual y `mailquery --version` la reporta, derivando el valor del paquete. | AC-161 |
| UT-MCP-26 | `.01` | `tools/list` de `mailquery mcp serve` expone solo las 6 herramientas de lectura y la de `mailboxes` no incluye `text`. | AC-161, RF-105, RF-106 |
| UT-MCP-26 | `.02` | `build_argv("init", {})` y `build_argv("config", {})` fallan con `E_USAGE` (exit 2). | AC-161, RF-105, RF-106 |

## Ajustes fuera de ámbito

**Tabla: Cambios pendientes que M09 no puede escribir**

| Archivo | Cambio propuesto | Motivo |
|---|---|---|
| `skills/README.md` | «eight commands» → «ten commands» e incluir `config` e `init` en la lista | No está en el ámbito de escritura de M09 y DOC-30.04 no lo detecta (solo prohíbe «seven commands»). |
| `tests/test_integration.py` | Docstring de `TC-07.01`: «seven subcommand helps … (9)» → «ten subcommand helps … (12)» | El ámbito de M09 solo permite 2 líneas in-place de `len(COMMANDS)`; el docstring quedó obsoleto. |
| `docs/tests/docs-packaging.md` y `docs/tests/acceptance-matrix.md` | Actualizar las filas que citan «siete comandos» y añadir DOC-31/UT-MCP-26 | Catálogo compartido; lo reconcilia el orquestador. |

## Nota sobre la versión

DOC-31.03 no fija `"3.0.0a7"` como literal: deriva la versión de `mailquery.__version__` (patrón de PKG-02) y exige un sufijo alpha ≥ 7, de modo que el siguiente incremento no rompa la prueba.