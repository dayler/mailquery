# Propuestas M18 — documentos compartidos

Solo propuestas; los documentos compartidos los edita el orquestador/scribe.

## 1. `docs/changes/telemetria-desarrollo.md`: estado de UC 2 y RC-01…RC-11

**Estado de la unidad:** `aprobado` → `implementado`.

**Tabla: Estados propuestos de RC-01…RC-11**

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

## 2. `docs/changes/telemetria-desarrollo.md`: documentos consumidores

**Tabla: Estados propuestos de documentos consumidores**

| Documento | Estado propuesto |
|---|---|
| `docs/INTERFACES.md` | actualizado (M18: `telemetry.py`/`telemetry_hooks.py`, `write_json -> str`, `MAILQUERY_CALLER=mcp` y `[runtime.telemetry]` exclusiva del núcleo) |
| `docs/security/threat-model.md` | actualizado (M18: §4.4, riesgo aceptado de `args` en `queries.{jsonl,csv}` con `0600` y opt-in manual) |
| `docs/tests/` | pendiente (propuestas de las secciones 3–5) |
| `skills/mailquery/SKILL.md` | sin cambio |
| `docs/config.example.toml` | sin cambio |
| `README.md` | sin cambio |
| `README.es.md` | sin cambio |

Verificado sin exposición a `[runtime.telemetry]` en `SKILL.md`,
`docs/config.example.toml`, `README.md` y `README.es.md`.

CL-06 (textos obsoletos del PRD) y CL-05 (docs/tests) quedan para el
scribe/conciliación; CL-10 y CL-11 pasan a `actualizado` tras M18.

## 3. `docs/tests/log-output.md`: casos e2e de UT-LOG-07

Ampliar UT-LOG-07 con el bloque siguiente:

**Tabla: Casos e2e añadidos a UT-LOG-07**

| Caso | Tipo | Verifica |
|---|---|---|
| .50 | P | `enabled = false`: sin importar `mailquery.telemetry` en los 6 comandos (subproceso limpio), sin leer `MAILQUERY_CALLER` y sin crear `queries.*`. |
| .51 | P | JSONL e2e de los 6 comandos: 11 claves, `stdout` exacto, `drivers`, métricas, `warnings` crudos con 2+ plugins degradados. |
| .52 | P | Errores post-config (`E_TIME_OUT_OF_RANGE`, `E_INCLUDE_MAILBOX_DISABLED`, `E_LOCKED`, `E_INTERNAL`) y `E_PLUGIN_INCOMPATIBLE` agregado con 2 warnings crudos. |
| .53 | P | CSV e2e RFC 4180, `source: "mcp"` con `MAILQUERY_CALLER=mcp` sin duplicar y `MAILQUERY_CALLER=mcp` en el entorno hijo de `SubprocessToolRunner`. |
| .54 | P | Exclusiones (`config`, `skill`, `mcp install`, `init`, fallos pre-config, `mcp serve` padre y carga inválida) y ausencia de exposición en CLI, MCP, `SKILL.md`, `config.example.toml` y READMEs. |

## 4. `docs/tests/acceptance-matrix.md`: filas AC-191…AC-196

**Tabla: Cobertura propuesta de AC-191…AC-196**

| Criterio | Resumen | Grupos |
|---|---|---|
| AC-191 | Coste cero con `enabled = false` | UT-LOG-07.50 (e2e) |
| AC-192 | Validación, exclusión y preservación de `[runtime.telemetry]`; sin exposición | UT-CFG-13.01–.06, UT-LOG-07.54 |
| AC-193 | JSONL de 11 claves con `result` y métricas por comando | UT-LOG-07.01–.18, .51, .52 |
| AC-194 | CSV RFC 4180, `result` compacto y rotación ×5 | UT-LOG-07.20–.33, .53 |
| AC-195 | `source: "mcp"`/`"cli"`, exclusiones y best-effort | UT-LOG-07.03, .40–.44, .52, .53, .54 |
| AC-196 | Plugins sin cambios, frontera AST y versión intacta | UT-LOG-07.51, UT-BE-06.01–.06 |

## 5. `docs/tests/TEST-CATALOG.md`

Añadir `tests/test_telemetry.py` a las filas `UT-CFG` y `UT-LOG` si no se hizo
al absorber `work/M17-proposals.md`; `tests/test_architecture.py` ya cubre
UT-BE-06.
