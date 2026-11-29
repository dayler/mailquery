# M03 — Evidencia

- **Rama:** `feature/filtros-de-exclusion-m03`, worktree `/tmp/mailquery-wt/filtros-de-exclusion-m03`.
- **Commit base del lote:** `c4e8ff9` (`docs(plan): close M01 and record its evidence`, tip de `feature/filtros-de-exclusion-lote-1` con M01 integrado).
- **Línea base de la suite:** 1976 tests, `OK (skipped=8)`, 0 fallos, en `c4e8ff9`.
- **Intérprete:** `~/dev/github/mailquery/.venv/bin/python`.
- **Commits de trabajo:** el que añade el encabezado del brief y `UT-MCP-19` y el que añade esta evidencia (sin cambios en `src/`).

## Comandos y resúmenes

Cada grupo se ejecutó solo con la forma de `REGLAS.md`; los logs están en `/tmp/mailquery-logs/filtros-de-exclusion/M03/`.

**Tabla: Gates por grupo**

| Gate | Comando | Salida | Resultado |
|---|---|---|---|
| `ut_mcp_19` | `python -B -m unittest discover -s tests -t . -k ut_mcp_19` | `Ran 3 tests` / `OK` | exit 0 |
| `test_tc_03` | `python -B -m unittest discover -s tests -t . -k test_tc_03` | `Ran 2 tests in 2.070s` / `OK` | exit 0 |

**Tabla: Suite completa**

| Ejecución | Comando | Resumen | Resultado |
|---|---|---|---|
| Gate | `python -B -m unittest discover -s tests -t .` | `Ran 1979 tests in 166.858s` / `OK (skipped=9)` | exit 0 |

- 0 fallos (`grep -cE "^(FAIL|ERROR):"` ⇒ `0`).
- Frente a la línea base (`1976` tests, `skipped=8`): +3 tests = los tres casos de `UT-MCP-19`. El skip adicional es el condicional de `test_smoke` ya documentado en M01 (`M01-evidencia.md`, "Comandos y resúmenes"), dependiente del entorno y no de esta unidad; no hubo ningún fallo.

## Tests

**Tabla: Tests nuevos**

| ID | AC | Archivo | Casos |
|---|---|---|---|
| UT-MCP-19.01 | AC-122 | `tests/test_mcp_server.py` | `tools/list`: `search` expone `not_from` y `not_subject` con `type: "array"`, `items: {"type": "string"}`, las descripciones literales de "Ayuda" y fuera de `required` |
| UT-MCP-19.02 | AC-122 | `tests/test_mcp_server.py` | `new`, `show`, `attachment`, `mailboxes` y `doctor` no exponen ninguno de los dos; `tools/call` a `new` con cada uno da `E_USAGE` (`unknown parameter '<nombre>'`) sin lanzar hijo |
| UT-MCP-19.03 | AC-122 | `tests/test_mcp_server.py` | `build_argv` y `tools/call` para `search` con `{"since": "2w", "not_from": ["jira"], "not_subject": ["weekly report"]}`; repetición 1:1 de `not_from`; `not_from` string, entero o array con un no-string da `E_USAGE` sin lanzar hijo |

**Tabla: Tests existentes cambiados**

| ID | Archivo | Motivo |
|---|---|---|
| — | — | Ninguno |

- Todos los esperados son literales: nombres de parámetro, `type`, `items`, las dos descripciones de la unidad, el argv generado y el código `E_USAGE`. El archivo no importa constantes del módulo probado como esperado.
- El grupo no abre subprocesos ni toca `HOME`: usa el servidor en proceso con `RecordingRunner` y el parser real para `tool_definitions`/`build_argv`.
- Comprobación de que los tres casos pueden fallar: las tres aserciones comparan contra literales independientes del generador (texto de ayuda copiado de la unidad, argv escrito a mano y mensaje `E_USAGE` literal); ninguna deriva el esperado del módulo que prueba.

## Ajuste del generador

**Ninguno.** `src/mailquery/mcp_server.py` no se modificó (0 líneas de diff). La generación ya cubre AC-122:

- `_parameter_schema` traduce `argparse._AppendAction` a `{"type": "array", "items": {"type": "string"}}` y toma la descripción de `action.help`.
- `cli.py` declara `--not-from` (L554–L562) y `--not-subject` (L531–L538) con `action="append"`, así que ambos salen automáticamente en `search` y solo en `search` (`_tool_definition` recorre los `_actions` del subparser de cada herramienta).
- `build_argv` emite un `--<nombre>=<valor>` por elemento de un `array`, y `_validate_parameter` exige `list` de `str` (E_USAGE en cualquier otra cosa) y rechaza parámetros desconocidos con E_USAGE antes de lanzar el hijo.

## Goldens

Ninguno creado ni cambiado.

## Cobertura de los módulos tocados

No aplica: no se tocó `src/`.

## Espacios y resumen del diff

- `git diff --check c4e8ff9` ⇒ sin salida, exit 0.
- `git diff --stat c4e8ff9` (antes de esta evidencia y de las propuestas): 2 archivos, `86 insertions(+), 4 deletions(-)` — `docs/plan/filtros-de-exclusion/M03-mcp.md` y `tests/test_mcp_server.py`.

## Hallazgos

- **Orden del argv.** El argv generado para la llamada del AC-122 es `["search", "--not-subject=weekly report", "--not-from=jira", "--since=2w"]`: `build_argv` recorre las propiedades en el orden en que el parser declara las opciones (`_tool_definition` recorre `subparser._actions`), y `--not-subject` está declarada antes que `--not-from` y `--since`. El resultado es **equivalente** a `mailquery search --since=2w --not-from=jira --not-subject="weekly report"` (las opciones de `argparse` no dependen del orden), pero no es el orden literal del enunciado. `.03` fija el orden real del esquema del parser, como pide el brief; el AC no necesita cambio de texto.
- **Solo `search`.** `not_from`/`not_subject` existen únicamente en el subparser de `search`; ningún otro subparser los declara, y añadirlos allí los expondría en MCP con el resto de la generación.

## Riesgos y pendientes

- **Orden del argv atado al orden de declaración.** Si otra unidad reordena las opciones del subparser de `search`, `.03` falla aunque el comportamiento sea correcto; es el precio de fijar el argv literal que pide el brief.
- **Ninguna desviación** frente al catálogo `docs/tests/mcp-server.md` para `UT-MCP-19`: los tres casos se implementan como están enunciados.
- Quitar `[pendiente]` del grupo y marcar `docs/tests/mcp-server.md` en "Documentos consumidores" va como propuesta en `work/M03-propuestas.md`.