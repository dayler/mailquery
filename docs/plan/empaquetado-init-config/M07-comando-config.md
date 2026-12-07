# M07 — Comando `mailquery config` (`path`, `list`, `get`, `set`, `add`, `remove`)

- **Especificación:** `docs/changes/init-y-config-cli.md` (contribuye sin completarla sola).
- **Ola / lote:** 5 / 2. **Rama de lote:** `feature/empaquetado-init-config-batch-2`. **Rama de milestone:** `feature/empaquetado-init-config-m07`, creada desde el tip del lote.
- **Commit base:** `c9a2b39` (tip de `feature/empaquetado-init-config-batch-2`). **Línea base de suite:** `Ran 2195 tests — FAILED (failures=14, errors=2, skipped=11)`; los 16 fallos son los de D-09 (smoke, permisos de Full Disk Access).
- **Depende de:** M05 (`config_writer.py`), M06 (integración secuencial en `cli.py`). **Usado por:** M08, M09.
- **ACs:** AC-153 (completo), AC-154 (completo), AC-155 (CLI `--dry-run`, respaldo y `No changes.`), AC-160 (parcial: `config --help` y los 6 subcomandos `--help`).

## Objetivo

Implementar el comando de operador `mailquery config` con sus 6 subcomandos (`path`, `list`, `get`, `set`, `add`, `remove`), validaciones estrictas de §15, escritura segura vía `config_writer.py` y ayudas §12.7.

## Alcance

- Crear `src/mailquery/config_cli.py` (`<= 680` líneas):
  - `register_config_parser(subparsers, help_formatter, style_parser)` con raíz `config` y 6 subcomandos (`path`, `list`, `get`, `set`, `add`, `remove`), todos con `-h`/`--help` y epílogos §12.7 (`Options`, `Examples`, `Notes`).
  - `run_config(args, home_path, *, mail_root, accounts_db, backend, registry, compact) -> int`:
    - `path`: imprime la ruta de `home_path / "config.toml"` e indica si existe (exit `0`).
    - `list [--json]`: muestra cuentas declaradas en `[scope]` (con sus `mailbox_list`) y opciones activas frente a los valores por defecto de §15.1; por defecto texto legible en inglés, con `--json` objeto JSON único respetando `--compact`.
    - `get <key> [--json]`: devuelve el valor efectivo de una clave documentada de §15.1 (texto o `--json` respetando `--compact`); clave desconocida ⇒ `E_CONFIG_INVALID` (exit `2`).
    - `set <key> <value> [--dry-run]`: valida clave, tipo y rango contra §15.1–§15.3 (inválido ⇒ `E_CONFIG_INVALID`, exit `2` sin escribir), aplica mediante `config_writer.apply_config_change` (`No changes.`, diff/preview en `--dry-run`, respaldo + escritura atómica `0600`).
    - `add <account> [<folder> ...] [--dry-run]`: valida cuenta contra el driver (nativo o `<driver>:`) y, si hay carpetas, cada carpeta mediante `resolve_mailbox(account_uuid, ref)` antes de guardar. Sin carpetas declara `[scope."<account>"]` sin `mailbox_list` (idempotente si ya existe); con carpetas asegura el bloque y añade a `mailbox_list` sin duplicados (comparación case-insensitive). Nunca toca `<driver>.toml`.
    - `remove <account> [<folder> ...] [--dry-run]`: sin carpetas elimina `[scope."<account>"]`; con carpetas elimina esas carpetas de `mailbox_list` (si queda vacío elimina la clave `mailbox_list` conservando la cuenta). Si la cuenta no está declarada o alguna carpeta no está en `mailbox_list` ⇒ `E_USAGE` (exit `2`) sin modificar el archivo.
