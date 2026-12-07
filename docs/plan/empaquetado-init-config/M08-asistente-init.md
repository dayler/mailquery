# M08 — Asistente `mailquery init` (comprobación inicial `doctor`, cuentas, `--advanced`, `--yes`, `--dry-run` y cierre)

- **Especificación:** `docs/changes/init-y-config-cli.md` (contribuye sin completarla sola).
- **Ola / lote:** 6 / 3. **Rama de lote:** `feature/empaquetado-init-config-batch-3`. **Rama de milestone:** `feature/empaquetado-init-config-m08`, creada desde el tip del lote.
- **Commit base:** `aa494c5`. **Línea base de suite:** `Ran 2207 tests — FAILED (failures=14, errors=2, skipped=12)` @ `aa494c5` (batch-3); los 16 fallos son los smoke tests conocidos por Full Disk Access en macOS (D-09).
- **Depende de:** M02 (`harness_install.mcp_install_prompt`, `skill_install_prompt`), M05 (`config_writer.py`), M07 (`config_cli.py`). **Usado por:** M09.
- **ACs:** AC-156, AC-157, AC-158, AC-159 (completos), AC-160 (parcial: `init --help`).

## Objetivo

Implementar el asistente `mailquery init` sin dependencias externas de runtime (comprobación inicial `doctor`, selección solo de cuentas entre nativo y plugins sanos, re-ejecución segura preservando `mailbox_list` y secciones, `--advanced`, `--yes --account`, `--dry-run`, escritura atómica, verificación final `doctor` y cierre con los 3 bloques de próximos pasos).

## Alcance

- Crear `src/mailquery/init_wizard.py` (`<= 680` líneas, solo `stdlib`):
  - `register_init_parser(subparsers, help_formatter, style_parser)` con `-h`/`--help`, `--dry-run`, `--yes`, `--account` (`action="append"`), `--advanced` y epílogo §12.7 (`Options`, `Examples`, `Notes`).
  - `run_init(args, home_path, *, mail_root, accounts_db, backend, registry, compact, stdin=..., stdout=...) -> int`:
    - **Comprobación TTY / modo no interactivo:** `--yes` requiere al menos un `--account`; sin TTY (`not stdin.isatty()`) y sin `--yes` + `--account` falla con `E_USAGE` (exit `2`) explicando cómo invocarlo sin terminal interactiva.
    - **Paso 1 — Preflight (`doctor`):** ejecuta comprobaciones de entorno y permisos del backend nativo. En modo interactivo, ante falta de FDA en macOS (con opción de abrir Ajustes del Sistema) o Outlook cerrado / Object Model Guard en Windows, permite reintentar antes de abortar. Si el entorno no es utilizable, termina con el código de salida correspondiente sin escribir `config.toml`.
    - **Paso 2 — Selección de cuentas (nativo + plugins instalados):** consulta `accounts()` en el backend nativo y en cada plugin instalado en `mailquery.backends` (`PLUGIN_API = 1`). Si un plugin falla en `accounts()` (p. ej. falta `<driver>.toml`, `AUTH`, `PERMISSION`, `NETWORK`), muestra su `hint`, no toca `<driver>.toml` y continúa con el resto sin abortar. Nunca lista carpetas dentro de `init`: cada cuenta nueva se declara con solo `INBOX` (`[scope."<account>"]`, sin `mailbox_list`). Si una cuenta seleccionada carece de `INBOX`, muestra aviso apuntando a `mailquery mailboxes --text --account "<account>"` y `mailquery config add "<account>" "<folder path>"`. En re-ejecución sobre un `config.toml` existente, preselecciona cuentas declaradas y preserva intactos sus `mailbox_list` y todas las secciones (`[search]`, `[attachments]`, `[content]`, `[logging]`, `[lock]`).
    - **Paso 3 — Opciones avanzadas (solo con `--advanced`):** pregunta opcionalmente por `search.max_age`, `attachments.enabled` y `content.url_display`, validando cada entrada contra §15.1.
    - **Paso 4 — Previsualización, confirmación, escritura segura y verificación:** primera vez muestra contenido completo; re-ejecución muestra diff unificado (`difflib.unified_diff`) o `No changes.` (exit `0` sin tocar disco). Pide confirmación (omitida con `--yes`; `--dry-run` sale con `0` sin escribir). Aplica `config_writer.apply_config_change` (respaldo `0600` si existía, escritura atómica `0600`) y ejecuta verificación con `doctor`.
    - **Paso 5 — Cierre con próximos pasos opcionales (en inglés):**
      1. Recordatorio de carpetas adicionales con `mailquery mailboxes --text --account "<account>"` y `mailquery config add "<account>" "<folder path>"`.
      2. Bloque opcional del servidor MCP con `mailquery mcp install` seguido inmediatamente del prompt de `harness_install.mcp_install_prompt()`.
      3. Bloque opcional de la skill con `mailquery skill install` seguido inmediatamente del prompt de `harness_install.skill_install_prompt()`.
