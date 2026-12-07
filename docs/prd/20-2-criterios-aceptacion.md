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