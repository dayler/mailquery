# Evidencia cruda — M05 (servidor MCP y documentación de interfaces)

- **Commit base:** `71cff07` (tip de `feature/agrupar-por-conversacion-lote-2`).
- **Línea base de la suite:** `develop` en `e549de4`, 1717 tests, OK (skipped=8); el tip del lote 1 da 1736.
- **Intérprete:** `/Users/dayler/dev/github/mailquery/.venv/bin/python` (desviación de entorno, ver `REGISTRO.md`).
- **Logs:** `/tmp/mailquery-logs/agrupar-por-conversacion/M05/`.

## Suite completa

```
/Users/dayler/dev/github/mailquery/.venv/bin/python -B -m unittest discover -s tests -t .
Ran 1740 tests in 164.904s
OK (skipped=8)
```
Commit medido: `1052ba6`. Los ocho saltos son los conocidos: `UT-INS-01` (3, win32), `PowerShell` (2), `OL-05.02` (host Windows real), `SMOKE-ATT-OL` (Windows con Outlook clásico) y la preparación de Full Disk Access.

## Grupos solos

- `-k ut_mcp_14`: 2 tests OK.
- `-k doc_20`: 2 tests OK.
- `-k test_mcp_server`: OK; `-k test_integration`: OK.
- `-k test_tc_03`: 2 OK; `-k doc_14`: OK; `-k doc_15`: OK.

## Goldens

Ninguno.

## Tests nuevos y cambiados

- Nuevos `UT-MCP-14.01` (`tools/list`) y `UT-MCP-14.02` (`tools/call`) en `tests/test_mcp_server.py`.
- Nuevos `DOC-20.01` (skill) y `DOC-20.02` (README en y es) en `tests/test_integration.py`.
- Tests existentes cambiados: ninguno.

## Diff contra la base del lote

```
git diff --check 71cff07   -> sin salida (exit 0)
git diff --stat 71cff07
 docs/INTERFACES.md        | 24 ++++++++++++-----
 tests/test_integration.py | 42 ++++++++++++++++++++++++++
 tests/test_mcp_server.py  | 76 +++++++++++++++++++++++++++++++++++++++++++++++
```

`src/` no cambia: `mcp_server.py` deriva `tools/list` del parser de `cli.py` (RF-85), así que las descripciones nuevas aparecen sin tocarlo.

## Cobertura

No medida: el gate de este milestone no la pide y ningún módulo de `src/` cambia.

## Riesgos y notas

- `docs/INTERFACES.md` no añade tablas nuevas; las frases y ejemplos JSON llevan el campo y la clave, así que no hay títulos `Tabla:` que añadir.
- La primera corrida de la suite dio 9 saltos por un `skipTest` transitorio de enlaces simbólicos; la corrida con `-v` confirmó los 8 saltos conocidos y ninguna prueba saltada nueva.