- Refactor compensatorio en `src/mailquery/cli.py` + `src/mailquery/cli_help.py`:
  - Mover `_NEW_EPILOG` (~22 líneas) de `src/mailquery/cli.py` a `src/mailquery/cli_help.py`, y actualizar la línea `Output:` de `_ROOT_EPILOG` para incluir `init`, `config` y `mailboxes --text` entre las excepciones no-JSON (manteniendo `"only non-JSON output"` y sin añadir nuevos comandos a la sección `Examples:` de `_ROOT_EPILOG`, por D-06; evitar términos prohibidos por D-08 en todas las ayudas `--help`).
  - Cablear `init` en `build_parser()` y `_main()`, extendiendo el alias de M07 a `_ALL_COMMANDS = (*COMMANDS, "config", "init")` (sin modificar `COMMANDS` todavía, D-05), con crecimiento neto `<= 0` en `cli.py`.
- Crear `tests/test_init_wizard.py` con grupos `UT-CLI-25` y `UT-CLI-26`.

## Fuera de alcance

- Promoción de `"config"` e `"init"` a `cli.COMMANDS`, subida de `__version__` a `3.0.0a7` y documentación en READMEs / `SKILL.md` / `INTERFACES.md` (M09).

## Ámbito de escritura

- `src/mailquery/init_wizard.py` (nuevo)
- `src/mailquery/cli_help.py`
- `src/mailquery/cli.py` (crecimiento neto `<= 0` líneas)
- `tests/test_init_wizard.py` (nuevo)
- `docs/plan/empaquetado-init-config/M08-asistente-init.md`
- `docs/plan/empaquetado-init-config/evidence/M08.md`
- `docs/plan/empaquetado-init-config/work/M08-handoff.md`
- `docs/plan/empaquetado-init-config/work/M08-proposals.md`

## Especificación

Rangos de `docs/changes/init-y-config-cli.md`:

- `### 3. Asistente mailquery init` (líneas 64–97)
- `**RF-106.**` (líneas 133–146)
- `**AC-156.**` a `**AC-160.**` (líneas 162–170)

## Puntos de entrada en el código

- `src/mailquery/cli.py`: `_ROOT_EPILOG` (línea 125), `_NEW_EPILOG` (231), `build_parser` (395), `_main` (799), `_run_doctor` (2282), `_collect_doctor_checks` (2666) en commit `80e002e`.
- `src/mailquery/harness_install.py`: `mcp_install_prompt`, `skill_install_prompt` (creados en M02).
- `src/mailquery/config_writer.py`: `load_raw_config`, `render_config_toml`, `apply_config_change` (creados en M05).

## Refactors previos

- Mover `_NEW_EPILOG` (~22 líneas) de `src/mailquery/cli.py` a `src/mailquery/cli_help.py` antes de cablear `register_init_parser` y `run_init` en `cli.py`, garantizando crecimiento neto `<= 0`.

## Decisiones aplicables

- **D-04 (Contención de archivos legacy).** `src/mailquery/cli.py` no crece; todo el asistente vive en `src/mailquery/init_wizard.py` sin dependencias externas.
- **D-05 (Promoción diferida de `cli.COMMANDS`), revisada tras M04.** `COMMANDS` tiene 8 (`skill` promovido en M04). M08 extiende el alias de M07 a `_ALL_COMMANDS = (*COMMANDS, "config", "init")`; M09 promueve `config` e `init` a `COMMANDS` (10), elimina el alias y actualiza in-place las aserciones `len(COMMANDS)` de 8 a 10.
- **D-06 (Paridad de ayuda raíz con `tests/test_cli.py`).** Actualizar solo la línea `Output:` de `_ROOT_EPILOG` (conservando `"only non-JSON output"`); no añadir nuevos comandos a `Examples:`.
- **D-08 (Términos prohibidos por `_STALE_TEXT_PATTERNS`).** No usar la palabra `preflight` ni las frases `standard library only` / `solo biblioteca estándar` en `--help` ni en docstrings de `cli.py` (usar "environment checks" / "doctor checks" y "no external runtime dependencies").

## Fases

**Tabla: Fases de M08**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Implementar `src/mailquery/init_wizard.py` (preflight, cuentas/plugins, `--advanced`, `--yes`, `--dry-run`, cierre) | 🟢 |
| 2 | Mover `_NEW_EPILOG` a `cli_help.py`, actualizar `_ROOT_EPILOG` y cablear `init` en `cli.py` (crecimiento neto `<= 0`) | 🟢 |
| 3 | Crear `tests/test_init_wizard.py` (`UT-CLI-25`, `UT-CLI-26`) y verificar con `run-test.py one` | 🟢 |
| 4 | Compuerta final (`suite`, `cov`, `verify-milestone.py`), evidencia y propuestas | 🟢 |

