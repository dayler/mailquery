# Review M15a (Pass A: código/tests/ACs) — reviewer-m15a

- **Veredicto:** APPROVE (sin issues blocking).
- **Rama/worktree:** `feature/plugins-agnosticos-y-telemetria-m15a`, `.worktrees/m15a`. Base `feature/plugins-agnosticos-y-telemetria-batch-4` (`9935d6e`).

## Verificaciones

1. **0 cambios en `src/`:** `git diff --name-only base...HEAD -- src/` vacío. ✓
2. **Migración mecánica correcta** (diff + grep sobre archivos actuales):
   - `BackendRegistry` desde `mailquery.backends.registry` en los 5 tests + `run_cli.py` + `outlook_cli_harness.py`. ✓
   - `mailquery_plugins.*` (outlook / apple_mail) en los 5 módulos. ✓
   - Sobre plano `code`/`hint`: sin `payload["error"]["code"]` residual; aserciones usan `payload["code"]`/`payload["hint"]`/`error["hint"]`. ✓
   - `<driver>:` obligatorio (`outlook:`, `apple_mail:` en scopes/uid). ✓
   - `W_STORE_EXCLUDED` (10) y `E_CLIENT_NOT_RUNNING` (8) en `test_outlook.py`. ✓
   - `schema: 3` y `source.location` presentes. ✓
   - Sin `excluded_stores`/`get_backend`/`native_driver`/`native=` como API (solo nombres y docstrings conceptuales). ✓
3. **Límites NO-CRECEN:** `test_outlook.py` 7767 ≤ 7769, `test_plugins.py` 1767 ≤ 1802, `test_backends.py` 912, `test_uid.py` 424, `outlook_cli_harness.py` 246 (nuevo); `verify-milestone.py` → status PASS (7 archivos py, línea ≤ 120, anidamiento ≤ 4).
4. **NO-ENMASCARAR:** exactamente 1 skip (`@unittest.skipUnless(sys.platform=="win32")` OL-05.02, preexistente de host); 0 `skipIf`/`skipUnless`/`expectedFailure` añadidos; aserciones no debilitadas (los fallos muestran aserción estricta fallando sobre bug de núcleo: `E_PLUGIN_FAILED != E_INTERNAL`, `3 != 2`, `3 != 0`, `'' != 'Texto plano de reserva.'`).
5. **ACs:** AC-180/185/186/188 mapeadas a los 5 módulos (errores planos, `<driver>:`, `schema: 3`, `source.location`, `--version` sin `backend`, `mailboxes` sin `excluded_stores`).

## Fallos (82F + 1 skip, 0 errors)

Todos consistentes con known failures de la brief + proposals §6/§7, enrutados a M16 (D-05): watchdog timeout, `MessageNotFound` swallow, `parse_native_id` no llamado en show, `com_call_failed`→`E_PLUGIN_FAILED`, goldens TC-09.03/04, apple_mail `parse_native_id` int|str + fallback HTMLBody→Body. Las firmas inspeccionadas apuntan a `plugins/runtime.py`, `search.py`, `com_proxy.py`, `apple_mail/backend.py`, `body.py` — bugs de núcleo, no roturas de la migración (0 `src/` tocado).

## Observaciones (no blocking)

1. `tests/test_body_sources.py` queda en 1047/1050 (3 líneas de margen); riesgo a futuro para M16.
2. El gate `one` persiste solo salida acotada (3 de 82 tracebacks en `m15a2-r1-gate-final.log`); el "82 = known" descansa en evidencia categorizada + `m15a2-final-filtered.log`. Recomendar a M16 capturar la lista completa vía `suite` para trazabilidad.
3. Taxonomía algo gruesa: OL-32.04/05/06 (cache/not-found) se agrupan bajo "parse_native_id en show"; OL-32.06 (`E_CLIENT_BUSY` vs `E_LOCKED`) es un mapeo de razón de caché distinto. Sigue siendo bug de núcleo, no enmascaramiento.

## Paths

- Evidencia: `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15a.md`
- Proposals: `docs/plan/plugins-agnosticos-y-telemetria/work/M15a-proposals.md`
- Handoff: `docs/plan/plugins-agnosticos-y-telemetria/work/M15a-handoff.md`
