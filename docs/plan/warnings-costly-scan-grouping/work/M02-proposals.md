# Propuestas M02 — actualizaciones en `docs/tests/`

Propuestas para el orquestador; no se editaron los catálogos.

**Tabla: Propuestas de catálogo**

| Documento | Casos | Cambio propuesto |
|---|---|---|
| `docs/tests/attachments-engine.md` | `UT-ACT-05` | Marcar `[por actualizar]`. Nuevo `Verifica`: con dos o más adjuntos activos, `warnings[]` emite una sola línea `W_ATTACHMENT_ACTIVE_CONTENT (<N>): <sanitized_name> (<motivo>), ...`; ya no se exige que el detalle omita los nombres de archivo. |
| `docs/tests/content-wiring.md` | `UT-CW-11.01` | Marcar `[por actualizar]`. En `new`, `W_SENDER_AUTH_FAILED` repetido se agrupa; se verifica el ítem del uid objetivo y que auth precede a reply. El orden global entre `W_EXTERNAL_LINKS` y `W_SENDER_AUTH_FAILED` no se exige cuando agrupa avisos de mensajes distintos. |
| `docs/tests/outlook-data.md` | `OL-20.07`, `OL-24.06`, `OL-09.04` | Marcar `[por actualizar]`. Nuevo `Verifica`: aceptar la forma agrupada `W_BODY_UNREADABLE (2)`, `W_STORE_EXCLUDED (3): <store> (<reason>), ...` y que los avisos agrupados citen el uid buscado. |
| `docs/tests/outlook-runtime.md` | `OL-39.01`, `OL-39.03` | Marcar `[por actualizar]`. En `search`, verificar el ítem `<uid> (<motivo>)` dentro de `W_BODY_UNREADABLE` agrupado; en `show`, el aviso individual no cambia. |
| `docs/tests/cli-config.md` | `UT-CLI-16.15` | Marcar `[por actualizar]`. Nuevo `Verifica`: `W_EXTERNAL_LINKS (2): <A> (2), <B> (1)`, con A antes de B dentro de la línea. |
| `docs/tests/plugin-runtime.md` | `UT-MD-09.02` | Marcar `[por actualizar]`. Pendiente de código: la aserción debe aceptar `W_EMLX_MISSING (2): graph:P1, apple_mail:83170` (ver `M02-handoff.md`). |
| `docs/tests/acceptance-matrix.md` | `AC-33`, `AC-91` | Revisar la redacción: el formato agrupado sustituye la repetición de entradas por código y conserva el identificador del elemento en cada ítem; `AC-142`–`AC-144` son los criterios que lo rigen. |