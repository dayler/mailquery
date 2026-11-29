# Evidencia cruda — M02 (`--compact` en la CLI)

- **Commit base:** `9c0448c` (tip del lote 1 con M01). **Rama:** `feature/salida-compacta-m02`.
- **Grupos solos:** `-k ut_out_04 -k ut_cli_17` (hoy `ut_cli_19`) → `Ran 9 tests`, `OK` (repetido tres veces).
- **Módulos afectados:** `tests.test_cli tests.test_doctor tests.test_output tests.test_integration tests.test_mcp_server` → `Ran 392 tests`, `OK`.
- **Suite completa:** ver `suite-2.log`; el primer intento (`suite.log`) dio `Ran 1867 tests` con dos fallos de `SMOKE-NEW.07`/`SMOKE-NEW.10` que no son de rendimiento: la instantánea de `~/.mailquery` real cambió durante la corrida porque otra sesión usaba ese home en paralelo; los dos casos pasan solos (`Ran 2 tests`, `OK`, 46.9 s).
- **`git diff --check`:** limpio. **Alcance:** `src/mailquery/output.py`, `src/mailquery/cli.py`, `tests/test_output.py`, `tests/test_cli.py`; nada fuera.
- **Textos de ayuda:** `usage: mailquery [-h] [-v] [--log-level LEVEL] [--compact] <command> ...`; `--compact` = `emit compact single-line JSON without indentation (applies to all JSON outputs; always on in mcp serve)`; las notas de `mcp` y `mcp serve` describen la salida compacta automática y que `compact` no es parámetro.
- **Pruebas manuales:** `mailquery --compact` (sin subcomando), `--compact --unknown`, `--compact --log-level bogus search` y `--compact mcp serve extra` salen compactos; `search --compact` y `--log-level --compact search` salen indentados.
- **Tests nuevos:** `UT-OUT-04.01`–`.02` y `UT-CLI-19.01`–`.05` (AC-108, AC-75).
- **Deuda:** nada de documentación de usuario (M04).
