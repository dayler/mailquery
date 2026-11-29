# Trazabilidad — show-varios-uid

**Tabla: AC → milestone → tests → estado**

| AC | Parte | Milestone | Tests | Estado |
|---|---|---|---|---|
| AC-85 | macOS: `show A B C A` con `C` inexistente: exit 0, `content_notice`, `A` y `B` una vez y en orden, `C` en `failed[]` con el error de `show C`, `not_delivered: []` | M04 | UT-CLI-16.01 | 🟢 |
| AC-85 | macOS: un lock y una apertura del driver por ejecución | M04 | UT-CLI-16.02 | 🟢 |
| AC-85 | Windows: lo mismo sobre el doble de Outlook, con una sesión | M05 | OL-40.01 | 🟢 |
| AC-85 | `show A --fields subject B` igual a `show A B --fields subject` | M04 | UT-CLI-16.03 | 🟢 |
| AC-86 | `show C` inexistente: mismo objeto de error y exit (`E_USAGE`, 2) que antes; `show C D`: el error de `C` | M04 | UT-CLI-16.05 | 🟢 |
| AC-87 | 51 uids: `E_USAGE` con `show accepts at most 50 uids, got 51`, sin crear `~/.mailquery` ni abrir el cliente, también con 50 repetidos | M04, M06 | UT-CLI-16.06, .07; UT-MCP-15.07 | 🟢 |
| AC-87 | `show A X` con `X` de formato inválido: el `E_USAGE` de `X` sin abrir el cliente | M04 | UT-CLI-16.08 | 🟢 |
| AC-87 | `--fields foo` con 51 uids: el error de `--fields` | M04 | UT-CLI-16.09 | 🟢 |
| AC-88 | Cinco cuerpos de más de 20.000 y un inexistente tras el cuarto: tres entregados truncados, `not_delivered` con el cuarto, el inexistente y el quinto, `failed: []` | M04 | UT-CLI-16.12 | 🟢 |
| AC-88 | Con `--fields subject`: cinco entregados, `not_delivered: []`, el inexistente en `failed[]` | M04 | UT-CLI-16.12 | 🟢 |
| AC-89 | Sin `--fields`: exactamente la fila mínima, en orden | M03 | UT-FLD-09.01, .02 | 🟢 |
| AC-89 | `--fields all`, `--fields headers` y `--fields body_text` | M03 | UT-FLD-09.03, .04, .05 | 🟢 |
| AC-89 | Cuerpo truncado: `body_truncated: true` y ningún warning de truncado | M03 | UT-FLD-09.07 | 🟢 |
| AC-90 | `tools/list`: `uid` de `show` `array` de `string` obligatorio, el de `attachment` `string`; descripción de `show` | M06 | UT-MCP-15.01 | 🟢 |
| AC-91 | `show A B C --strip-links`: URLs sustituidas, warnings de la llamada primero, después los de `A` y los de `B` con su uid, ninguno de `C` | M04 | UT-CLI-16.15 | 🟢 |
| AC-91 | S/MIME, `W_HTML_NO_TEXT` y `W_ATTACHMENTS_UNAVAILABLE` terminan en ` in <uid>` en `search`, `new` y `show` | M02 | UT-SR-18.01, .02, .03, .06; OL-39.01, .04, .05 | 🟢 |
| AC-91 | `W_BODY_UNREADABLE`, `W_EMLX_MISSING`, `W_EMLX_CORRUPT` y `W_BODY_NOT_LOCAL` nombran el uid completo | M02 | UT-SR-18.04, .05; OL-39.02, .03 | 🟢 |
| AC-92 | Ayuda raíz y `show --help` con los textos de la unidad | M04 | UT-CLI-16.20 | 🟢 |
| AC-48 | `--fields attachments`: solo `uid` y `attachments` en `messages[]`, sin cuerpo ni warnings del cuerpo; sin `--fields`, la fila mínima | M03 | UT-FLD-09.08, .01; UT-FLD-04 (actualizado) | 🟢 |
| AC-35 | Compatibilidad con `--fields all` en `show` | M03 | UT-FLD-09.03; UT-CW-06.01 y UT-FLD-07 (actualizados) | 🟢 |
| AC-68 | `--show-native-id`: `outlook:<EntryID>` en `messages[].uid`, también con varios uids | M05 | OL-40.03; OL-36.01 (actualizado) | 🟢 |
| AC-72 | Uids detrás de `--`, en el orden del array | M06 | UT-MCP-15.02, .05 | 🟢 |
| AC-73 | `show` sin `uid` o con `uid: []`: `E_USAGE` sin proceso hijo | M06 | UT-MCP-15.03 | 🟢 |
| Documentos | README, README.es y skill con `messages[]`, fila mínima, varios uids, topes, `failed[]` y `not_delivered[]`, sin `W_BODY_TRUNCATED` | M07 | DOC-21.01 a .04 | 🟢 |
| Suite | La suite completa pasa | Todos | Gates de milestone, de lote y de fase | 🟢 |

Fuera de los AC, de RF-90, RF-69, RF-85, RF-86 y de la regla del uid en los warnings: UT-CLI-16.04, .10, .11, .13, .14, .16 a .19, .21 y .22; UT-SR-18.07 a .10; OL-39.06 y .07; UT-MD-09; UT-SNI-02; UT-FLD-09.06 y .09; OL-40.02, .04 y .05; UT-MD-10; UT-MCP-15.04 y .06; UT-CLI-16.23 (separador `--`) y .24 (orden de los warnings de cuerpo).
