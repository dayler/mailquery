# Propuestas M01 — Grupo `UT-CFG-11` y documentos de pruebas

Cambios para que el orquestador aplique en documentos compartidos. No se editó ningún archivo de `docs/tests/`.

## `docs/tests/cli-config.md` — `#### UT-CFG-11`

Sustituir las filas `.01`–`.08` del encabezado `**Tabla: Casos de UT-CFG-11**` (L395–L402 en el commit base) por estas, sin la marca `[pendiente]`:

**Tabla: Filas finales de UT-CFG-11.01–.08**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `Config` vacío o ausente toma los defaults exactos (`commands.mcp.max_bytes = 40000`, `commands.url_display = "neutralize"`, `runtime.lock.backoff_factor = 2.0`). |
| .02 | P | Tabla completa de 3 raíces (`[scope."..."]`, `[commands]` con sus subtablas, `[runtime]` con sus subtablas) parsea sus 19 claves escalares correctamente. |
| .03 | B | `commands.mcp.max_bytes` acepta los bordes `4096` y `10000000`, y rechaza `4095`, `10000001`, `"4096"` y `True` con `E_CONFIG_INVALID` (exit `2`). |
| .04 | P | `load_mcp_config(home)` devuelve un `McpConfig` cuya `max_bytes` se relee en cada llamada y vale `40000` si falta el archivo o el valor es inválido, sin lanzar excepción. |
| .05 | N | Subtabla o clave desconocida dentro de `[commands]` o `[runtime]` ⇒ `E_CONFIG_INVALID` (exit `2`). |
| .06 | N | Mezclar en el mismo archivo una sección heredada (p. ej. `[search]`) y su equivalente nueva (`[commands.search]`) ⇒ `E_CONFIG_INVALID`. |
| .07 | P | `[commands].url_display` antes y después de subtablas `[commands.search]`, y tipos escalares inválidos (`commands = "bad"`) ⇒ `E_CONFIG_INVALID`. |
| .08 | P | El adaptador temporal mantiene la compatibilidad con `tests/test_config.py` y sigue leyendo las seis secciones heredadas. |

Mantener `.09`–`.15` con `[pendiente]`: su retirada corresponde a M06 (corte limpio, `UT-CFG-11.09`–`.15`).

## `docs/tests/TEST-CATALOG.md`

En la fila `UT-CFG` (L38), retirar la marca `[pendiente]` de `tests/test_config_reorg.py`:

**Tabla: Fila propuesta de UT-CFG**

| Fila anterior | Fila propuesta |
|---|---|
| `\| UT-CFG \| Configuración \| tests/test_config.py, tests/test_cli.py, tests/test_config_reorg.py ([pendiente]) \| cli-config.md \|` | `\| UT-CFG \| Configuración \| tests/test_config.py, tests/test_cli.py, tests/test_config_reorg.py \| cli-config.md \|` |

No hay una fila de prefijo aparte: el prefijo `UT-CFG-11` se documenta en `cli-config.md` con el grupo ya existente, y el archivo queda registrado en la fila `UT-CFG`.

## `docs/tests/acceptance-matrix.md`

AC-175 y AC-176 siguen parcialmente pendientes porque MCP/CLI (AC-175) y el corte limpio (AC-176) llegan en M06/M09; la marca `[pendiente]` se conserva. Se propone dejar constancia de la cobertura ya implementada:

**Tabla: Filas propuestas de la matriz de aceptación**

| AC | Fila propuesta |
|---|---|
| AC-175 | Mantener `[pendiente]`; el conjunto de casos pasa a `UT-CFG-11.01–.04` (implementados), `UT-MCP-27.01–.07`, `UT-MCP-27.09` y `UT-CLI-27.01` (pendientes). |
| AC-176 | Mantener `[pendiente]`; el conjunto de casos pasa a `UT-CFG-11.01–.08` (implementados) y `UT-CFG-11.09–.15` (pendientes para el corte limpio). |

## Nota de implementación

`load_mcp_config(home) -> McpConfig` se eligió simétrico a `load_logging_config(home) -> LoggingConfig`; el valor efectivo se lee como `load_mcp_config(home).max_bytes`. Si M09 prefiere un entero directo, el cambio se limita a la función y al caso `.04`.
