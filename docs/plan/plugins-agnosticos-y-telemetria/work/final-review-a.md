# Final Review A — verificación integral de invariantes (23 milestones)

**Rama:** `feature/plugins-agnosticos-y-telemetria-final-a` | **Base:** `4f23cd5` | **Diff:** `develop...HEAD` (311 archivos, +31510/−14508).

## Veredicto

**BLOCK** — 1 issue bloqueante de NO-ENMASCARAR (limpieza D-11 pendiente), trivial y sin masking activo; el resto de invariantes críticas verifica OK.

## Issues bloqueantes

1. **NO-ENMASCARAR — guard/skipIf transitorio D-11 nunca retirado.** `tests/test_packaging.py` conserva `try: from mailquery import cli except ImportError: cli = None` (L31–34) y `@unittest.skipIf(cli is None, "the CLI command parser is unavailable")` (L412, L852). D-11 (`DECISIONES.md` L43) y los handoffs M09/M10 comprometen su retirada en M13/M15; sigue presente en el diff final. Hoy es código muerto (cli importa limpio; puerta b5 = packaging 38/38 sin skip), así que no enmascara ningún test, pero incumple «sin skipIf nuevos» y el compromiso documentado. **Fix:** restaurar `from mailquery import cli` estricto y eliminar el guard + los 2 decoradores.

## Verificación CRÍTICO

**Tabla: invariantes críticas verificadas**

| Invariante | Resultado | Evidencia |
|---|---|---|
| Núcleo sin nombres de driver (`RESERVED_DRIVER_NAMES` retirado) | ✅ | 0 matches en `src/`; 0 `== "apple_mail"/"outlook"` en núcleo |
| Resolución por capability `accepts_uuid_prefix` | ✅ | `registry.py`, `config.py`; declarada por ambos plugins |
| Plugins solo importan `mailquery.plugins` | ✅ | 17 `from mailquery.plugins import`, 0 `import mailquery.*` privado |
| Consultas de plataforma confinadas | ✅ | `_platform.py`, `init_wizard.py`, `_version_line` (cli.py) |
| UT-BE-06 AST honesto (4+2) | ✅ | 6 tests, `assertEqual(violations, [])`, sin exclusiones |
| AC-191 coste cero (enabled=false) | ✅ | `telemetry_hooks.start()`→None; UT-LOG-07.50 subprocess |
| AC-192 sin exposición | ✅ | UT-LOG-07.54 (CLI/MCP/SKILL/config/READMEs) |
| `write_json`→str sin doble serialización | ✅ | `telemetry.py` usa `stdout_text`; `response_bytes=len(.encode())` |
| `MAILQUERY_CALLER=mcp` en hijo | ✅ | `mcp_server.py` L108 |
| warnings crudos | ✅ | UT-LOG-07.51 e2e raw warnings |
| `_current_run_id` restablecido | ✅ | `logging_setup._close_handlers` → `"-"` |
| Límites src/tests (legacy sin crecer) | ✅ | search −252, cli −1326, output 0, engine −11 |
| `__version__` 3.0.0a9 | ✅ | `__init__.py` L11 |
| Comentarios src sin citar planes/IDs | ✅ | 0 matches `AC-/RF-/UT-/M0x/D-0x/PRD/milestone` |
| Reconciliaciones citan contrato aprobado | ✅ | `docs/changes/*` estado `implementado`; D-15/D-16 citan RF/AC/UT |

## Hallazgos no bloqueantes

- **TRAZABILIDAD AC-194** cita `UT-LOG-07.20–.33`, pero `.24–.29` no existen (tests reales: `.20–.23`, `.30–.33`, `.53`). La cobertura CSV sí existe; solo es imprecisión del rango.
- Condicionales de skip autorizados (no enmascaramiento): metadata editable de worktree (`_assert_installed_version`, brief M16-2) y host POSIX en Windows (`self.skipTest`).

## Paths

`tests/test_packaging.py` · `tests/test_architecture.py` · `tests/test_telemetry.py` · `src/mailquery/telemetry.py` · `src/mailquery/telemetry_hooks.py` · `src/mailquery/_platform.py` · `src/mailquery/mcp_server.py` · `src/mailquery/logging_setup.py` · `docs/plan/plugins-agnosticos-y-telemetria/{TRAZABILIDAD,DECISIONES}.md`
