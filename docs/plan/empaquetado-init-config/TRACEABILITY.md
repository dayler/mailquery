# Trazabilidad — `empaquetado-init-config`

**Tabla: Trazabilidad AC → milestone → tests → estado**

| AC | Parte | Milestone | Tests | Estado |
|---|---|---|---|---|
| AC-146 | Recursos embebidos `config.example.toml` y `SKILL.md` vía `importlib.resources` y paridad byte a byte desde paquete aislado | M01 | `PKG-04.01`, `PKG-04.02` (`tests/test_packaging.py`) | 🟢 |
| AC-147 | `mailquery mcp install` texto por defecto (sin escribir en disco) y `--json` (con y sin `--compact`, `resolved_command` resuelto y `null`, sin `config.toml` ni cliente de correo) | M02 | `UT-CLI-23.01`, `UT-CLI-23.02`, `UT-CLI-23.03` (`tests/test_harness_install.py`) | 🟢 |
| AC-148 | `mailquery skill install` texto por defecto (sin escribir en disco) y `--json` (con y sin `--compact`) | M02 | `UT-CLI-23.04`, `UT-CLI-23.05` (`tests/test_harness_install.py`) | 🟢 |
| AC-149 | `mailquery skill install --print` (UTF-8 exacto de `SKILL.md`) y `--json --print` (`E_USAGE`, exit `2`) | M02 | `UT-CLI-23.06`, `UT-CLI-23.07` (`tests/test_harness_install.py`) | 🟢 |
| AC-150 | Ayudas `--help` de `mcp`, `mcp install`, `skill`, `skill install` (§12.7) y exclusión en `tools/list` de `mcp serve` (exactamente 6 herramientas) | M02 | `UT-MCP-24.01`, `UT-MCP-24.02` (`tests/test_harness_install.py`) | 🟢 |
| AC-151 | Aviso de deprecación en los 5 scripts (`scripts/install.{sh,ps1,bat}`, `skills/install.{sh,ps1}`) y docs (`README.md`, `README.es.md`, `SKILL.md`, `skills/README.md`, `INTERFACES.md`) | M03, M04 | `UT-INS-02.01`…`UT-INS-02.05` (`tests/test_install_scripts.py`), `DOC-30.01`…`DOC-30.04` (`tests/test_harness_docs.py`) | 🟢 |
| AC-152 | `mailquery mailboxes --account` (JSON y `--text`, errores estándar exit `2`) y `mailquery mailboxes --text` (texto agrupado, `*`, `excluded_stores`) | M06 | `UT-MBX-06.01`…`UT-MBX-06.06` (`tests/test_mailboxes_cli.py`) | 🟢 |
| AC-153 | `mailquery config path`, `list` (texto y `--json`) y `get <key>` (texto y `--json`); clave desconocida ⇒ `E_CONFIG_INVALID` (exit `2`) | M07 | `UT-CFG-10.01`…`UT-CFG-10.04` (`tests/test_config_cli.py`) | 🟢 |
| AC-154 | `mailquery config set`, `add` (cuenta idempotente y carpetas con `resolve_mailbox` sin duplicados case-insensitive) y `remove` (carpeta/bloque, `E_USAGE` si falta) | M07 | `UT-CFG-10.05`…`UT-CFG-10.10` (`tests/test_config_cli.py`) | 🟢 |
| AC-155 | Núcleo de escritura segura (validación en memoria, respaldo `.bak-<ts>` `0600`, reemplazo atómico `0600`, dir `0700`, `No changes.`, `--dry-run`, aislamiento `<driver>.toml`) | M05, M07, M08 | `UT-CFG-09.01`…`UT-CFG-09.10` (`tests/test_config_writer.py`), `UT-CFG-10.05/.06/.11` (`tests/test_config_cli.py`), `UT-CLI-25.05`, `UT-CLI-25.07` (`tests/test_init_wizard.py`) | 🟡 |
| AC-156 | `mailquery init` primera ejecución (`--yes --account`, comprobación `doctor`, `config.toml` sin `mailbox_list`, verificación `doctor`), `--dry-run`, sin TTY ⇒ `E_USAGE` (exit `2`) | M08 | `UT-CLI-25.01`…`UT-CLI-25.04` (`tests/test_init_wizard.py`) | 🟢 |
| AC-157 | `mailquery init` re-ejecución (diff unificado / `No changes.`, preserva `mailbox_list` y secciones existentes) y `--advanced` (`search.max_age`, `attachments.enabled`, `content.url_display`) | M08 | `UT-CLI-25.05`…`UT-CLI-25.07` (`tests/test_init_wizard.py`) | 🟢 |
| AC-158 | `mailquery init` con plugin fallido (muestra `hint`, no toca `<driver>.toml`, continúa con resto) y cuenta sin `INBOX` (aviso hacia `mailboxes --text` + `config add`) | M08 | `UT-CLI-25.08`, `UT-CLI-25.09` (`tests/test_init_wizard.py`) | 🟢 |
| AC-159 | Salida de cierre de `mailquery init` con bloque de carpetas adicionales, bloque opcional MCP + prompt y bloque opcional skill + prompt | M08 | `UT-CLI-26.01` (`tests/test_init_wizard.py`) | 🟢 |
| AC-160 | `--help` de `init`, `config` y todos sus subcomandos (`path`, `list`, `get`, `set`, `add`, `remove`) con exit `0` y formato §12.7 | M07, M08 | `UT-CLI-24.01` (`tests/test_config_cli.py`), `UT-CLI-26.02` (`tests/test_init_wizard.py`) | 🟢 |
| AC-161 | `tools/list` de MCP conserva solo 6 herramientas (sin `init`, `config`, ni parámetro `text` en `mailboxes`), docs actualizados (`README*`, `SKILL.md`, `INTERFACES.md`), `__version__ == "3.0.0a7"` | M06, M09 | `UT-MCP-25.01`, `UT-MCP-25.02` (`tests/test_mailboxes_cli.py`), `UT-MCP-26.01`, `UT-MCP-26.02`, `DOC-31.01`…`DOC-31.03` (`tests/test_harness_docs.py`) | ⚪ |
