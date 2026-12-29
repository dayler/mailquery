# Propuestas M17 — documentos compartidos

Solo propuestas; los documentos compartidos los edita el orquestador/scribe.

## 1. Avance de `RC-01`, `RC-04`, `RC-05`, `RC-06`, `RC-07` en `docs/changes/telemetria-desarrollo.md`

**Motivo:** M17 implementa el contrato de configuración y el módulo autocontenido; la reconciliación de documentos consumidores se cierra en M18 (UC 2 completa).

**Cambio propuesto (tabla "Conciliación con el PRD", columna Estado):**

| ID | Estado propuesto |
|---|---|
| RC-01 | en curso (M17: esquema `[runtime.telemetry]` en `config_schema.py`, validación estricta y exclusión de `mailquery config`; PRD pendiente en M18) |
| RC-04 | en curso (M17: `src/mailquery/telemetry.py` creado; `09-arquitectura.md` pendiente en M18) |
| RC-05 | en curso (M17: `telemetry.py` y escritura en `~/.mailquery/logs/queries.{jsonl,csv}`; `10-carpetas-y-cache.md` pendiente en M18) |
| RC-06 | en curso (M17: rotación/permisos/best-effort en `telemetry.py`; `14-logs.md` pendiente en M18) |
| RC-07 | en curso (M17: `[runtime.telemetry]` en esquema y preservación en `config_writer.py`; `15-configuracion.md` pendiente en M18) |

## 2. Alta de `UT-CFG-13` en `docs/tests/cli-config.md`

Insertar tras `UT-CFG-12` (antes de `UT-CLI-24`):

```
#### UT-CFG-13 — Validación y exclusión de `[runtime.telemetry]`

Requisitos: RF-119, RF-120, AC-192 · Archivo: `tests/test_telemetry.py`

**Tabla: Casos de UT-CFG-13**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | Ausencia de `[runtime.telemetry]` ⇒ `TelemetryConfig(False, "jsonl", 10)` por defecto. |
| .02 | P | Valores válidos (`enabled`, `format = "jsonl"\|"csv"`, `max_size_mb` en `1..1024`) se parsean con defaults de claves ausentes. |
| .03 | N | Clave desconocida en `[runtime.telemetry]` o `telemetry` no tabla ⇒ `E_CONFIG_INVALID`. |
| .04 | N | `enabled` no booleano, `format` fuera de `jsonl`/`csv` y `max_size_mb` booleano, no entero, `0`, `1025` o decimal ⇒ `E_CONFIG_INVALID`. |
| .05 | P | `config list --json` mantiene 19 opciones sin telemetría; `config get/set runtime.telemetry.*` ⇒ `E_CONFIG_INVALID` (exit 2) sin escribir. |
| .06 | P | `render_config_toml` y `apply_config_change` preservan `[runtime.telemetry]` al cambiar otras secciones; una sección inválida no reescribe. |
```

## 3. Alta de `UT-LOG-07` en `docs/tests/log-output.md`

Insertar al final:

```
#### UT-LOG-07 — Telemetría local de desarrollo (`queries.jsonl` / `queries.csv`)

Requisitos: RF-119, RF-120, RNF-24, AC-191…AC-196 · Archivo: `tests/test_telemetry.py`

**Tabla: Casos de UT-LOG-07**

| Caso | Tipo | Verifica |
|---|---|---|
| .01–.18 | P/N | JSONL: 11 claves exactas, `ts` ISO local con ms y desfase, `run_id` de logging, `version` y `source` (`mcp`/`cli` `MAILQUERY_CALLER`), `args`/`drivers`, tamaños UTF-8 exactos, `result` con `errors`/`warnings` estructurados y métricas de los 6 comandos; errores y warnings crudos deduplicados sin pérdida de plugins degradados; sin `ok`, `backend` ni `parsed_args`. |
| .20–.23 | P | CSV RFC 4180 con cabecera de 11 columnas, `args` con `shlex.join`, `drivers` por `,`, `result` JSON compacto en una columna, `\n` final, cabecera en nuevo/vacío/rotado y aislamiento entre formatos. |
| .30–.33 | P | Rotación al superar `max_size_mb * 1_048_576` (estrictamente mayor) con 5 respaldos `.1`..`.5`, sin rotar archivo vacío. |
| .40–.44 | N/P | Permisos `0600`/`0700`, `OSError` de escritura/rotación/tamaño/home ignorado y fallback de formato. |
| e2e | — | Ampliado en M18: coste cero con `enabled = false`, CLI/MCP, errores post-config y plugins sin cambios. |
```

## 4. Alta en `docs/tests/acceptance-matrix.md`

Añadir al final de la tabla (tras AC-190):

| Criterio | Resumen | Grupos |
|---|---|---|
| AC-191 | Coste cero con `enabled = false` (sin importar `telemetry`, sin leer `MAILQUERY_CALLER`, sin medir ni crear archivos) | UT-LOG-07 (e2e, M18) |
| AC-192 | Validación estricta de `[runtime.telemetry]`, exclusión de `config`/CLI/MCP/Skill y preservación en `config_writer` | UT-CFG-13.01–.06, UT-CFG-10, UT-CFG-09, UT-CFG-11 |
| AC-193 | JSONL de 11 claves con `result` estructurado y métricas por comando | UT-LOG-07.01–.18, UT-LOG-07 (e2e, M18) |
| AC-194 | CSV RFC 4180 de 11 columnas con `result` compacto y rotación × 5 | UT-LOG-07.20–.33 |
| AC-195 | `source: "mcp"`/`"cli"` sin duplicados y best-effort de E/S | UT-LOG-07.03/.40–.44, UT-LOG-07 (e2e, M18) |
| AC-196 | Plugins sin cambios y frontera AST de `telemetry.py` | UT-LOG-07 (e2e, M18), UT-BE-06 |

## 5. Actualizar `docs/tests/TEST-CATALOG.md`

En la tabla de grupos, añadir `tests/test_telemetry.py` a las filas `UT-CFG` y `UT-LOG`.
