# Handoff M15b — tests legados de configuración, `init`, `mailboxes` y campos

- **Estado:** handoff por parada del owner (auditoría de tokens). Migración completa y en verde; solo queda el cierre documental y la reconciliación de catálogo. Sin merge, push ni tags.
- **Rama:** `feature/plugins-agnosticos-y-telemetria-m15b`; base `feature/plugins-agnosticos-y-telemetria-batch-4` (`9935d6e`).
- **Commits:** `4fdba01` (6 tests migrados) + commit de cierre `docs(plan)` (brief, evidencia, este handoff y propuestas).
- **Evidencia:** `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15b.md`. **Propuestas:** `work/M15b-proposals.md`.

## Qué se hizo

Migrados mecánicamente los 6 módulos (0 cambios en `src/`): `test_config.py`, `test_config_cli.py`, `test_mailboxes_cli.py`, `test_init_wizard.py`, `test_fields.py`, `test_mailboxes.py`.
- Imports a `mailquery_plugins.apple_mail` / `outlook`, `BackendRegistry`, `PluginContext`, `close_logging_handlers`.
- Scopes y argumentos de cuenta con prefijo `<driver>:`; errores planos (`code`/`errors`/`hint`); `excluded_reason` y `W_STORE_EXCLUDED` en lugar de `excluded_stores`; `cursor`→`cursors` (schema 3) en `new`; `E_CLIENT_NOT_RUNNING`; `(outlook)` en el wizard.
- Helpers reutilizados de `tests/fixtures/plugin_harness.py` (`apple_mail_entry`, `apple_mail_spy_entry`, `outlook_entry`, `outlook_seed_uid`, `run_cli`).
- `test_fields.py` refactorizado para no crecer: 1480 líneas (base 1483). `test_config.py`: 1662 (base 1699).

**Tabla: Resumen de la puerta M15b**

| Medida | Resultado |
|---|---|
| Gate de los 6 módulos | `Ran 226 tests in 14.455s` — `OK` (exit 0); log `m15b-gate.log` |
| Módulos en solitario | config 93 OK; config_cli 15 OK; mailboxes_cli 8 OK; init_wizard 32 OK; fields 57 OK; mailboxes 21 OK |
| `verify-milestone` | `PASS`, `functional_status: PASS`, `clean: True`, `commits: 2`, `python_files_checked: 6` en `4fdba01`; log `m15b-verify-code.log` |
| `src/` | 0 archivos modificados |

## Fallos abiertos

Ninguno en los 6 módulos. No se enmascaró ningún fallo ni se añadió `skipIf`.

## Pendientes / siguiente comando

1. Revisar `work/M15b-proposals.md` y reconciliar filas de `docs/tests/` afectadas (documento compartido; no editado por M15b).
2. Reproducir la puerta:

```bash
UV_CACHE_DIR=/tmp/mplan-plugins-agnosticos-y-telemetria/uv-cache python3 scripts/run-test.py one tests/test_config.py tests/test_config_cli.py tests/test_mailboxes_cli.py tests/test_init_wizard.py tests/test_fields.py tests/test_mailboxes.py
python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4
```

3. Si se relanza: solo queda cerrar catálogo/evidencia; no hay trabajo de código pendiente.
