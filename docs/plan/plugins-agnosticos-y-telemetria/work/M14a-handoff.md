# Handoff M14a — `mcp_server.py` y tests de MCP

- **Estado:** cerrado. Rama `feature/plugins-agnosticos-y-telemetria-m14a`, commits `aecbb0a` (código y tests) y el commit de cierre `docs(plan)`; base `de1ba2d`. Sin merge, push ni tags.
- **Evidencia:** `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M14a.md`. **Propuestas:** `work/M14a-proposals.md`.

## Qué se hizo

1. **`src/mailquery/mcp_server.py`** (611 líneas, base 637): cero `sys.platform` directo. `SubprocessToolRunner.run` usa `_platform.subprocess_window_kwargs()`; `_check_argv_length` usa `_platform.command_line_fits([sys.executable, "-P", "-m", "mailquery", "--compact", *argv])`; retirados `_MAX_WINDOWS_COMMAND_LINE`, `_DEFAULT_ARG_MAX` y `_arg_max`.
2. **Sobre plano confirmado:** `_error_result` emite `MailqueryError.to_payload` → `{ok, command, code, errors, hint}`; `_rpc_error` mantiene `error.code` (negativo) solo para errores JSON-RPC. Sin `backend` ni `E_OUTLOOK_NOT_RUNNING`/`E_CLIENT_NOT_RUNNING` propios.
3. **4 módulos de tests sincronizados** (`test_mcp_server.py` 1976 ≤ 1979; `test_mcp_matches.py` 318; `test_mcp_max_bytes.py` 374; `test_mcp_text_any.py` 334): 119 tests en verde; config prefijada, registro inyectado, uids `apple_mail:<id>`, `close_logging_handlers`, aserciones planas.

**Tabla: Contrato y cobertura de M14a**

| Medida | Resultado |
|---|---|
| `sys.platform` en `mcp_server.py` | 0 |
| Aserciones `["error"]` base → cierre | 63 → 7 (las 7 restantes son JSON-RPC: `-32700`, `-32600`, `-32601`, `-32602`) |
| Aserciones `["error"]["code"]` base → cierre | 41 → 7 (mismas 7 de protocolo) |
| Gate 1 | `Ran 119 tests in 11.999s` — `OK` (`m14a-gate1.log`) |
| Cobertura `mcp_server.py` | 93.5% (355 stmts, 16 miss, 180 ramas, 19 BrPart; `m14a-cov.log`) |
| verify-milestone | `status: PASS`, `clean: True`, `python_files_checked: 5`, diff +205/−190 (`m14a-verify.log`; re-verificado tras cierre en `m14a-verify-final.log`) |

## Patrón del fixture (para M14b/M15/M16)

- Los 4 módulos definen el mismo helper duplicado `_apple_mail_entry(fixture)`: factory que construye `AppleMailBackend(context, mail_root=fixture.mail_root, accounts_db=fixture.accounts_db)` y fija `capabilities["execution"] = "direct"` en la instancia y en la factory; se envuelve en `FakeEntryPoint("apple_mail", plugin=factory, version="3.0.0")` y se inyecta con `mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry)`.
- Se usa porque `AppleMailBackend` declara `execution = "worker_thread"` y su conexión SQLite es afín al hilo que la abrió; ejecutarlo en worker thread sobre el fixture lanza `SQLite objects created in a thread can only be used in that same thread`. Con `execution="direct"`, `cli_mod.main` corre el backend en el hilo llamador (verificado para `search`, `new`, `mailboxes`, `show`, `doctor`, `attachment`).
- **Pitfall:** `attachment` sobre el fixture con `direct` falla con `E_PLUGIN_FAILED: invalid result for parse_native_id` (el validador exige `str` y el backend devuelve `int`); no usar esa ruta de éxito en tests nuevos sin corregir antes el contrato.
- No se tocaron `tests/fakes/**`, `tests/fixtures/**` ni `cli.py`: si M16 quiere eliminar la duplicación del helper, debe crear un módulo de soporte en `tests/` fuera de estos 4 archivos.

## Límites y fuera de alcance

- No se ejecutó ni tocó la suite legada (integration/content/harness/smoke/CLI): sigue roja por diseño hasta M14b/M15a–e.
- No se modificaron documentos compartidos fuera de `docs/plan/`; todo lo que requiere cambio de prosa o catálogo está en `work/M14a-proposals.md`.
- Sin datos reales de buzón; sin instalación de plugins; sin `MAILQUERY_CALLER=mcp` (M18).

## Fallos abiertos

- **Ninguno dentro del ámbito de M14a:** 4 módulos MCP en verde, 0 skips.
- **Fuera de ámbito (base `de1ba2d`):**
  - Con plugins instalados y CLI real en subproceso sobre el fixture, `search`/`new` fallan con `E_PLUGIN_FAILED` («SQLite objects created in a thread…»), `mailboxes`/`attachment` con `driver 'apple_mail' failed` y `show` funciona. Es un desajuste real entre `Capabilities.execution="worker_thread"` y la conexión SQLite de `AppleMailBackend`; no se tocó el plugin ni `runtime.py`.
  - `attachment` falla con `E_PLUGIN_FAILED: invalid result for parse_native_id` porque `_RESULT_VALIDATORS["parse_native_id"]` (`_valid_str`) no acepta el `int` que devuelve `AppleMailBackend.parse_native_id`.
  - Ambos hallazgos deben triagearse en M06/M14b o en una unidad aparte antes de la suite global de M16.

## Próximos pasos

1. **M14b** (oleada 10, en paralelo): tests de integración, contenido, harness y humo; sustitución de `E_OUTLOOK_NOT_RUNNING` en `tests/test_platform_errors.py`, `tests/test_doctor.py`, `tests/test_smoke.py` y `src/mailquery/data/SKILL.md`.
2. **M15a–M15e:** migrar tests legados de CLI, logging, estado, Outlook y adjuntos.
3. **M16:** aplicar `work/M14a-proposals.md` y `work/M13-proposals.md` (prosa de `21-harness.md`, `docs/tests/mcp-server.md`, matriz AC; test AST de CL-10; cobertura global; `__version__ = "3.0.0a9"`).
4. **M18:** `MAILQUERY_CALLER=mcp` para telemetría.

## Siguiente comando

```bash
cd /Users/dayler/dev/github/mailquery/.worktrees/m14a
python3 scripts/run-test.py one tests/test_mcp_server.py tests/test_mcp_matches.py tests/test_mcp_max_bytes.py tests/test_mcp_text_any.py
python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4
```
