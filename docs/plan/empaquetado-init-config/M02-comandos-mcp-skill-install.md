# M02 — Subcomandos `mailquery mcp install` y `mailquery skill install`

- **Especificación:** `docs/changes/empaquetado-e-instaladores-harness.md` (contribuye sin completarla sola).
- **Ola / lote:** 2 / 1. **Rama de lote:** `feature/empaquetado-init-config-batch-1`. **Rama de milestone:** `feature/empaquetado-init-config-m02`, creada desde el tip del lote.
- **Commit base:** 5495abf (tip del lote 1, con M01). **Línea base de suite:** `Ran 2159 tests — FAILED (failures=14, errors=2, skipped=11)`.
- **Depende de:** M01 (`mailquery.resources.read_skill_markdown`, `skill_resource_path`). **Usado por:** M03, M04, M08.
- **ACs:** AC-147, AC-148, AC-149, AC-150 (completos).

## Objetivo

Implementar los comandos informativos de solo lectura `mailquery mcp install` y `mailquery skill install` (texto por defecto con prompt portable, `--json` respetando `--compact`, `--print` en `skill`, exclusión mutua `--json --print` ⇒ `E_USAGE`, ayudas §12.7) manteniendo intactas las 6 herramientas de `mailquery mcp serve`.

## Alcance

- Crear `src/mailquery/harness_install.py`:
  - `mcp_install_prompt() -> str` y `skill_install_prompt() -> str` (prompts reutilizables por `mailquery init` en M08).
  - `mcp_install_text() -> str` y `skill_install_text() -> str` (salida humana en inglés exacta según la especificación).
  - `mcp_install_payload() -> dict` (`ok`, `command: "mcp install"`, `server` con `name`, `transport: "stdio"`, `command: "mailquery"`, `resolved_command: shutil.which("mailquery")`, `args: ["mcp", "serve"]`; `mcp_servers`; `examples` con `claude_code` y `generic_json`; `notes`).
  - `skill_install_payload() -> dict` (`ok`, `command: "skill install"`, `skill` con `name: "mailquery"`, `version: __version__`, `filename: "SKILL.md"`, `source_path: skill_resource_path()`, `print_command: "mailquery skill install --print"`; `common_targets`; `notes`).
  - `run_mcp_install(args, *, compact: bool) -> int` y `run_skill_install(args, *, compact: bool) -> int` (sin lock, sin abrir backends, sin leer/escribir `config.toml` ni `HOME`; `--json` + `--print` ⇒ `E_USAGE` exit `2`).
  - `register_mcp_install_and_skill_parsers(mcp_subparsers, subparsers, help_formatter, style_parser)` con epílogos §12.7 (`Options`, `Examples`, `Notes`).
- Refactor compensatorio en `src/mailquery/cli.py` + `src/mailquery/cli_help.py`:
  - Mover `_MCP_EPILOG` y `_MCP_SERVE_EPILOG` de `src/mailquery/cli.py` a `src/mailquery/cli_help.py` (actualizando `_MCP_EPILOG` conservando `"claude mcp add --scope user mailquery -- mailquery mcp serve"` y `"mcpServers"` por `tests/test_cli.py:487` `UT-CLI-14.04`, y actualizando la línea `Output:` de `_ROOT_EPILOG` para incluir `mcp install`, `skill install` y `skill install --print` conservando `"only non-JSON output"`, sin añadir comandos nuevos a la sección `Examples:` de `_ROOT_EPILOG` por D-06) y añadir `_MCP_INSTALL_EPILOG`, `_SKILL_EPILOG`, `_SKILL_INSTALL_EPILOG` en `cli_help.py`.
  - Mantener la descripción corta de `mcp` en ayuda raíz empezando por `"serve the read commands as MCP tools over stdio (serve, install)"` (D-06).
  - Cablear `mcp install` y `skill install` en `build_parser()` y despacharlos en `_main()` **antes** de resolver `app_home()` / abrir logs / tomar lock / cargar `config.toml`.
  - Usar `_ALL_COMMANDS = (*COMMANDS, "skill")` en `_show_command_index` y `_guess_command` sin modificar todavía `COMMANDS` (D-05).
