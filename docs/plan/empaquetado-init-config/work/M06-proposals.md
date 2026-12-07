# M06 — Propuestas para documentos compartidos

## `docs/changes/init-y-config-cli.md` (checklist de conciliación)

- **RC-01** (`RF-16`, excepciones no-JSON): M06 implementa y actualiza la ayuda de `mailboxes --text`; la fila sigue `pendiente` hasta que M07/M08 cubran `init` y `config`.
- **RC-02** (`RF-77`): M06 referencia `--account` y `--text` en la ayuda de `mailboxes` manteniendo el JSON por defecto; puede pasar a `implementado`.
- **RC-05** (`12-cli.md`, `mailboxes`): M06 actualiza la fila de `mailboxes` con `--text`/`--account`; la fila de `init`/`config` sigue pendiente de M07/M08.
- **RC-06** (`12.07-ayuda.md`): M06 añade `--account` y `--text` a la ayuda de `mailboxes` (secciones `Options:`, `Examples:` y `Notes:`, ancho ≤ 100); la ayuda raíz y la de `init`/`config` siguen pendientes.
- **RC-10** (`21-harness.md`, `21.4`): M06 implementa que la herramienta `mailboxes` de MCP nunca expone `text` y sí expone `account`; la exclusión de `init`/`config` sigue pendiente.
- **RC-11** (`22-versiones.md`): M06 aporta la fila de `mailquery mailboxes --text`/`--account`; las filas de `init` y `config` siguen pendientes.

## `docs/tests/output-shape.md`

Añadir al final:

```markdown
#### UT-MBX-06 — Vista legible y filtro por cuenta

Requisitos: RF-104, AC-152 · Archivo: `tests/test_mailboxes_cli.py`

**Tabla: Casos de UT-MBX-06**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `mailboxes --account "<label>"` conserva el contrato JSON por defecto (mismas claves de sobre y de cuenta) y deja solo esa cuenta. |
| .02 | P | `--account` resuelve etiqueta (sin distinguir mayúsculas), email único, UUID completo, prefijo de ≥ 8 caracteres y la forma `<driver>:<cuenta>`. |
| .03 | P | `mailboxes --text` termina con exit `0`, imprime texto en inglés agrupado por cuenta con el `path` exacto, marca `*` las carpetas incluidas y no emite JSON. |
| .04 | P | `mailboxes --text --account "<cuenta>"` limita la vista legible a esa única cuenta. |
| .05 | P | `mailboxes --text` con `excluded_stores` cierra la salida con el bloque de stores excluidos y su motivo. |
| .06 | N | Cuenta inexistente ⇒ `E_CONFIG_ACCOUNT_UNKNOWN` (exit `2`), cuenta ambigua ⇒ `E_ACCOUNT_AMBIGUOUS` (exit `2`) y driver inexistente ⇒ `E_DRIVER_UNKNOWN` (exit `2`). |
```

## `docs/tests/mcp-server.md`

Añadir después de UT-MCP-24:

```markdown
#### UT-MCP-25 — `mailboxes` oculta `text` y expone `account`

Requisitos: RF-104, AC-161 · Archivo: `tests/test_mailboxes_cli.py`

**Tabla: Casos de UT-MCP-25**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | El esquema de la herramienta `mailboxes` en `tool_definitions` no contiene `text` y sí expone `account`. |
| .02 | N | `build_argv("mailboxes", {"text": True})` falla con `E_USAGE`; `build_argv("mailboxes", {"account": "Work"})` genera `mailboxes --account=Work`. |
```

## `docs/tests/acceptance-matrix.md`

Añadir las filas:

```markdown
| AC-152 | `mailquery mailboxes --account "<account>"` filtra la salida JSON a esa única cuenta; `mailquery mailboxes --text` y `mailquery mailboxes --text --account "<account>"` terminan con exit `0` e imprimen texto legible en inglés con los `path` exactos y marcador `*` en las carpetas incluidas; una cuenta inexistente o ambigua falla con `E_CONFIG_ACCOUNT_UNKNOWN` o `E_ACCOUNT_AMBIGUOUS` (exit `2`) | UT-MBX-06.01–.06 | — |
| AC-161 | `tools/list` sigue exponiendo las 6 herramientas de lectura sin `init`/`config`, y el esquema de `mailboxes` no incluye `text`; READMEs, `SKILL.md` y la versión alpha documentan los cambios | UT-MCP-25.01–.02; UT-MCP-24.02; DOC de M09 | Parcial: M06 cubre `mailboxes`; M07–M09 completan la fila |
```

## Nota para el orquestador

La fila `AC-161` queda parcialmente cubierta: M06 implementa la exclusión de `text` en MCP; la documentación de `init`, `config` y `mailboxes --text`/`--account` y el incremento de versión corresponden a M07–M09.