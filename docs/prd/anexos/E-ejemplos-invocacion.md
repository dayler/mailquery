---
aliases: ["Anexo E", "Ejemplos de invocación"]
tags: [prd]
---

### Anexo E — Ejemplos de invocación

```bash
# Ayuda y diagnóstico (search/new necesitan al menos una cuenta declarada en ~/.mailquery/config.toml)
mailquery --help
mailquery search --help
mailquery doctor
mailquery mailboxes

# Correo nuevo (procesar una vez)
mailquery new
mailquery new --peek
mailquery new --limit 200

# Salida compacta para un consumidor máquina
mailquery --compact search --since 1w --fields mailbox

# Búsquedas por fecha relativa (última semana / mes / etc.)
mailquery search --since 1w
mailquery search --since 2w --unread
mailquery search --since 1mo --has-attachments
mailquery search --since 2mo --from "*@banco.com*"

# Límites de search: hasta 500 filas solo de metadatos (200 si lee el cuerpo) y 100 grupos
mailquery search --since 1mo --limit 500
mailquery search --since 1mo --group-by from --limit 3

# Tope de bytes por respuesta: corta fila a fila y da next_cursor para continuar
mailquery search --since 2w --fields snippet --max-bytes 4096
mailquery search --since 2w --fields snippet --max-bytes 4096 --cursor "mqc1_<next_cursor>"
mailquery new --fields snippet --max-bytes 4096
mailquery show apple_mail:83143 apple_mail:83150 --max-bytes 8192

# Búsquedas por asunto/contenido con comodines
mailquery search --subject "*factura*" --since 2w
mailquery search --text "*reserva confirmada*" --since 1w

# Descartar notificaciones automáticas por remitente y por asunto
mailquery search --since 2w --not-from "*@jira.*" --not-subject "[statuspage]"

# Incluir carpetas fuera de la configuración en una sola ejecución
mailquery search --include-mailbox "Archivo,Facturas" --since 1mo

# Agrupar por conversación y ver si el último mensaje de cada hilo está en enviados
mailquery search --since 2w --include-mailbox "Sent Items" --group-by thread --limit 1 --fields mailbox

# Detalle de un mensaje (uid tomado de search/new)
mailquery show apple_mail:83143       # macOS (uid legado también aceptado: mailquery show 83143)
mailquery show apple_mail:83143 apple_mail:83150   # varios uids en una sola ejecución
mailquery show outlook:k3f9q2m7xa   # Windows (uid legado: mailquery show k3f9q2m7xa)
mailquery show apple_mail:83143 --keep-quoted   # cuerpo con el texto citado

# Recuperar adjuntos locales a la caché
mailquery attachment apple_mail:83143 --index 2
mailquery attachment apple_mail:83143 --all
mailquery attachment apple_mail:83143 --index 2 --force

# Configuración en tres raíces: [scope], [commands] y [runtime]
mailquery config path
mailquery config list
mailquery config get commands.search.max_age
mailquery config set commands.mcp.max_bytes 32768
mailquery config add "iCloud (you@icloud.com)" "Facturas"

# Servidor MCP: registro en Claude Code (una sola vez)
claude mcp add --scope user mailquery -- mailquery mcp serve

# Servidor MCP: tope automático de 40000 bytes salvo con count (commands.mcp.max_bytes)
mailquery mcp serve
# {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"manual","version":"0"}}}
# {"jsonrpc":"2.0","id":2,"method":"tools/list"}
# Cerrar stdin (Ctrl+D en macOS, Ctrl+Z y Enter en Windows) termina el servidor con exit 0.
```

