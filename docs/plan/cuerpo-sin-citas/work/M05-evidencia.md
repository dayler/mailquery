# Evidencia cruda — M05

- **Rama:** `feature/cuerpo-sin-citas-m05`, desde `feature/cuerpo-sin-citas-lote-2` en `4b5c9c1`.
- **Línea base:** 1849 tests, `OK (skipped=8)`.
- **Logs:** `/tmp/mailquery-logs/cuerpo-sin-citas/M05/`.

## Grupos del milestone solos

```
$ python -B -m unittest -k ut_md_11 -k ut_mcp_16 tests.test_multidriver tests.test_mcp_server
Ran 5 tests ... OK
```

## Suite del gate

```
$ python -B -m unittest discover -s tests -t .
Ran 1891 tests in 177.566s
FAILED (failures=3, skipped=9)
```

Los tres fallos son los de documentación que admite D-08 hasta M06.

## Código

Ningún cambio en `src/mailquery/mcp_server.py`: `--keep-quoted` está declarado en el
parser de `search`, `new` y `show`, y el servidor genera el esquema y el argv desde el
parser (`_parameter_schema` ya trata un `store_true` como `boolean` y `build_argv` añade
el indicador solo cuando el valor es verdadero; un valor de otro tipo lo rechaza
`_validate_parameter` con `E_USAGE` antes de lanzar el proceso hijo).

## Esquema generado

```
"keep_quoted": {
  "type": "boolean",
  "description": "deliver the body with the text quoted from earlier messages; by default each quote is replaced by [quoted text omitted: N chars]"
}
```

en `search`, `new` y `show`; ausente en `attachment`, `mailboxes` y `doctor`.

## Tests nuevos

- `UT-MCP-16.01`…`.03` (clase `KeepQuotedParameterTests`, `tests/test_mcp_server.py`): AC-103.
- `UT-MD-11.01`…`.02` (clase `PluginQuotedBodyTests`, `tests/test_multidriver.py`): AC-105.
  El caso .02 entrega `quote_segments` y `reply_evidence=True` desde el plugin para
  comprobar que el núcleo los ignora.

## Goldens

Ninguno.