## Pruebas

- Grupo nuevo `UT-CLI-25` (AC-156, AC-157, AC-158, RF-106) en `tests/test_init_wizard.py`:
  - `.01` Primera ejecución `mailquery init --yes --account "<account>"`: ejecuta preflight, crea `~/.mailquery/config.toml` (`0600`) con `[scope."<account>"]` sin `mailbox_list`, valida con `doctor` y sale con `0` sin tocar el store de correo.
  - `.02` Primera ejecución con `--dry-run`: muestra el contenido completo del `config.toml` propuesto y sale con `0` sin escribir en disco.
  - `.03` Sin TTY y sin `--yes`/`--account` (o `--yes` sin `--account`): falla con `E_USAGE` (exit `2`) explicando invocación no interactiva.
  - `.04` Preflight fallido en modo no interactivo aborta con el código correspondiente sin crear `config.toml`; en modo interactivo permite reintentar y continuar si el segundo intento pasa.
  - `.05` Re-ejecución sobre `config.toml` existente con `mailbox_list` y secciones (`[search]`, `[content]`): muestra diff unificado al añadir cuenta y preserva intactos `mailbox_list` y secciones; si no hay cambios imprime `No changes.` sin crear `.bak-*`.
  - `.06` Modo interactivo con `--advanced`: permite actualizar `search.max_age`, `attachments.enabled` y `content.url_display` validando contra §15.1 (y rechaza entradas inválidas).
  - `.07` Re-ejecución con modificación crea respaldo `.bak-<ts>` (`0600`) antes de escribir atómicamente (`0600`).
  - `.08` Plugin instalado cuyo `accounts()` falla (p. ej. falta `<driver>.toml`, `AUTH`, `NETWORK`): muestra su `hint`, no toca `<driver>.toml` y continúa con el backend nativo y plugins sanos.
  - `.09` Cuenta seleccionada sin `INBOX`: muestra aviso explícito para añadir carpetas con `mailquery mailboxes --text --account` y `mailquery config add`.
- Grupo nuevo `UT-CLI-26` (AC-159, AC-160 parcial, RF-106) en `tests/test_init_wizard.py`:
  - `.01` Salida de cierre de `mailquery init` contiene: (1) hint de carpetas adicionales (`mailquery mailboxes --text --account` y `mailquery config add`), (2) bloque opcional MCP con `mailquery mcp install` y su prompt de copiar y pegar, (3) bloque opcional skill con `mailquery skill install` y su prompt de copiar y pegar.
  - `.02` `mailquery init --help` termina con exit `0`, texto plano sin ANSI, secciones `Options:`, `Examples:`, `Notes:` (§12.7).
- Comando puntual: `python3 scripts/run-test.py one tests/test_init_wizard.py`

## Documentación

Ayuda `mailquery init --help` en `src/mailquery/init_wizard.py` y actualización de `_ROOT_EPILOG` (§12.7).

## Actualizaciones de especificación (propuestas)

Registrar en `work/M08-proposals.md`: contribución a `RC-01`, `RC-03`, `RC-05`, `RC-06`, `RC-07`, `RC-08`, `RC-09`, `RC-11`, y definiciones de `UT-CLI-25` y `UT-CLI-26` para `docs/tests/`.

## Compuertas

- Grupo: `python3 scripts/run-test.py one tests/test_init_wizard.py`
- Suite completa: `python3 scripts/run-test.py suite /tmp/mailquery-plan-empaquetado-init-config-logs/m08-suite.log`
- Cobertura: `python3 scripts/run-test.py cov /tmp/mailquery-plan-empaquetado-init-config-logs/m08-cov.log --include=src/mailquery/init_wizard.py`
- Cierre consolidado: `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La requerida en `RULES.md`, más: conteo de líneas de `src/mailquery/cli.py` (`<=` base) y `src/mailquery/init_wizard.py` (`<= 800`), y confirmación de cero dependencias externas añadidas en `pyproject.toml`.

## Criterio de terminado

- `mailquery init` cumple AC-156…AC-160 (parcial) usando solo `stdlib`.
- Suite completa y `verify-milestone.py` verdes.

## Registro de avance

**Tabla: Registro de avance de M08**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-06 | 1–4 | `init_wizard.py` (653 líneas), cableado con `cli.py` 3304 (−11 vs base) y 28 tests; suite 2235 con 16 fallos smoke conocidos y 11 skips; cobertura `init_wizard.py` 92.9 %. |
