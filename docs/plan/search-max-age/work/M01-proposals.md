# Propuestas de M01 sobre documentos compartidos

Estas propuestas las aplica el orquestador (único escritor de documentos
compartidos); M01 no toca `docs/changes/`, `docs/prd/` ni `docs/tests/`.

## 1. Avance de RC-12 en `docs/changes/search-max-age.md`

Marcar `RC-12` como **avanzado**: la parte de configuración ya está implementada
y validada en `src/mailquery/config.py` — constantes `DEFAULT_SEARCH_MAX_AGE`
(`"1y"`), `DEFAULT_SEARCH_MAX_AGE_SECONDS` (`365 * 86400`),
`MIN_SEARCH_MAX_AGE_SECONDS` (`1d`) y `MAX_SEARCH_MAX_AGE_SECONDS` (`100y`),
campos `SearchConfig.max_age` / `max_age_seconds`, `_parse_max_age()` (acepta
`"none"` case-insensitive o `<N>(d|w|mo|y)` en `[1d, 100y]`; cualquier otro tipo,
formato, unidad o valor fuera de rango lanza `E_CONFIG_INVALID` / exit 2 con
formato y rango en el `hint`) y `_parse_search()` aceptando `max_age` junto a
`default_limit` y `max_scan`. Queda pendiente del avance de RC-12: aplicar el
tope en `search` (incluido `--since` obligatorio y `E_TIME_OUT_OF_RANGE`) en M02
y la parte MCP en M04.

## 2. Entrada del grupo UT-CFG-08 en `docs/tests/cli-config.md` y `docs/tests/acceptance-matrix.md`

- **`docs/tests/cli-config.md`:** añadir el grupo `UT-CFG-08` — `[search].max_age`
  (default `"1y"`, rango `1d`–`100y`, `"none"` para desactivar) — con los casos
  `UT-CFG-08.01`…`UT-CFG-08.05` (defaults; unidades válidas; `"none"`/`"NONE"` →
  `None`; inválidos → `E_CONFIG_INVALID` exit 2; clave desconocida nombrando
  `max_age`) y girar las marcas `[pendiente]` de los IDs correspondientes.
- **`docs/tests/acceptance-matrix.md`:** `UT-CFG-08` cubre `AC-126` (y `RF-96`)
  — celdas de validación de `[search].max_age` en `config.toml` — y girar las
  marcas `[pendiente]` correspondientes.

## 3. Nota: `docs/INTERFACES.md` (fuera del alcance de M01)

La línea ~1256 de `docs/INTERFACES.md` documenta el tipo
`SearchConfig(default_limit, max_scan)`; tras M01 el tipo real es
`SearchConfig(default_limit, max_scan, max_age, max_age_seconds)`. No está en el
alcance de escritura de M01 ni en la lista de documentos compartidos de
`RULES.md`; se propone actualizarlo cuando el orquestador lo considere (por
ejemplo junto a la documentación de M03) o en esta misma integración.