- Refactor compensatorio en `src/mailquery/cli.py` + `src/mailquery/cli_help.py`:
  - Mover `_DOCTOR_EPILOG` (~14 líneas) de `src/mailquery/cli.py` a `src/mailquery/cli_help.py` para compensar el cableado de `config` en `build_parser()` y `_main()`.
  - Declarar en `cli.py` `_ALL_COMMANDS = (*COMMANDS, "config")` y usarlo en `_guess_command`/`_show_command_index` (M04 eliminó el alias al promover `skill` a `COMMANDS`; sin tocar `COMMANDS` todavía, D-05).
- Crear `tests/test_config_cli.py` con grupos `UT-CFG-10` y `UT-CLI-24`.

## Fuera de alcance

- Asistente `mailquery init` (M08).
- Promoción de `"config"` a `cli.COMMANDS`, documentación en READMEs / `SKILL.md` y versión `3.0.0a7` (M09).

## Ámbito de escritura

- `src/mailquery/config_cli.py` (nuevo)
- `src/mailquery/cli_help.py`
- `src/mailquery/cli.py` (crecimiento neto `<= 0` líneas)
- `tests/test_config_cli.py` (nuevo)
- `docs/plan/empaquetado-init-config/M07-comando-config.md`
- `docs/plan/empaquetado-init-config/evidence/M07.md`
- `docs/plan/empaquetado-init-config/work/M07-handoff.md`
- `docs/plan/empaquetado-init-config/work/M07-proposals.md`

## Especificación

Rangos de `docs/changes/init-y-config-cli.md`:

- `### 2. Comando mailquery config` (líneas 41–63)
- `**RF-105.**` (líneas 120–131)
- `**AC-153.**`, `**AC-154.**`, `**AC-155.**` y `**AC-160.**` (líneas 156–160, 170)

## Puntos de entrada en el código

- `src/mailquery/cli.py`: `_DOCTOR_EPILOG` (línea 166), `build_parser` (395), `_main` (799), `_open_drivers` (1424) en commit `80e002e`.
- `src/mailquery/config_writer.py`: `CONFIG_KEYS`, `load_raw_config`, `render_config_toml`, `apply_config_change` (creados en M05).
- `src/mailquery/config.py`: `_resolve_account` (línea 994 en commit `80e002e`), `_driver_not_loaded` (952).
- `src/mailquery/backends/base.py`: `resolve_mailbox(account_uuid, ref)`.

## Refactors previos

- Mover `_DOCTOR_EPILOG` (~14 líneas) de `src/mailquery/cli.py` a `src/mailquery/cli_help.py` antes de cablear `register_config_parser` y `run_config` en `cli.py`, garantizando crecimiento neto `<= 0`.

## Decisiones aplicables

- **D-04 (Contención de archivos legacy).** `src/mailquery/cli.py` no crece; toda la lógica de `mailquery config` vive en `src/mailquery/config_cli.py`.
- **D-05 (Promoción diferida de `cli.COMMANDS`), revisada tras M04.** `COMMANDS` tiene 8 elementos (`skill` promovido en M04). M07 reintroduce `_ALL_COMMANDS = (*COMMANDS, "config")` para `_guess_command`/`_show_command_index` sin tocar `COMMANDS`; M09 promueve `config` e `init` a `COMMANDS` (10) y actualiza in-place las dos aserciones `len(COMMANDS)` de 8 a 10.

## Fases

**Tabla: Fases de M07**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Implementar `src/mailquery/config_cli.py` (parser + 6 subcomandos) | 🟢 |
| 2 | Mover `_DOCTOR_EPILOG` a `cli_help.py` y cablear `config` en `cli.py` (crecimiento neto `<= 0`) | 🟢 |
| 3 | Crear `tests/test_config_cli.py` (`UT-CFG-10`, `UT-CLI-24`) y verificar con `run-test.py one` | 🟢 |
| 4 | Compuerta final (`suite`, `cov`, `verify-milestone.py`), evidencia y propuestas | 🟢 |

## Pruebas

