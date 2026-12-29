# Review M15e (Pass A) — tests legados de CLI, `logging` y `state`

**Veredicto:** APPROVE.

**Base:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama:** `feature/plugins-agnosticos-y-telemetria-m15e`.

## Verificación de ACs

- **AC-179** (`UT-LOG-03` sin `backend=`): ✅ `tests/test_logging.py` `test_ut_log_03_02_*` exige `event=start command=search drivers=apple_mail$` y `assertNotIn("backend=", text)`.
- **AC-185** (`schema: 3`, `<driver>:` obligatorio): ✅ `tests/test_state.py` afirma `STATE_SCHEMA == 3`, `cursors` por driver y uids prefijados.
- **AC-186** (sobre plano de errores): ✅ `tests/fixtures/cli_harness.py` `assert_error` verifica `ok/command/code`, `error_message` lee `errors[0]`; stderr `core [E_USAGE]`.
- **AC-188** (`--version`, `source.location`, sin `excluded_stores`): ✅ `--version` corre sin backend (code 0), `source.location` afirmado, cero `excluded_stores`.

## NO-ENMASCARAR

- ✅ Sin `skipIf`/`skipUnless`/`skip(` en los 3 módulos.
- ✅ `UT-CLI-22.04` conserva la aserción `exit_code == 0` para `attachment apple_mail:2714` (no debilitada); falla por bug preexistente `parse_native_id` int vs str (`runtime.py:591` / `base.py:277`). Evidencia en `evidencia/M15e.md` y propuesta de fix en `work/M15e-proposals.md` §2, enrutada a M16 (D-05).

## NO-CRECEN / límites

- ✅ `test_cli.py` 4229 (≤ 4536); `test_state.py` 949 (≤ 1176); `test_logging.py` 965 (≤ 1050); `tests/fixtures/cli_harness.py` 142 (nuevo ≤ 1050).
- ✅ 0 cambios en `src/` y `scripts/` (diff solo `docs/plan/` + `tests/`).
- ✅ `verify-milestone.py` PASS (`functional_status: PASS`, `clean: True`, evidence PASS 13/35, proposals present); `git diff --check` limpio.

## Sync de catálogos

- ✅ §1–§6 en `work/M15e-proposals.md` (no en documentos compartidos); `work/execution-log.jsonl` intacto.
- ✅ Retirados `UT-DRV-05.01/.03/.04/.06/.07/.08` y `UT-ST-06.06/.07`; conservado `UT-DRV-05.02`.

## Observación menor (no bloqueante)

- `tests/test_cli.py:1655` deja un `if __name__ == "__main__": unittest.main()` a mitad de archivo (resto de un corte), sin guard al final. Código muerto protegido por `__main__`; sin efecto en la recolección. Limpiar en M16 si toca el archivo.

## Veredicto

APROBAR. Sin issues bloqueantes.
