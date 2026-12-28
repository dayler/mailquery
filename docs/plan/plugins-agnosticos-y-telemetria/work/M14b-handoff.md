# Handoff M14b — sincronización de tests de integración, contenido, harness y humo

- **Estado:** handoff — sincronización completa; gate con 23 fallos conocidos, todos por bugs preexistentes de `apple_mail` enrutados a M16. Sin merge, push ni tags.
- **Rama:** `feature/plugins-agnosticos-y-telemetria-m14b`; base `5c3ba6f`.
- **Commits:** `ea0b683` (tests, fixtures y goldens) + commit de cierre `docs(plan)` (brief, evidencia, este handoff y propuestas).
- **Evidencia:** `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M14b.md`. **Propuestas:** `work/M14b-proposals.md`.

## Qué se hizo

1. **`test_integration.py`** (2922 líneas, base 2927): harness M14a con plugins reales inyectados (`execution="direct"`), configs con prefijo de driver, aserciones de error planas, `doctor` con `plugins[]`, `mailboxes` sin `excluded_stores`, `new` con `cursors`, `source.location`, `StateStore(home)`, `W_FIRST_RUN` por driver, paridad de claves normalizada y goldens de contrato actualizados.
2. **`test_content_wiring.py`** (2150, base 2173): entry points/uid de Outlook movidos a `tests/fixtures/plugin_harness.py`; `_outlook_backend` ya no construye un backend que `cli.main` no recibe; errores planos; estado schema 3; `W_STORE_EXCLUDED` por `context.emit_warning`; fallback `source.location`; `W_ATTACHMENTS_UNAVAILABLE`; configs prefijadas.
3. **`test_include_mailbox_policy.py`** (330, base 337): entry points y `run_cli` compartidos desde fixtures; registro inyectado; sobre plano en CLI/MCP; configs prefijadas; `close_logging_handlers`.
4. **`test_harness_install.py`** (265, base 265): error plano (`code` + `errors`).
5. **`test_smoke.py`** (1316, base 1317): `version_line_regex` sin `backend` y con `drivers:` (soporta driver no último); `DRIVER` y scopes prefijados; `source.location`; `mailboxes` sin `excluded_stores`; `cursors`; docstring `E_CLIENT_NOT_RUNNING`; error MCP plano.
6. **Fixtures:** `make_fixtures.py` con `DEFAULT_CONFIG`/`LIMIT_1MB_CONFIG` prefijados (sin crecimiento); nuevo `tests/fixtures/plugin_harness.py` (95 líneas) con entry points de Apple/Outlook, `outlook_seed_uid` y `run_cli`. 0 cambios en `src/`.

**Tabla: Resumen de la puerta M14b**

| Medida | Resultado |
|---|---|
| Gate de los 5 módulos | `Ran 181 tests in 25.309s` — `FAILED (failures=23, skipped=4)`; 23 fallos = 20 por bug `parse_native_id` + 3 por bug `recipients` de Apple (`m14b-gate1.log`) |
| Módulos en solitario | integration `103 tests, 22 fallos`; content_wiring `59 tests, 1 fallo`; policy `9 OK`; harness `10 OK`; smoke `0 tests, 4 skipped OK` |
| Límites | `verify-milestone` PASS en `ea0b683` (`clean: True`, `python_files_checked: 7`); 0 crecimiento en los 5 módulos y en `make_fixtures.py` |
| `src/` | 0 archivos modificados |

## Fallos abiertos (todos en M16)

1. **SQLite/afinidad de hilo** (`worker_thread`): `search` → `E_PLUGIN_FAILED` «SQLite objects created in a thread…»; `mailboxes` → «driver 'apple_mail' failed». Reproducido con sonda worker sobre fixture (`m14b-probe-worker.log`); smoke real no ejecutable en este host (`0 tests, skipped=4`).
2. **Validador `parse_native_id`**: `runtime.py:591` exige `str`, `AppleMailBackend.parse_native_id` devuelve `int`; bloquea todo `attachment` (20 fallos: 19 integración + `UT-CW-06.02`).
3. **`recipients()` de Apple devuelve claves `int`**: `show` pasa uid `str`; `to`/`cc` vacíos; bloquea `TC-01.07`, `TC-01.10`, `TC-05.01` (3 fallos). No estaba listado en el brief original; se propone para M16.
4. **`tests/test_packaging.py::PKG-02.03`** (fuera de ámbito, M16): línea sintética con `(backend ...)`; falla con la regex nueva (`m14b-packaging-pkg0203.log`). Actualizar en M16.

No se cambió ninguna aserción para pasar con un bug ni se skipeó la ruta del bug. Los goldens afectados por bugs no se regeneraron.

## Pendientes / siguiente comando

1. El orquestador revisa y enruta los bugs 1–3 a M16 (elegir opción A/B en `work/M14b-proposals.md`).
2. M16 aplica los fixes + `test_packaging.py`, y ejecuta smoke real y la suite global (D-05).
3. Para reproducir la puerta:

```bash
cd /Users/dayler/dev/github/mailquery/.worktrees/m14b
python3 scripts/run-test.py one tests/test_integration.py tests/test_content_wiring.py tests/test_include_mailbox_policy.py tests/test_harness_install.py tests/test_smoke.py
python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4
```
