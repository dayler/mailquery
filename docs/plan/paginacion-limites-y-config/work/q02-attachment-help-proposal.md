# Q-02 proposal: configuration note in `attachment --help`

## Sentence as implemented

The `attachment` help explains the configuration in its `Notes:` list:

```
  - The command is gated by [commands.attachments].enabled and bounded by the
    limits of the [commands.attachments] section in ~/.mailquery/config.toml.
```

The text lives in `_ATTACHMENT_EPILOG` in `src/mailquery/cli_help.py`, which
`src/mailquery/cli.py` imports. The constant was moved from `cli.py` to
`cli_help.py` because that module keeps the help texts apart from the parser.

## File lines

**Table: Line counts of the files touched**

**Tabla: Evidencia de la nota de ayuda**

| File | Before | After |
|---|---|---|
| `src/mailquery/cli_help.py` | 206 | 224 |
| `src/mailquery/cli.py` | 3287 | 3271 |
| `tests/test_docs_paginacion_config.py` | 252 | 259 |

## Gates

1. `python3 scripts/run-test.py one tests/test_docs_paginacion_config.py`: `Ran 9 tests in 0.768s` / `OK`.
2. `python3 scripts/run-test.py one tests/test_integration.py`: `Ran 103 tests in 9.828s` / `OK`.
3. `python3 scripts/run-test.py one tests/test_cli.py`: `Ran 202 tests in 21.945s` / `FAILED (failures=1)`.

The only failure is `tests.test_cli.HelpContractTests.test_ut_atc_09_02_attachment_help_matches_the_prd`,
which compares the help with a literal copy of the PRD section at
`tests/test_cli.py:234` (`_ATTACHMENT_HELP_EXPECTED`). It fails until that
literal copy and the PRD section are updated to the new text.

## Catalog

`DOC-32.09` is covered by
`test_doc_32_09_attachment_help_names_configuration_keys` in
`tests/test_docs_paginacion_config.py`.