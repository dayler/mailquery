# Trazabilidad — plugins-agnosticos-y-telemetria

**Tabla: AC → milestone → tests → estado**

| AC | UC | Parte cubierta | Milestone(s) | Tests | Estado |
|---|---|---|---|---|---|
| AC-179 | UC 1 | Primitivas SO en `_platform.py`, log sin `backend=`, test AST núcleo agnóstico | M01, M03, M04, M13, M15e, M16 | `UT-OUT-07.08–.14`, `UT-UID-04.06`, `UT-ST-09.13–.14`, `UT-PL-08.16–.17`, `UT-LOG-03`, `UT-BE-06` | 🟡 parcial (M01, M03, M04) |
| AC-180 | UC 1 | `apple_mail` y `outlook` en `src/mailquery_plugins/`, frontera AST; entry points en M09; cierre en M15a/M16 | M05, M06, M07, M08, M09, M15a, M16 | `UT-BE-06`, `PKG-01`, `UT-PL-08`, `UT-STO-02`, `UT-EML-01`, `UT-ACC-01`, `UT-PL-09`, `UT-PL-10` | 🟡 parcial (M05, M06, M07, M08, M09) |
| AC-181 | UC 1 | Paridad de plugin externo con `PluginContext`, `load_headers`, `body_html`, `excluded_reason`, `Capabilities.execution` | M02, M11, M12, M13 | `UT-PL-07.01–.03`, `UT-MD-14`, `UT-RMT-06`, `UT-DR-11` | 🟡 parcial (M02, M11, M12) |
| AC-182 | UC 1 | Carga dinámica, `check_compatibility()`, degradación parcial `W_PLUGIN_UNAVAILABLE`, `E_DRIVER_UNKNOWN` | M04, M11 | `UT-PL-08.01–.02`, `UT-PL-08.10–.15`, `UT-MD-15` | 🟡 parcial (M04, M11) |
| AC-183 | UC 1 | Fallo total cuando todos fallan y fallo directo en `show`/`attachment` con `errors[]` completo | M11, M12, M13, M14a, M14b | `UT-MD-15`, `UT-RMT-06`, `UT-CLI-28` | 🟡 parcial (M11, M12) |
| AC-184 | UC 1 | `doctor` unificado (`checks[]` comunes + `plugins[]` con `W_PLUGIN_UNAVAILABLE`) | M13 | `UT-DR-11` | ⚪ |
| AC-185 | UC 1 | Prefijo `<driver>:` obligatorio, `state.json` `schema: 3` por driver, `new` `cursors`, retirada `schema: 1` | M03, M09, M10, M11, M13, M15a, M15b, M15c, M15e | `UT-UID-04.01–.06`, `UT-ST-09`, `UT-DRV-01`, `UT-MD-15`, `UT-CLI-28` | 🟡 parcial (M03, M09, M10, M11) |
| AC-186 | UC 1 | Sobre plano JSON de error (`ok`, `command`, `code`, `errors`, `hint`), `E_CLIENT_NOT_RUNNING`, `E_CLIENT_BUSY`, `plugin_code` (mapeo de fallos de store a `PluginError` en M05) | M01, M02, M05, M06, M08, M13, M14a, M14b, M15a–M15e | `UT-OUT-07.01–.04`, `UT-ERR-05`, `UT-STO-02.03–.04`, `UT-STO-02.08`, `UT-CLI-28`, `test_mcp_server` | 🟡 parcial (M01, M02, M05, M06, M08) |
| AC-187 | UC 1 | Warnings extensibles `W_*` por mensaje y sesión (`PluginContext.emit_warning`), sin catálogo de clientes en `warnings.py` | M01, M02, M05, M06, M07, M08, M11 | `UT-OUT-07.05–.07`, `UT-OUT-07.14`, `UT-PL-07.01`, `UT-PL-09`, `UT-PL-10`, `UT-EML-01`, `UT-ACC-01` | 🟡 parcial (M01, M02, M05, M06, M07, M08, M11) |
| AC-188 | UC 1 | `--version` sin `backend` ni filtro SO, `mailboxes` sin `excluded_stores`, `source.location` | M04, M10, M11, M12, M13, M14a, M14b, M15a–M15e | `UT-PL-08.03–.04`, `UT-MBX-06`, `UT-FLD-04`, `UT-CLI-28` | 🟡 parcial (M04, M10, M11, M12) |
| AC-189 | UC 1 | Plugin instalado y no declarado nunca se importa ni instancia | M04, M13 | `UT-PL-08.03`, `UT-PL-08.05`, `UT-CLI-28`, `UT-DR-11` | 🟡 parcial (M04) |
| AC-190 | UC 1 | `__version__` en `3.0.0a9`, límites de código `AGENTS.md`, documentos consumidores y suite completa | M16 | `PKG-02`, `DOC-01…DOC-32`, suite completa | ⚪ |
| AC-191 | UC 2 | Coste cero con `enabled = false` (sin importar `telemetry`, sin `MAILQUERY_CALLER`, sin medir ni crear archivos) | M18 | `UT-LOG-07` | ⚪ |
| AC-192 | UC 2 | Validación estricta `[runtime.telemetry]`, exclusión de `config`/CLI/MCP/Skill, preservación en `config_writer` | M17, M18 | `UT-CFG-12` | ⚪ |
| AC-193 | UC 2 | Registro JSONL de 11 claves en éxito y error post-config, `response_bytes`/`chars` exactos, `result` estructurado | M17, M18 | `UT-LOG-07` | ⚪ |
| AC-194 | UC 2 | Registro CSV RFC 4180 de 11 columnas (`result` JSON compacto en 1 columna), cabecera y rotación 5 respaldos independiente | M17, M18 | `UT-LOG-07` | ⚪ |
| AC-195 | UC 2 | `source: "mcp"` vs `"cli"` sin duplicar, exclusión de comandos no cubiertos y escritura best-effort | M18 | `UT-LOG-07` | ⚪ |
| AC-196 | UC 2 | Cobertura automática de cualquier plugin sin cambios en plugins, AST en verde y `__version__` sin cambios | M18 | `UT-LOG-07`, `UT-BE-06` | ⚪ |

Tras el cierre del lote 1, M01, M02, M03 y M04 están implementados e integrados en `feature/plugins-agnosticos-y-telemetria-batch-1` y aportan la cobertura parcial de AC-179, AC-181, AC-182, AC-185, AC-186, AC-187, AC-188 y AC-189; el resto de ACs sigue pendiente y ningún AC se cierra en el lote 1. Tras el cierre del lote 2, M05, M06, M07 y M08 están implementados e integrados en `feature/plugins-agnosticos-y-telemetria-batch-2` y amplían la cobertura parcial de AC-180, AC-186 y AC-187; ningún AC se cierra en el lote 2. Tras el cierre del lote 3, M09, M10, M11 y M12 están implementados e integrados en la rama de unidad con el merge `452ea87` y amplían la cobertura parcial de AC-180, AC-181, AC-182, AC-183, AC-185, AC-187 y AC-188; ningún AC se cierra en el lote 3.