- Crear `tests/test_harness_install.py` con grupos `UT-CLI-23` y `UT-MCP-24`.

## Fuera de alcance

- Deprecación de scripts (M03) y promoción de `"skill"` a `cli.COMMANDS` + actualización de READMEs / `SKILL.md` (M04).
- Comandos `mailquery config`, `mailquery init` y `mailquery mailboxes --text`/`--account` (M05–M09).

## Ámbito de escritura

- `src/mailquery/harness_install.py` (nuevo)
- `src/mailquery/cli_help.py`
- `src/mailquery/cli.py` (crecimiento neto `<= 0` líneas)
- `tests/test_harness_install.py` (nuevo)
- `docs/plan/empaquetado-init-config/M02-comandos-mcp-skill-install.md`
- `docs/plan/empaquetado-init-config/evidence/M02.md`
- `docs/plan/empaquetado-init-config/work/M02-handoff.md`
- `docs/plan/empaquetado-init-config/work/M02-proposals.md`

## Especificación

Rangos de `docs/changes/empaquetado-e-instaladores-harness.md`:

- `### 2. Subcomando mailquery mcp install` (líneas 40–76)
- `### 3. Comando mailquery skill install` (líneas 77–114)
- `### 4. Actualización de ayuda, contratos y documentación` (líneas 115–121)
- `**RF-102**` y `**RF-103**` (líneas 136–161)
- `**AC-147.**` a `**AC-150.**` (líneas 171–177)

## Puntos de entrada en el código

- `src/mailquery/cli.py`: `COMMANDS` (línea 96), `_ROOT_EPILOG` (125), `_MCP_EPILOG` (196), `_MCP_SERVE_EPILOG` (213), `mcp_parser` (748), `_main` (799, despacho `mcp` en 900), `_show_command_index` (955), `_guess_command` (3324) en commit `80e002e`.
- `src/mailquery/cli_help.py` (77 líneas en commit `80e002e`).
- `src/mailquery/mcp_server.py`: `TOOL_NAMES` (línea 41), `tool_definitions` (120).

## Refactors previos

- Mover `_MCP_EPILOG` y `_MCP_SERVE_EPILOG` (~34 líneas) de `src/mailquery/cli.py` a `src/mailquery/cli_help.py` antes de añadir el cableado de `mcp install` y `skill`, garantizando que `src/mailquery/cli.py` no supere 3.328 líneas.

## Decisiones aplicables

- **D-04 (Contención de archivos legacy).** `src/mailquery/cli.py` no debe crecer.
- **D-05 (Promoción diferida de `cli.COMMANDS`).** Mantener `COMMANDS` de 7 elementos en M02 y usar `_ALL_COMMANDS = (*COMMANDS, "skill")` en `_guess_command` y `_show_command_index`.
- **D-06 (Paridad de ayuda raíz con `tests/test_cli.py`).** La ayuda de `mcp` en el parser raíz debe comenzar por `serve the read commands as MCP tools over stdio`, `Output:` debe conservar `"only non-JSON output"`, y no se deben añadir nuevos comandos a `Examples:` de `_ROOT_EPILOG` (para no romper `test_ut_atc_09_03`).

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Mover epílogos MCP a `cli_help.py` y crear `src/mailquery/harness_install.py` | 🟢 |
| 2 | Cablear `mcp install` y `skill install` en `cli.py` (crecimiento neto `<= 0`) | 🟢 |
| 3 | Crear `tests/test_harness_install.py` (`UT-CLI-23`, `UT-MCP-24`) y verificar con `run-test.py one` | 🟢 |
| 4 | Compuerta final (`suite`, `cov`, `verify-milestone.py`), evidencia y propuestas | 🟢 |

## Pruebas

