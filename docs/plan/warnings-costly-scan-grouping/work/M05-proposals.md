# Propuestas M05 — documentos compartidos

## `docs/tests/log-output.md`

Añadir tras `UT-OUT-05`:

```markdown
#### UT-OUT-06 — Agrupación de warnings de punta a punta (CLI)

Requisitos: RF-99, RF-100, AC-142, AC-143, AC-144, AC-145 · Archivo: `tests/test_warnings_integration.py`

**Tabla: Casos de UT-OUT-06**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `search --fields all`: 3 `W_SENDER_AUTH_FAILED`, 2 `W_EXTERNAL_LINKS` y 1 `W_REPLY_TO_MISMATCH` se agrupan en orden de primera aparición; con `--limit` menor, las filas omitidas no suman a `<N>`, no aportan ítems y su código no aparece. |
| .02 | P | `new --fields all`: `N >= 2` warnings de mensaje repetidos se agrupan con formato `W_CODE (<N>): <uid> (<detalle>), ...`; `W_FIRST_RUN` queda al final. |
| .03 | P | `show` con varios uid: `W_BODY_UNREADABLE` agrupa formas `for uid` y `in <uid>`; `N == 1` conserva el formato individual; al cortarse por 60.000 caracteres, el mensaje omitido no aparece en `warnings[]` ni en los ítems. |
| .04 | P | `attachment --all`: `N >= 2` adjuntos con contenido activo ⇒ `W_ATTACHMENT_ACTIVE_CONTENT (<N>): <sanitized_name_1> (<motivo_1>), ...`. |
| .05 | P | `mailboxes` y `search` con `N >= 2` stores excluidos ⇒ `W_STORE_EXCLUDED (<N>): <store_1> (<reason_1>), ...`; `W_NO_ACCOUNTS` precede al grupo cuando todo el alcance está excluido. |
| .06 | P | `search --text --max-bytes N` plano: los mensajes omitidos no suman a `<N>` ni aparecen en la lista; tamaño UTF-8 real ≤ `N`; `W_COSTLY_SCAN` se conserva. (Pendiente: Parte B.) |
| .07 | P | `new --max-bytes N`: solo los entregados entran en el grupo; tamaño UTF-8 real ≤ `N`. (Pendiente: Parte B.) |
| .08 | P | `show --max-bytes N`: solo los mensajes de `messages[]` entran en el grupo; tamaño UTF-8 real ≤ `N`. (Pendiente: Parte B.) |
| .09 | P | `mailquery --compact` parsea la misma lista `warnings[]` que la CLI estándar con `W_COSTLY_SCAN` y warnings agrupados. (Pendiente: Parte B.) |
| .10 | P | `search --text --group-by from --max-bytes N`: los grupos omitidos no suman a `<N>` ni aportan ítems; tamaño UTF-8 real ≤ `N`; `W_COSTLY_SCAN` se conserva. (Pendiente: Parte B.) |
```

## `docs/tests/mcp-server.md`

**Colisión de ID:** `UT-MCP-21` ya está usado por `text_any` (línea 281) y `UT-MCP-22` por `matches` (línea 295). El grupo de paridad de warnings debe crearse como **`UT-MCP-23`**, no `UT-MCP-21`, y el brief de la Parte B debe actualizarse antes de lanzarla.

```markdown
#### UT-MCP-23 — Paridad de `warnings[]` en el servidor MCP

Requisitos: RF-99, RF-100, AC-145 · Archivo: `tests/test_warnings_integration.py`

**Tabla: Casos de UT-MCP-23**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `mailquery mcp serve` (`tools/call` de `search`) devuelve `warnings[]` parseado idéntico al CLI estándar con `W_COSTLY_SCAN` y warnings agrupados. |
| .02 | P | `mailquery mcp serve` (`tools/call` de `show` o `mailboxes`) devuelve `warnings[]` agrupado idéntico al CLI estándar. |
```

## `docs/tests/acceptance-matrix.md`

- Actualizar la fila de `AC-142` para añadir `UT-OUT-06.01–.03` a las pruebas que la completan.
- Actualizar la fila de `AC-143` para añadir `UT-OUT-06.04–.05`.
- Añadir las filas ausentes:

```markdown
| AC-144 | `search --max-bytes N`, `new --max-bytes N` y `show --max-bytes N`: agrupación solo sobre lo entregado, tamaño UTF-8 con la forma agrupada ≤ `N` y `W_COSTLY_SCAN` conservado cuando aplica | UT-OUT-06.06–.08, UT-OUT-06.10 | — |
| AC-145 | `mailquery --compact` y servidor MCP (`mailquery mcp serve`) parsean la misma lista `warnings[]` que la CLI estándar; README, README.es y SKILL documentan `W_COSTLY_SCAN` y el formato agrupado | UT-OUT-06.09, UT-MCP-23.01–.02, DOC (M04) | — |
```

- La fila de `AC-141` también está ausente en `docs/tests/acceptance-matrix.md`; corresponde a M01/M03 y debe reconciliarse en la misma pasada.

## `docs/changes/warnings-costly-scan-grouping.md`

- No cambiar estados de `RC-01`…`RC-08` todavía: la unidad no se completa hasta que la Parte B cierre `AC-144`/`AC-145`, la versión y la suite. Al reconciliar, pasar a `implementado`.
- Nota de D-02: el test de paridad `--compact`/MCP de la Parte B debe señalar que `docs/tests/output.md` no es el documento de `--compact`; la referencia correcta es `docs/tests/log-output.md`.