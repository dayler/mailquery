# Propuestas M01 — documentos compartidos

## `docs/tests/log-output.md`

Añadir tras `UT-OUT-04`:

```markdown
#### UT-OUT-05 — `W_COSTLY_SCAN` y agrupación homogénea de warnings

Requisitos: RF-99, RF-100, AC-140, AC-142, AC-143 · Archivo: `tests/test_warnings.py`

**Tabla: Casos de UT-OUT-05**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `N == 1` conserva cada warning con su formato individual exacto. |
| .02 | P | `W_SENDER_AUTH_FAILED` con `N >= 2` ⇒ `W_SENDER_AUTH_FAILED (<N>): <uid1> (<r1>), <uid2> (<r2>)`. |
| .03 | P | `W_EXTERNAL_LINKS`, `W_SCRIPT_LINK`, `W_LONG_URL`, `W_NON_ASCII_DOMAIN` y `W_HIDDEN_CONTENT` con `N >= 2` ⇒ `W_CODE (<N>): <uid1> (<n1>), <uid2> (<n2>)`. |
| .04 | P | `W_REPLY_TO_MISMATCH`, `W_HTML_NO_TEXT`, `W_ATTACHMENTS_UNAVAILABLE`, `W_BODY_NOT_LOCAL` y `W_EMLX_MISSING` con `N >= 2` ⇒ `W_CODE (<N>): <uid1>, <uid2>`. |
| .05 | P | `W_BODY_UNREADABLE` y `W_EMLX_CORRUPT` con `N >= 2` en formas `... in <uid>` y `... for uid <uid> ...`, incluido S/MIME ⇒ `W_CODE (<N>): <uid1> (<motivo1>), <uid2> (<motivo2>)`. |
| .06 | P | Orden por primera aparición intercalando códigos agrupados y únicos; sin tope artificial de ítems (25 ítems listados completos). |
| .07 | P | Código desconocido repetido ⇒ `W_UNKNOWN (<N>): <detalle1>, <detalle2>`; respaldos `<detalle>`; `warning_code()` reconoce formas individuales y agrupadas. |
| .08 | P | `W_ATTACHMENT_ACTIVE_CONTENT` con `N >= 2` y `attachments` ⇒ `W_ATTACHMENT_ACTIVE_CONTENT (<N>): <sanitized_name_1> (<motivo_1>), ...`; una sola ocurrencia conserva el formato individual; respaldo `attachment <index>` si falta el índice. |
| .09 | P | `W_STORE_EXCLUDED` con `N >= 2` (con y sin ruta) ⇒ `W_STORE_EXCLUDED (<N>): <store_1> (<reason_1>), ...`; `costly_scan_warning()` en bordes 149/150 y 2999/3000 y redondeo a 1 decimal; `assemble_search_warnings()` respeta el orden alcance → truncado → costoso → mensajes. |
```

## `docs/tests/acceptance-matrix.md`

Añadir las filas:

```markdown
| AC-140 | `W_COSTLY_SCAN` en `search` de texto: disparo con `messages_read >= 150` o `duration_ms >= 3000`, formato con segundos a 1 decimal y posición tras alcance/truncado | UT-OUT-05.09 (parte unitaria; completa con pruebas de integración de `search`) | — |
| AC-142 | Agrupación por código con `N >= 2` en `warnings[]`, orden de primera aparición, sin tope de ítems y formato individual intacto con `N == 1` | UT-OUT-05.01 a UT-OUT-05.07 (parte unitaria; completa con la integración de `search`/`new`/`show`) | — |
| AC-143 | `W_ATTACHMENT_ACTIVE_CONTENT` agrupado con `sanitized_name` y `W_STORE_EXCLUDED` agrupado con store y reason | UT-OUT-05.08, UT-OUT-05.09 (parte unitaria; completa con `attachment` y `mailboxes`) | — |
```

Nota: si el orquestador prefiere no incluir AC-140 en esta conciliación (su parte unitaria vive en M01 pero su AC completa en M03), puede limitar la propuesta a AC-142 y AC-143.