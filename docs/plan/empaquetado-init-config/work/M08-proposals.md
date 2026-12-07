# Propuestas M08 — Asistente `mailquery init`

Propuestas para los documentos compartidos; las aplica el orquestador al integrar. M08 implementa el comportamiento; la reconciliación documental y la promoción de `config`/`init` a `cli.COMMANDS` corresponden a M09.

## Conciliación con el PRD

**Tabla: Contribuciones de M08 a las filas de conciliación**

| ID | Contribución de M08 | Pendiente |
|---|---|---|
| RC-01 | `mailquery --help` documenta `init`, `config` sin `--json` y `mailboxes --text` como salidas no-JSON, conservando `only non-JSON output`. | Completar la excepción de RF-16 en el PRD. |
| RC-03 | Comportamiento completo de RF-106: comprobaciones de entorno, cuentas nativas y de plugins, `--advanced`, `--yes`, `--dry-run`, escritura segura, verificación y cierre. | Redactar RF-106 en `06-requisitos-funcionales.md`. |
| RC-05 | Fila del comando `init` con sus opciones (`-h`, `--dry-run`, `--yes`, `--account`, `--advanced`). | Añadir la fila a `12-cli.md`. |
| RC-06 | Ayuda `mailquery init --help` con `Options`, `Examples` y `Notes`, y ayuda raíz actualizada. | Reconciliar el conteo y la tabla de ayuda de `12.07-ayuda.md`. |
| RC-07 | `init` es la vía guiada para crear `~/.mailquery/config.toml`; el cierre recuerda `mailboxes --text --account` y `config add`. | Documentar el paso posterior a la instalación en `13-despliegue.md`. |
| RC-08 | `init` escribe solo mediante `config_writer.apply_config_change` (validación en memoria, respaldo `0600`, `os.replace` atómico `0600`, directorio `0700`) y nunca toca `<driver>.toml`. | Precisar en `15-configuracion.md` que solo `init` y `config set/add/remove` modifican el archivo. |
| RC-09 | AC-156, AC-157, AC-158 y AC-159 implementados; AC-160 cubierto por `init --help`. | Añadir AC-152…AC-161 al PRD. |
| RC-11 | Cambios visibles: `mailquery init` y su flujo guiado. | Añadir la fila de `init` a `22-versiones.md` (M09). |

## Catálogo de pruebas

**Tabla: Definiciones propuestas para `docs/tests/`**

| Grupo | Caso | Descripción | Criterio |
|---|---|---|---|
| UT-CLI-25 | `.01` | Primera ejecución `init --yes --account`: preflight, `config.toml` `0600` con solo `INBOX`, verificación `doctor`, store intacto. | AC-156 |
| UT-CLI-25 | `.02` | `--dry-run` muestra el archivo completo y no escribe. | AC-156 |
| UT-CLI-25 | `.03` | Sin TTY ni `--yes`/`--account`, `--yes` sin `--account`, sin cuentas o sin selección: `E_USAGE` (2). | AC-156 |
| UT-CLI-25 | `.04` | Entorno no utilizable aborta sin escribir; reintento interactivo continúa; verificación final reportada. | AC-156 |
| UT-CLI-25 | `.05` | Re-ejecución con diff o `No changes.`, preserva `mailbox_list` y secciones, preselección y confirmación. | AC-157 |
| UT-CLI-25 | `.06` | `--advanced` actualiza `search.max_age`, `attachments.enabled` y `content.url_display`, valida y rechaza entradas inválidas. | AC-157 |
| UT-CLI-25 | `.07` | Re-ejecución con cambios crea respaldo `0600` y escribe atómicamente `0600`. | AC-155, AC-157 |
| UT-CLI-25 | `.08` | Plugin con `accounts()` fallido muestra `hint`, no toca `<driver>.toml` y continúa; plugin sano declarable. | AC-158 |
| UT-CLI-25 | `.09` | Cuenta sin `INBOX`: aviso con `mailboxes --text --account` y `config add`. | AC-158 |
| UT-CLI-26 | `.01` | Cierre con hint de carpetas y bloques MCP/skill, cada comando seguido de su prompt. | AC-159 |
| UT-CLI-26 | `.02` | `init --help` sale con 0, secciones y texto plano. | AC-160 |

## Notas para M09

- Promover `config` e `init` a `cli.COMMANDS` (de 8 a 10), eliminar `_ALL_COMMANDS` y actualizar las aserciones `len(COMMANDS)`.
- Actualizar `README.md`, `README.es.md`, `SKILL.md`, `INTERFACES.md` y `__version__` a `3.0.0a7`.
- El alias actual es `_ALL_COMMANDS = (*COMMANDS, "config", "init")`; `COMMANDS` no se modificó en M08.