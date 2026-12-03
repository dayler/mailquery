# Trazabilidad — warnings-costly-scan-grouping

**Tabla: AC → milestone → tests → estado**

| AC | Parte | Milestone | Tests | Estado |
|---|---|---|---|---|
| AC-140 | Emisión de `W_COSTLY_SCAN` en `search` plano, `--group-by` y `--count` (`messages_read >= 150` o `duration_ms >= 3000`, `mode == "text"`), formato, posición, negativos (`metadata`, bajo umbral, `new`/`show`/`attachment`/`mailboxes`/`doctor`) y paridad macOS/Windows/plugin | M01, M03 | `UT-OUT-05.09` (`tests/test_warnings.py`), `UT-SR-30.01`…`UT-SR-30.08` (`tests/test_warnings_search.py`) | 🟢 |
| AC-141 | Sin estado ni cooldown (dos corridas consecutivas emiten `W_COSTLY_SCAN` sin crear/modificar `state.json` ni historial en `~/.mailquery/`) y sin claves nuevas de configuración (`[search.hints]` ⇒ `E_CONFIG_INVALID`) | M03 | `UT-SR-30.09`, `UT-SR-30.10` (`tests/test_warnings_search.py`) | 🟢 |
| AC-142 | Agrupación homogénea en `search`, `new` y `show` para códigos repetidos `N >= 2` (`W_CODE (<N>): <item_1>, ...`), formato por código, orden de primera aparición, sin tope artificial, exclusión de elementos omitidos por `--limit` y formato individual preservado con `N == 1` | M01, M02, M05 | `UT-OUT-05.01`…`UT-OUT-05.07` (`tests/test_warnings.py`), `UT-OUT-06.01`…`UT-OUT-06.03` (`tests/test_warnings_integration.py`), `UT-SR-30.11`, `UT-SR-30.14` | 🟢 |
| AC-143 | Agrupación en `attachment` (`W_ATTACHMENT_ACTIVE_CONTENT (<N>): <sanitized_name_1> (<motivo_1>), ...`) y en `mailboxes`/comandos con varios stores excluidos (`W_STORE_EXCLUDED (<N>): <store_1> (<reason_1>), ...`) | M01, M02, M05 | `UT-OUT-05.08`, `UT-OUT-05.09` (`tests/test_warnings.py`), `UT-OUT-06.04`, `UT-OUT-06.05` (`tests/test_warnings_integration.py`) | 🟢 |
| AC-144 | Interacción con `--max-bytes N` en `search` (plano y `--group-by`), `new` y `show`: agrupación solo sobre elementos entregados (mensajes o grupos omitidos excluidos), medición UTF-8 sobre la forma agrupada definitiva y conservación de `W_COSTLY_SCAN` | M02, M05 | `UT-OUT-06.06`…`UT-OUT-06.08`, `UT-OUT-06.10` (`tests/test_warnings_integration.py`), `UT-SR-30.12`, `UT-SR-30.13` | 🟢 |
| AC-145 | Paridad en `--compact` y servidor MCP (`mailquery mcp serve`); documentación actualizada en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` sin textos obsoletos | M04, M05 | `DOC-29.01`…`DOC-29.03` (`tests/test_warnings_docs.py`), `UT-OUT-06.09` y `UT-MCP-23.01`…`UT-MCP-23.02` (`tests/test_warnings_integration.py`) | 🟢 |

- **Paridad macOS:** AC-140 se apoya en la misma ruta de `run_search`, independiente del driver; los tests de paridad usan el doble de Outlook (Windows) y un plugin. macOS no tiene doble propio; su cobertura es el código compartido.
