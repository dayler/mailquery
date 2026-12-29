# Handoff M15c — cierre

## Hecho

- Los 8 módulos legados están migrados al contrato agnóstico, con 0 cambios en `src/` y `scripts/`.
- `test_group_count.py` (65 tests) verde y `test_search.py` (175/176) en verde; los 6 módulos previos siguen en verde.
- Gate de 8 módulos: 371 tests, 370 OK y 1 known-failure (21.044s), log `m15c-current.log`.
- Límites: `test_search.py` 3873 ≤ 3876; `test_group_count.py` 1829 ≤ 1830; `test_multidriver.py` 1591 ≤ 1596.
- Migración aplicada: `BackendRegistry` sin `platform=`, scopes con prefijo de driver, fixtures Apple/Outlook con entradas spy, `run_search`/`run_new`/`run_show`/`run_mailboxes` con `registry=`, errores planos, `source.location`, `cursors` schema 3, `W_FIRST_RUN` con driver, `close_logging_handlers`, `dedupe_key` y espía de `load_body`.

## Pendiente

1. Revisar/cerrar el known-failure de `apple_mail` en M16 (propuesta en `work/M15c-proposals.md`):
   `test_ut_sr_11_01_declared_account_folder_in_scope_returns_the_fields_in_order` falla en `message["to"] == []` por `recipients()` con claves `int` vs uid nativo `str`. No se enmascaró.
2. Sync del catálogo `docs/tests/plugin-runtime.md` (UT-MD-01/03/04/06) y marcas de búsqueda: todo en `work/M15c-proposals.md`; ningún documento compartido fue editado.

## Comandos

```bash
python3 scripts/run-test.py one tests/test_search.py tests/test_group_count.py tests/test_multidriver.py tests/test_search_matches.py tests/test_show_native_id.py tests/test_search_cursor.py tests/test_search_limits.py tests/test_search_text_any.py
python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 --evidence docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15c.md --evidence-max-lines 35 --proposals docs/plan/plugins-agnosticos-y-telemetria/work/M15c-proposals.md
```

## Fallos abiertos

- Solo el known-failure anterior; gate con exit 1 únicamente por él.
