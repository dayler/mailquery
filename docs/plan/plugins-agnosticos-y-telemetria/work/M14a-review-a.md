# Revisión M14a (ronda 1) — reviewer-a

- **Revisor:** `reviewer-m14a-a`. **Rol:** solo lectura; sin cambios en código ni en otros documentos.
- **Objeto:** diff `3013c24...HEAD` (commits `aecbb0a` código+tests y `c0560ae` docs) en el worktree `.worktrees/m14a`.
- **Base verificada:** `3013c24` (punta batch-4; idéntica en código a `de1ba2d` salvo el refresco del brief).

## Veredicto global

**APROBADO** — con 1 hallazgo menor (documentación). Ningún hallazgo bloqueante ni mayor.

## Comprobaciones A–F

**Tabla: Comprobaciones de la revisión M14a**

| Punto | Veredicto | Evidencia (fichero:función/línea) |
|---|---|---|
| A1. Cero `sys.platform` directo | ✅ | `mcp_server.py` sin `sys.platform`/`platform.system` (grep 0); `SubprocessToolRunner.run` L111 `kwargs.update(_platform.subprocess_window_kwargs())`; `_check_argv_length` L386–392 usa `_platform.command_line_fits([sys.executable,"-P","-m","mailquery","--compact",*argv])` (llamada en `build_argv` L227) |
| A2. Retirada de constantes sin referencias colgantes | ✅ | `_MAX_WINDOWS_COMMAND_LINE`, `_DEFAULT_ARG_MAX`, `_arg_max` fuera de `mcp_server.py`; grep en todo `src/`+`tests/` solo las propias de `_platform.py` (`_arg_max` L176, `WINDOWS_COMMAND_LINE_MAX` L32, `DEFAULT_ARG_MAX` L34) |
| A3. Semántica de subproceso/argv preservada | ✅ | Windows: `subprocess_window_kwargs` (`_platform.py` L258–266) devuelve exactamente el `creationflags` retirado; POSIX: `command_line_fits`/`command_line_length` (`_platform.py` L183–213) usa el mismo umbral (`> limit` ⇒ `E_USAGE`). Nota: la contabilidad POSIX queda 4 bytes más conservadora (terminador por cada argumento fijo), irrelevante frente a `SC_ARG_MAX` |
| A4. `_error_result` sobre plano vía `MailqueryError.to_payload` | ✅ | `_error_result` L543–548 → `error.to_payload(tool)`; `errors.py` `to_payload` L186–194 → `build_error_payload` L114–151 devuelve `{ok, command, code, errors, hint}` |
| A5. `_rpc_error` conserva `error.code` solo para JSON-RPC | ✅ | `_rpc_error` L555–556 `{"error":{"code","message"}}`; únicos 7 usos de `["error"]["code"]` en tests con códigos negativos `-32700/-32600/-32601/-32602` |
| A6. Sin `backend` ni errores propios de cliente en `mcp_server.py` | ✅ | grep sin `backend`, `E_OUTLOOK_NOT_RUNNING`, `E_CLIENT_NOT_RUNNING`; `serve` L121–133 y `tool_definitions` L136+ no añaden `backend` |
| B1. 41 aserciones anidadas → planas; 7 restantes JSON-RPC | ✅ | 41 `["error"]["code"]` (33+3+2+3) → `code`/`errors`/`hint` planos; quedan 7 `["error"]["code"]` (test_mcp_server.py L190/196/203/206/212/223/652), todas protocolo |
| B2. Config `<driver>:`, uids prefijados, pass-through | ✅ | `_APPLE_MAIL_CONFIG` con `[scope."apple_mail:…"]` en los 4 módulos; uids `apple_mail:<id>`; `cursors`/`source.location`/sin `excluded_stores` verificados por paridad literal con el hijo (sin aserciones dedicadas; grep 0 de `excluded_stores` en tests MCP) |
| B3. Import `cli` post-M13 válido | ✅ | `cli_mod.main` (`cli.py` L667), `cli_mod.close_logging_handlers` (def `cli_doctor.py` L68, reexport `cli.py` L28), `cli_mod.BackendRegistry` (import `cli.py` L25) |
| B4. Fixture `_apple_mail_entry` fuerza `direct` + inyecta registro | ✅ | `capabilities["execution"]="direct"` (test_mcp_server.py L63, matches L50, max_bytes L45, text_any L59); `mock.patch.object(cli_mod,"BackendRegistry",…)` (test_mcp_server.py L1227, matches L93, max_bytes L77, text_any L120) |
| C1. Límites de líneas | ✅ | `mcp_server.py` 611 ≤800 (base 637); `test_mcp_server.py` 1976 ≤1979 (base 1979, NO-CRECEN); `test_mcp_matches.py` 318, `test_mcp_max_bytes.py` 374, `test_mcp_text_any.py` 334 ≤1050 (verificado con `wc -l`/`git show`) |
| C2. Líneas ≤120 y anidamiento ≤4 | ✅ | 0 líneas >120 y 0 funciones con anidamiento >4 en los 5 ficheros (comprobación AST propia) |
| D1. IDs en comentarios | ✅ | `src/mailquery/mcp_server.py` sin `AC-`/`RF-`/`UT-`/`TC-`/`ADR-`/milestone/plan (grep 0); tests solo `UT-MCP-01…22,27` y `AC-*` válidos, sin `UT-MCP-28` nuevo ni milestones en comentarios |
| D2. Sin datos reales de buzón | ✅ | Solo sintético (`fixture@icloud.com`, `fixture@gmail.com`, `On My Device`, `nobody@example.com`, `graph:Graph (user@example.com)`) |
| D3. Títulos de tablas | ✅ | `**Tabla: …**` en evidencia, handoff y proposals |
| E1. Hallazgos fuera de ámbito sin tocar | ✅ | `mailquery_plugins/**` y `plugins/runtime.py` intactos (diff 0); los 2 hallazgos registrados en handoff L39–42, evidencia L52–54, proposals L54 |
| E2. Routing propuesto razonable | ✅ | `execution="direct"` sobre el fixture mantiene afinidad de hilo SQLite; pitfall de `attachment` documentado; no se exige fix aquí |
| F1. Puertas | ✅ | Evidencia: Gate 1 `Ran 119 OK`, cobertura `mcp_server.py` 93.5%, `verify-milestone` PASS/clean. No re-ejecuté suite/coverage (regla AGENTS.md); ejecuté `git diff --check` (exit 0) y comprobaciones de solo lectura |

