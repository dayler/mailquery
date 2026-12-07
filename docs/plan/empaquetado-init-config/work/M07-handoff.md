# M07 — Handoff

- **Estado:** completo; implementación, tests y brief en `20f94d9`; evidencia, propuestas y este handoff en el commit siguiente.
- **Hecho:** `src/mailquery/config_cli.py` (679 líneas) con `path`/`list`/`get`/`set`/`add`/`remove`; `_DOCTOR_EPILOG` movido a `cli_help.py`; `cli.py` 3.317→3.315 con `_ALL_COMMANDS`; `tests/test_config_cli.py` con `UT-CFG-10` (11) y `UT-CLI-24` (1).
- **Compuertas:** módulo y grupos `OK`; suite `Ran 2207 tests` con exactamente los 16 fallos D-09 y 12 skips; cobertura `config_cli.py` 89.5 %; `verify-milestone.py` sin `--suite-log` da `PASS` y con el log solo alerta por los fallos conocidos de la base; `git diff --check` exit 0.
- **Pendiente (orquestador):** aplicar `work/M07-proposals.md` en `docs/changes/init-y-config-cli.md`, `docs/tests/cli-config.md` y `docs/tests/acceptance-matrix.md`; conciliar AC-153/AC-154/AC-155/AC-160.
- **Siguiente comando sugerido:** `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/empaquetado-init-config-batch-2 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`
- **Fallos abiertos:** solo los 16 smoke de D-09; ningún fallo nuevo.
- **No tocar:** `config.py`, `config_writer.py`, `COMMANDS` (M09 promueve `config` e `init`).