# M07 — Propuestas para documentos compartidos

## `docs/changes/init-y-config-cli.md` (checklist de conciliación)

- **RC-01** (`RF-16`, excepciones no-JSON): M07 añade `config path`, `config list` (texto), `config get` (texto), `config set/add/remove` y sus ayudas a las excepciones documentadas; la fila queda completa cuando M08 cubra `init`.
- **RC-03** (`RF-105`): M07 implementa la consulta y edición de `~/.mailquery/config.toml` con los seis subcomandos; la fila de RF-105 puede pasar a `implementado` (la verificación de `init` es de M08).
- **RC-05** (`12-cli.md`): añadir la fila de `config` con `path`, `list [--json]`, `get <key> [--json]`, `set <key> <value> [--dry-run]`, `add <account> [<folder> ...] [--dry-run]` y `remove <account> [<folder> ...] [--dry-run]`; nunca se expone en MCP.
- **RC-06** (`12.07-ayuda.md`): añadir la ayuda de `config` y de sus seis subcomandos, en inglés, con `Options:`, `Examples:` y `Notes:`, ancho ≤ 100 y sin colores; el conteo de comandos de la ayuda raíz se actualiza en M09 al promover `config` a `COMMANDS`.
- **RC-08** (`15-configuracion.md`): precisar que solo `mailquery init` y `mailquery config set/add/remove` crean o editan `config.toml`, siempre con validación en memoria, respaldo `.bak-<YYYYMMDDHHMMSS>` `0600` y reemplazo atómico `0600` (directorio `0700`); `config path/list/get` y los comandos de datos, `doctor`, `mcp` y `skill` no lo modifican.
- **RC-09** (`20-criterios-aceptacion.md`): AC-153, AC-154 y AC-155 quedan cubiertos por M07 (AC-155 en su parte de CLI); AC-160 queda parcialmente cubierto por `config` y sus seis subcomandos.
- **RC-11** (`22-versiones.md`): añadir la fila de `mailquery config` (consulta y edición controlada de `config.toml`) a los cambios visibles de 3.0.0; la versión `3.0.0a7` y los READMEs son de M09.

## `docs/tests/cli-config.md`

Añadir al final, después de UT-CFG-09:

```markdown
#### UT-CFG-10 — Comando `mailquery config`

Requisitos: RF-105, AC-153, AC-154, AC-155 · Archivo: `tests/test_config_cli.py`

**Tabla: Casos de UT-CFG-10**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `config path` imprime la ruta de `config.toml` y si el archivo existe o no. |
| .02 | P | `config list` (texto, `--json` y `--json --compact`) muestra las cuentas de `[scope]` con su `mailbox_list` y las opciones efectivas frente a los defaults de §15.1. |
| .03 | P | `config get <key>` (texto y `--json`) devuelve el valor efectivo de las claves documentadas, usando el default cuando el archivo las omite. |
| .04 | N | Clave desconocida en `get` o `set` ⇒ `E_CONFIG_INVALID` (exit `2`) sin escribir. |
| .05 | P/N | `set` válido actualiza el valor; tipo o rango inválido, o sección no-tabla, ⇒ `E_CONFIG_INVALID` (exit `2`) sin escribir; repetir el valor da `No changes.`. |
| .06 | P/N | `add "<account>"` declara `[scope."<account>"]` sin `mailbox_list`; repetirlo (también con `<driver>:`) da `No changes.`; driver, cuenta vacía o `scope` no-tabla fallan con exit `2`. |
| .07 | P/N | `add "<account>" "<folder>"` valida la cuenta contra el driver y cada carpeta con `resolve_mailbox`, y añade sin duplicados sin distinguir mayúsculas; cuenta o carpeta inválida falla con exit `2` sin escribir. |
| .08 | P | `remove "<account>" "<folder>"` elimina la carpeta; al quitar la última elimina `mailbox_list` y conserva la cuenta. |
| .09 | P | `remove "<account>"` elimina el bloque y, si era el único, la sección `scope`. |
| .10 | N | Cuenta no declarada o carpeta ausente de `mailbox_list` ⇒ `E_USAGE` (exit `2`) sin modificar el archivo. |
| .11 | P | `--dry-run` en `set`/`add`/`remove` muestra el contenido nuevo o un diff unificado sin crear respaldo ni escribir; una escritura real crea `.bak-<ts>` `0600`, deja `config.toml` `0600` y no toca `<driver>.toml`. |

#### UT-CLI-24 — Ayuda de `mailquery config`

Requisitos: RF-105, AC-160 · Archivo: `tests/test_config_cli.py`

**Tabla: Casos de UT-CLI-24**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `mailquery config --help` y `mailquery config <subcommand> --help` para `path`, `list`, `get`, `set`, `add` y `remove` terminan con exit `0`, sin ANSI y con `Options:`, `Examples:` y `Notes:`, líneas ≤ 100 y sin los términos prohibidos de D-08. |
```

## `docs/tests/acceptance-matrix.md`

Añadir las filas:

```markdown
| AC-153 | `mailquery config path`, `config list` (texto y `--json`) y `config get <key>` (texto y `--json`) devuelven la ruta, el resumen y el valor efectivo de las claves de §15.1; una clave desconocida en `get` o `set` falla con `E_CONFIG_INVALID` (exit `2`) | UT-CFG-10.01–.04 | — |
| AC-154 | `config set` valida tipo y rango; `config add "<account>"` declara el bloque sin `mailbox_list` (idempotente) y con carpetas valida con `resolve_mailbox` y deduplica; `config remove "<account>" ["<folder>"]` elimina la carpeta o el bloque y falla con `E_USAGE` (exit `2`) si no estaban declarados, sin tocar `config.toml` | UT-CFG-10.05–.10 | — |
| AC-155 | `config set/add/remove --dry-run` muestra la previsualización o diff sin respaldo ni escritura; una escritura real sobre `config.toml` existente crea `.bak-<YYYYMMDDHHMMSS>` `0600`, escribe atómicamente `0600` y, sin cambios efectivos, imprime `No changes.` | UT-CFG-10.05, UT-CFG-10.06, UT-CFG-10.11 | Parcial: M07 cubre `config`; M08 cubre `init` |
| AC-160 | `mailquery init --help`, `mailquery config --help` y `mailquery config <subcommand> --help` salen con exit `0` y siguen §12.7 | UT-CLI-24.01; DOC de M09 para `init` | Parcial: M07 cubre `config`; M08 cubre `init` |
```

## Nota para el orquestador

M07 no toca `COMMANDS`: deja `_ALL_COMMANDS = (*COMMANDS, "config")` para `_guess_command` y `_show_command_index` (D-05 revisada). M09 promueve `config` e `init` a `COMMANDS` (10), actualiza las dos aserciones `len(COMMANDS)` y el conteo de la ayuda raíz. `config path/list/get` no escriben; `config set/add/remove` son la única superficie de escritura de M07.