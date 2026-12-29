---
aliases: ["Sección 12", "CLI"]
tags: [prd]
---

## 12. CLI

Invocación: `mailquery <comando> [opciones]`. Comandos, opciones y semántica son idénticos en ambas plataformas.

**Tabla: Comandos**

| Comando | Descripción | Salida |
|---------|-------------|--------|
| `doctor` | Diagnóstico del entorno y de la garantía read-only. | Informe de texto (JSON con `--json`; solo lo que falla con `--failures`) |
| `mailboxes` | Cuentas y sus carpetas, y si están incluidas; nombre, URL y contadores con `--fields` (RF-77, RF-78). Acepta `--account` para filtrar a una cuenta y `--text` para vista tabular en texto (RF-104). Los stores excluidos se reportan con el warning de sesión `W_STORE_EXCLUDED` (RF-117). | JSON con `accounts[]` (cada una con `mailboxes[]`) y `warnings[]`; texto en inglés con `--text` |
| `init` | Asistente interactivo o no interactivo para crear o reconfigurar `~/.mailquery/config.toml` (RF-106). | Texto humano (previsualización, prompts y próximos pasos) |
| `config` | Consulta y edita `~/.mailquery/config.toml` de forma validada y atómica: `path`, `list`, `get`, `set`, `add` y `remove` (RF-105). | Texto humano (tabla o diff); JSON con `--json` en `list` y `get` |
| `search` | Búsqueda por metadatos y/o contenido. | JSON con `messages[]`; `groups[]` con `--group-by` (RF-70); solo el recuento con `--count` (RF-71) |
| `new` | Mensajes recibidos desde la última ejecución; un cursor independiente por driver (RF-115). | JSON con `messages[]`, `cursors` (por driver) |
| `show <uid> [<uid> …]` | Detalle de uno o varios mensajes (RF-90). | JSON con `messages`, `failed` y `not_delivered` |
| `attachment <uid>` | Recupera adjuntos locales del mensaje (§12.11). | JSON con `uid`, `output_dir`, `count`, `attachments[]`, `warnings[]` |
| `mcp serve` | Servidor MCP por stdio que expone los comandos de lectura como herramientas (RF-84, §21.4). | El protocolo MCP (JSON-RPC por stdout), no un único objeto JSON |
| `mcp install` | Instrucciones y especificación JSON para registrar el servidor MCP en cualquier harness (RF-102). | Texto humano (con `--json`, un objeto JSON) |
| `skill install` | Instrucciones y contenido de la skill para instalar en cualquier harness (RF-103). | Texto humano (con `--json`, un objeto JSON; con `--print`, el contenido de `SKILL.md`) |
