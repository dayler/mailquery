# Handoff M08 — Asistente `mailquery init`

- **Estado:** completo.
- **Hecho:** `init_wizard.py` (653 líneas), cableado en `cli.py` con crecimiento neto −11, `_NEW_EPILOG` movido a `cli_help.py`, `_ROOT_EPILOG` actualizado y `tests/test_init_wizard.py` (28 tests, UT-CLI-25/26).
- **Compuertas:** `one` verde (28 tests); suite 2235 con los 16 fallos smoke conocidos y 11 skips; cobertura `init_wizard.py` 92.9 %; `verify-milestone.py` sin `--suite-log` en `PASS`.
- **Pendiente:** ninguno en el ámbito de M08. Las propuestas de documentos compartidos están en `work/M08-proposals.md`; M09 promueve `config`/`init` a `COMMANDS` y actualiza documentación y versión.
- **Fallo abierto:** los 16 smoke tests de `tests/test_smoke.py` por Full Disk Access en macOS (D-09); no son regresión.
- **Próximo comando:** el orquestador aplica las propuestas al integrar.