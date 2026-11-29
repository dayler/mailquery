# Trazabilidad — cuerpo-sin-citas

**Tabla: AC → milestone → tests → estado**

| AC | Parte | Milestone | Tests | Estado |
|---|---|---|---|---|
| AC-97 | Corte HTML `divRplyFwdMsg`, `N` tras A2 (`U+200B`), cita vacía tras A2, `--keep-quoted` | M02, M03, M04 | UT-CNT-12, UT-BOD-06, OL-41, UT-SR-20 | 🟡 |
| AC-98 | Envolventes HTML (`blockquote[type=cite]`, `gmail_quote`, `x_gmail_quote`, `yahoo_quoted`, `protonmail_quote`, Outlook mobile/new, `moz-cite-prefix`, atribución previa), `N=1`, sin prueba, `<blockquote>` sin atributos | M01, M02 | UT-CNT-10, UT-CNT-12 | 🟢 |
| AC-99 | Separador Outlook escritorio (`border:none;border-top:solid`) con bloque de cabeceras (ES/PT) y sin bloque | M01 | UT-CNT-10 | 🟢 |
| AC-100 | `<hr>` + bloque de cabeceras sin prueba vs cada prueba nativa (macOS/Windows) y prefijos de asunto; envolvente tras separador sin prueba; `<hr>` oculto (`display:none`) | M01, M02, M03, M04 | UT-CNT-10, UT-CNT-11, UT-CNT-12, UT-BOD-06, OL-41, UT-SR-20 | ⚪ |
| AC-101 | Reenvío por prefijo de asunto, por marca en texto propio, por marca al inicio de envolvente (Gmail/Apple Mail); `RE: FW:` y reenvío citado sí cortan | M01, M02, M04 | UT-CNT-10, UT-CNT-11, UT-CNT-12, UT-SR-20 | 🟡 |
| AC-102 | Contenedor envolvente con separador dentro; separador seguido de envolvente; dos `-----Original Message-----` | M01, M02 | UT-CNT-10, UT-CNT-11, UT-CNT-12 | 🟢 |
| AC-103 | Cuerpo solo cita sale completo (`quoted_chars: 0`); cuerpo no disponible o no legible (`quoted_chars: 0`) | M02, M04 | UT-CNT-12, UT-SR-20 | 🟡 |
| AC-104 | Texto plano: atribución en 2 líneas + línea en blanco + `>`, intercalado, `-----Mensaje original-----`, atribución sin `>`, 32 `_` + `*De:*` (FR), 32 `_` sin cabeceras, sin prueba | M01, M02 | UT-CNT-11, UT-CNT-12 | 🟡 |
| AC-105 | `search`/`new --fields snippet,body`, `--keep-quoted`, `--text` sobre cuerpo completo, avance igual del cursor de `new` | M04 | UT-SR-20, UT-CW-15 | ⚪ |
| AC-106 | Topes 20.000, 60.000 y 200 sobre cuerpo cortado; no partir marcador; `W_HIDDEN_CONTENT` igual con/sin `--keep-quoted`; `W_EXTERNAL_LINKS` solo sobre cuerpo cortado | M02, M04 | UT-CNT-12, UT-SR-20, UT-CW-15 | 🟡 |
| AC-107 | Fila mínima y `--fields` de `show` con `quoted_chars`; `--fields quoted_chars` con warnings; MCP `keep_quoted` boolean en `search`, `new`, `show` | M04, M05 | UT-FLD-10, UT-MCP-16 | ⚪ |
| AC-108 | Ayuda de `--keep-quoted` en `show`, `search`, `new` y de `--fields` en `show` | M04, M06 | UT-CLI-18, DOC-22 | ⚪ |
| AC-109 | Plugin `plugin_api = 1`: corte de texto plano con `RE:` y completo sin prefijo | M05 | UT-MD-11 | ⚪ |
| AC-89 | Fila mínima y `--fields body_text` de `show` actualizados con `quoted_chars` | M04 | UT-FLD-10 (y actualización de UT-FLD-08) | ⚪ |
| AC-92 | Ayuda de `--fields` de `show` actualizada con `quoted_chars` | M04, M06 | UT-CLI-18, DOC-22 | ⚪ |
