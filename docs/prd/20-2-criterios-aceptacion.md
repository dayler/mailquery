---
aliases: ["Sección 20.2", "Criterios de aceptación"]
tags: [prd]
---

**AC-146.** Al instalar el wheel de `mailquery` en un entorno aislado (sin el repositorio en el directorio de trabajo), los recursos embebidos `config.example.toml` y `SKILL.md` se leen correctamente vía `importlib.resources` y su contenido coincide byte a byte con `docs/config.example.toml` y `skills/mailquery/SKILL.md`.

**AC-147.** `mailquery mcp install` sin flags termina con exit `0`, imprime en inglés las instrucciones concisas con el prompt de copiar y pegar y la referencia a `--json`, y no crea ni modifica ningún archivo en disco (ni en `HOME` ni en `~/.mailquery`). `mailquery mcp install --json` (con y sin `--compact`) termina con exit `0` y emite un único objeto JSON con `ok: true`, `command: "mcp install"`, `server` (`name`, `transport: "stdio"`, `command`, `resolved_command`, `args: ["mcp", "serve"]`), `mcp_servers`, `examples` y `notes`, incluso sin `config.toml` y sin acceso al cliente de correo.

**AC-148.** `mailquery skill install` sin flags termina con exit `0`, imprime en inglés las instrucciones concisas con el prompt de copiar y pegar que invoca `mailquery skill install --print`, y no escribe en disco. `mailquery skill install --json` (con y sin `--compact`) emite un único objeto JSON con `ok: true`, `command: "skill install"`, `skill` (`name`, `version`, `filename`, `source_path`, `print_command`), `common_targets` y `notes`.

**AC-149.** `mailquery skill install --print` termina con exit `0` y escribe en `stdout` exactamente el contenido UTF-8 de `skills/mailquery/SKILL.md` sin cabeceras ni adornos extra. `mailquery skill install --json --print` falla con `E_USAGE` (exit `2`).

**AC-150.** `mailquery mcp --help`, `mailquery mcp install --help`, `mailquery skill --help` y `mailquery skill install --help` terminan con exit `0` y siguen §12.7. La lista de herramientas devuelta por `tools/list` en `mailquery mcp serve` sigue conteniendo exactamente las 6 herramientas de lectura (`search`, `new`, `show`, `attachment`, `mailboxes`, `doctor`) y nunca incluye `mcp install` ni `skill install`.

**AC-151.** `scripts/install.sh`, `scripts/install.ps1`, `scripts/install.bat`, `skills/install.sh` y `skills/install.ps1` muestran un aviso de deprecación apuntando a la instalación desde PyPI y a los comandos de la CLI. `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan la instalación desde PyPI, `mailquery mcp install` y `mailquery skill install`.

**AC-152.** `mailquery mailboxes --account "<account>"` filtra la salida JSON a esa única cuenta; `mailquery mailboxes --text` y `mailquery mailboxes --text --account "<account>"` terminan con exit `0` e imprimen texto legible en inglés con los `path` exactos y marcador `*` en las carpetas incluidas. Pasar una cuenta inexistente o ambigua en `--account` falla con `E_CONFIG_ACCOUNT_UNKNOWN` o `E_ACCOUNT_AMBIGUOUS` (exit `2`).

**AC-153.** `mailquery config path`, `mailquery config list` (texto y `--json`) y `mailquery config get <key>` (texto y `--json`) devuelven la ruta, el resumen y el valor efectivo de las claves de §15.1. Pedir una clave desconocida en `get` o `set` falla con `E_CONFIG_INVALID` (exit `2`).

**AC-154.** `mailquery config set <key> <value>` valida tipo y rango contra §15.1; `mailquery config add "<account>"` declara `[scope."<account>"]` sin `mailbox_list` (idempotente si ya existe) y `mailquery config add "<account>" "<folder>"` valida la carpeta con `resolve_mailbox` y la añade sin duplicados; `mailquery config remove "<account>" ["<folder>"]` elimina la carpeta o el bloque, y falla con `E_USAGE` (exit `2`) si no estaban declarados sin tocar `config.toml`.

**AC-155.** `mailquery config set/add/remove --dry-run` muestra la previsualización o diff unificado sin crear respaldo ni modificar el disco. Cuando una escritura de `config` o `init` modifica un `config.toml` existente, crea `~/.mailquery/config.toml.bak-<YYYYMMDDHHMMSS>` con permisos `0600`, escribe atómicamente el nuevo archivo con permisos `0600` (directorio `0700`) y, si no hay cambios efectivos, imprime `No changes.` sin crear respaldo ni modificar la fecha del archivo.

**AC-156.** En primera ejecución (sin `config.toml`), `mailquery init --yes --account "<account>"` ejecuta el preflight, genera `~/.mailquery/config.toml` con `[scope."<account>"]` (sin `mailbox_list`), valida con `doctor` y termina con exit `0`. Con `--dry-run`, muestra el archivo completo sin escribirlo. Sin TTY y sin `--yes`/`--account`, `mailquery init` falla con `E_USAGE` (exit `2`).

**AC-157.** En re-ejecución sobre un `config.toml` existente que ya tiene `mailbox_list` y secciones configuradas (`[search]`, `[content]`, etc.), `mailquery init` muestra el diff unificado (o `No changes.`), preserva intactos los `mailbox_list` de las cuentas ya declaradas y las demás secciones, y con `--advanced` permite modificar `search.max_age`, `attachments.enabled` y `content.url_display`.

**AC-158.** Cuando hay un plugin instalado cuyo `accounts()` devuelve error (p. ej. falta `<driver>.toml`, `AUTH` o `NETWORK`), `mailquery init` muestra su `hint`, no modifica `~/.mailquery/<driver>.toml` y continúa con el backend nativo y los demás plugins sanos. Para una cuenta seleccionada sin `INBOX`, `init` muestra el aviso para añadir carpetas con `mailquery mailboxes --text --account` y `mailquery config add`.

**AC-159.** Al completar `mailquery init`, la salida de cierre muestra: (1) el hint de carpetas adicionales con `mailquery mailboxes --text --account` y `mailquery config add`, (2) el bloque opcional del servidor MCP con `mailquery mcp install` y su prompt de copiar y pegar debajo, y (3) el bloque opcional de la skill con `mailquery skill install` y su prompt de copiar y pegar debajo.

**AC-160.** `mailquery init --help`, `mailquery config --help` y `mailquery config <subcommand> --help` para todos los subcomandos (`path`, `list`, `get`, `set`, `add`, `remove`) terminan con exit `0` y siguen §12.7.

**AC-161.** `tools/list` de `mailquery mcp serve` sigue exponiendo únicamente las 6 herramientas de lectura (`search`, `new`, `show`, `attachment`, `mailboxes`, `doctor`), nunca expone `init` ni `config`, y el esquema de la herramienta `mailboxes` no incluye el parámetro `text`. `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan `init`, `config` y `mailboxes --text`/`--account` (y `SKILL.md` prohíbe al agente ejecutar `init` o `config` de escritura). `mailquery.__version__` en `src/mailquery/__init__.py` refleja el incremento de la versión alpha (`3.0.0a7`, visible en `mailquery --version`).