- Grupo nuevo `UT-CFG-10` (AC-153, AC-154, AC-155, RF-105) en `tests/test_config_cli.py`:
  - `.01` `config path`: imprime ruta de `config.toml` e indica si existe / no existe.
  - `.02` `config list` (texto, `--json` y `--json --compact`): muestra cuentas declaradas con `mailbox_list` y opciones frente a defaults de §15.1.
  - `.03` `config get <key>` (texto y `--json`): devuelve valor efectivo para claves documentadas (p. ej. `search.max_age`, `attachments.enabled`, `content.url_display`, `logging.level`, `lock.retries`).
  - `.04` `config get` / `set` con clave desconocida ⇒ `E_CONFIG_INVALID` (exit `2`) sin escribir.
  - `.05` `config set <key> <value>` válido actualiza el valor; tipo o rango inválido ⇒ `E_CONFIG_INVALID` (exit `2`) sin escribir.
  - `.06` `config add "<account>"` sin carpetas declara `[scope."<account>"]` sin `mailbox_list`; re-ejecutar imprime `No changes.` (idempotente).
  - `.07` `config add "<account>" "<folder>"` valida cuenta contra driver y carpeta con `resolve_mailbox`, añade a `mailbox_list` sin duplicados case-insensitive; carpeta/cuenta inválida falla con error estándar (exit `2`) sin escribir.
  - `.08` `config remove "<account>" "<folder>"` elimina la carpeta; al quitar la última carpeta elimina la clave `mailbox_list` y conserva la cuenta.
  - `.09` `config remove "<account>"` elimina el bloque `[scope."<account>"]`.
  - `.10` `config remove` sobre cuenta no declarada o carpeta ausente en `mailbox_list` ⇒ `E_USAGE` (exit `2`) sin tocar `config.toml`.
  - `.11` `--dry-run` en `set`/`add`/`remove` muestra previsualización o diff sin crear respaldo ni escribir; escritura real sobre archivo existente crea `.bak-<ts>` (`0600`) y no toca `<driver>.toml`.
- Grupo nuevo `UT-CLI-24` (AC-160 parcial, RF-105) en `tests/test_config_cli.py`:
  - `.01` `mailquery config --help` y `mailquery config <subcommand> --help` para `path`, `list`, `get`, `set`, `add`, `remove`: exit `0`, texto plano sin ANSI, secciones `Options:`, `Examples:`, `Notes:` (§12.7).
- Comando puntual: `python3 scripts/run-test.py one tests/test_config_cli.py`

## Documentación

Ayudas `--help` de `config` y sus 6 subcomandos en `src/mailquery/config_cli.py` (§12.7).

## Actualizaciones de especificación (propuestas)

Registrar en `work/M07-proposals.md`: contribución a `RC-01`, `RC-03`, `RC-05`, `RC-06`, `RC-08`, `RC-09`, `RC-11`, y definiciones de `UT-CFG-10` y `UT-CLI-24` para `docs/tests/`.

## Compuertas

- Grupo: `python3 scripts/run-test.py one tests/test_config_cli.py`
- Suite completa: `python3 scripts/run-test.py suite /tmp/mailquery-plan-empaquetado-init-config-logs/m07-suite.log`
- Cobertura: `python3 scripts/run-test.py cov /tmp/mailquery-plan-empaquetado-init-config-logs/m07-cov.log --include=src/mailquery/config_cli.py`
- Cierre consolidado: `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La requerida en `RULES.md`, más: conteo de líneas de `src/mailquery/cli.py` (`<=` base) y `src/mailquery/config_cli.py` (`<= 800`).

## Criterio de terminado

- Los 6 subcomandos de `mailquery config` cumplen AC-153, AC-154, AC-155 y AC-160 (parcial).
- Suite completa y `verify-milestone.py` verdes.

## Registro de avance

**Tabla: Registro de avance de M07**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-06 | 1–4 | `config_cli.py` (679 líneas), `cli.py` 3317→3315, `_DOCTOR_EPILOG` movido; 12 tests nuevos (`UT-CFG-10` 11, `UT-CLI-24` 1); suite 2207 con los 16 fallos D-09; cobertura `config_cli.py` 89.5%. |