- Grupo nuevo `UT-CLI-23` (AC-147, AC-148, AC-149, RF-102, RF-103) en `tests/test_harness_install.py`:
  - `.01` `mcp install` sin flags: exit `0`, texto inglés exacto (encabezado, nota no edición, prompt copiar/pegar, pie `--json`), sin crear archivos en `HOME` ni `~/.mailquery`.
  - `.02` `mcp install --json` (y `--compact`): exit `0`, JSON válido con `ok: true`, `command: "mcp install"`, `server` (`name`, `transport: "stdio"`, `command: "mailquery"`, `resolved_command` resuelto en `PATH` y caso borde `null` parcheando `shutil.which` ⇒ `None`, `args: ["mcp", "serve"]`), `mcp_servers`, `examples` (`claude_code`, `generic_json`), `notes`; funciona sin `config.toml` ni backend de correo.
  - `.03` `mcp install` con `HOME` inexistente o no escribible: no falla ni crea directorios.
  - `.04` `skill install` sin flags: exit `0`, texto inglés exacto con prompt que invoca `mailquery skill install --print`, sin escribir en disco.
  - `.05` `skill install --json` (y `--compact`): exit `0`, JSON válido con `ok: true`, `command: "skill install"`, `skill` (`name`, `version`, `filename`, `source_path`, `print_command`), `common_targets`, `notes`.
  - `.06` `skill install --print`: exit `0`, `stdout` idéntico byte a byte (UTF-8) a `skills/mailquery/SKILL.md`, sin cabeceras extra.
  - `.07` `skill install --json --print`: exit `2`, JSON de error con `code: "E_USAGE"` y `command: "skill"`.
- Grupo nuevo `UT-MCP-24` (AC-150, RF-102, RF-103) en `tests/test_harness_install.py`:
  - `.01` `mcp --help`, `mcp install --help`, `skill --help`, `skill install --help`: exit `0`, texto plano sin ANSI, secciones `Options:`, `Examples:`, `Notes:`, ancho `<= 100`.
  - `.02` `tools/list` en `mailquery mcp serve` devuelve exactamente las 6 herramientas (`search`, `new`, `show`, `attachment`, `mailboxes`, `doctor`) y nunca `mcp install` ni `skill install`.
- Comando puntual: `python3 scripts/run-test.py one tests/test_harness_install.py`

## Documentación

Ayudas `--help` de `mailquery`, `mcp`, `mcp install`, `skill` y `skill install` (en inglés, §12.7).

## Actualizaciones de especificación (propuestas)

Registrar en `work/M02-proposals.md`: contribución a `RC-01`, `RC-02`, `RC-05`, `RC-06`, `RC-08`, `RC-09`, `RC-10`, y definiciones de `UT-CLI-23` y `UT-MCP-24` para `docs/tests/`.

## Compuertas

- Grupo: `python3 scripts/run-test.py one tests/test_harness_install.py`
- Suite completa: `python3 scripts/run-test.py suite /tmp/mailquery-plan-empaquetado-init-config-logs/m02-suite.log`
- Cobertura: `python3 scripts/run-test.py cov /tmp/mailquery-plan-empaquetado-init-config-logs/m02-cov.log --include=src/mailquery/harness_install.py,src/mailquery/cli_help.py`
- Cierre consolidado: `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La requerida en `RULES.md`, más: conteo de líneas de `src/mailquery/cli.py` antes/después (`<= 3.328`) y confirmación de cero escrituras en disco en `mcp install` y `skill install`.

## Criterio de terminado

- `mcp install` y `skill install` cumplen AC-147…AC-150.
- `src/mailquery/cli.py` no crece; suite completa y `verify-milestone.py` verdes.
- Evidencia y propuestas confirmadas.

## Registro de avance

**Tabla: Registro de avance de M02**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-06 | 1 | Epílogos MCP movidos a `cli_help.py`; creado `src/mailquery/harness_install.py`. |
| 2026-12-06 | 2 | `mcp install` y `skill install` cableados y despachados antes de `app_home()`; `cli.py` en 3.318 líneas (antes 3.328). |
| 2026-12-06 | 3 | `tests/test_harness_install.py` con 9 casos (`UT-CLI-23`, `UT-MCP-24`) en verde. |
| 2026-12-06 | 4 | Suite 2168 tests con los 16 fallos conocidos; cobertura 100 %; `verify-milestone` de código `PASS`. |