## Hallazgos

1. **Menor** — `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M14a.md:16` y `:28` — La evidencia afirma que `test_mcp_server.py` tiene «base 1962», pero la base real (`de1ba2d`/`3013c24`) es **1979**. El fichero decreció 1979 → 1976 (3 líneas), por lo que el NO-CRECEN se cumple; solo está mal el número de base citado. **Fix sugerido:** corregir a «1976 (base 1979; ≤ 1979)».

## Notas (sin hallazgo)

- La contabilidad POSIX de `command_line_fits` suma 4 bytes más que la fórmula retirada (terminador por cada uno de `exec`/`-P`/`-m`/`mailquery`/`--compact`). El umbral de rechazo es idéntico y el margen es despreciable; es una mejora de exactitud, no una regresión.
- `cursors`, `source.location` y la ausencia de `excluded_stores` no tienen aserciones dedicadas en los 4 módulos MCP: se verifican por paridad literal con la salida del hijo (pass-through), tal y como declara la evidencia. Correcto para el alcance de M14a.

## Ronda 2 (confirmación)

**Veredicto final: APROBADO.**

- **Hallazgo nº1 resuelto:** el commit `40cdb56 docs(plan): correct M14a evidence base line count for test_mcp_server` corrige exactamente `evidencia/M14a.md` L16 («base 1962, tope 1979» → «base 1979, tope 1979») y L28 («1976 (base 1962; ≤ 1979)» → «1976 (base 1979; ≤ 1979)»). Verificado: `git show 40cdb56` solo toca ese fichero (2 inserciones, 2 borrados); `grep 1962` en el directorio del plan no devuelve restos en `evidencia/` (la única coincidencia es la descripción del hallazgo en este mismo fichero, L38, que es el registro histórico correcto).
- **Base real confirmada:** `git show de1ba2d:tests/test_mcp_server.py | wc -l` = 1979, `git show 3013c24:...` = 1979, `HEAD` = 1976. «base 1979» es correcto y el NO-CRECEN se cumple (decreció 3 líneas).
- **Sin hallazgos adicionales:** no hay otros hallazgos pendientes; el código quedó APROBADO en ronda 1 sin hallazgos bloqueantes ni mayores.

