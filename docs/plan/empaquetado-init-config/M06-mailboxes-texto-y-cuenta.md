# M06 — Vista legible (`--text`) y filtro `--account` en `mailquery mailboxes` y exclusión en MCP

- **Especificación:** `docs/changes/init-y-config-cli.md` (contribuye sin completarla sola).
- **Ola / lote:** 4 / 2. **Rama de lote:** `feature/empaquetado-init-config-batch-2`. **Rama de milestone:** `feature/empaquetado-init-config-m06`, creada desde el tip del lote.
- **Commit base:** `96a2364` (tip de `feature/empaquetado-init-config-batch-2`). **Línea base de suite:** `Ran 2177 tests — FAILED (failures=14, errors=2, skipped=12)` (16 fallos conocidos de `tests/test_smoke.py`, D-09).
- **Depende de:** M04 (ejecutable en paralelo con M05). **Usado por:** M07, M09.
- **ACs:** AC-152 (completo), AC-161 (parcial: esquema MCP de `mailboxes` excluye `text` y permite `account`).

## Objetivo

Añadir `--account <account>` y `--text` a `mailquery mailboxes` manteniendo el contrato JSON intacto por defecto, y excluir `text` del esquema de la herramienta `mailboxes` en `mailquery mcp serve`.

## Alcance

- Crear `src/mailquery/mailboxes_text.py` (`<= 300` líneas):
  - `MAILBOXES_EPILOG`: epílogo actualizado de `mailboxes --help` (en inglés, §12.7) que incluye ejemplos y notas de `--account` y `--text` (extraído de `cli.py` para compensar líneas).
  - `filter_mailboxes_payload(payload: dict, account_ref: str, *, opened: Mapping[str, Any], native_name: str, registry: BackendRegistry) -> dict`: resuelve `account_ref` con las reglas y orden exactos de §15.2 (`[<driver>:]<etiqueta | email | uuid | prefijo>=8>`), devolviendo `E_DRIVER_UNKNOWN`, `E_CONFIG_ACCOUNT_UNKNOWN` o `E_ACCOUNT_AMBIGUOUS` (exit `2`) cuando corresponda, y filtrando `payload["accounts"]` a esa única cuenta.
  - `render_mailboxes_text(payload: dict) -> str`: genera texto plano en inglés agrupado por cuenta (orden de RF-77), mostrando identificador visible (`label` / `driver`), si está declarada, y cada carpeta con su `path` exacto (marcando con `*` las carpetas incluidas en el alcance actual). Si existen `excluded_stores`, añade un bloque final con cada store y su motivo.
- Actualizar `src/mailquery/mcp_server.py`:
  - Añadir `"mailboxes": frozenset({"text"})` a `_HIDDEN_PARAMETERS` (línea 44) para que `tools/list` nunca exponga `text` y `build_argv("mailboxes", {"text": True})` falle con `E_USAGE`, manteniendo `account` disponible.
- Actualizar `src/mailquery/cli.py` (crecimiento neto `<= 0` líneas):
  - Eliminar `_MAILBOXES_EPILOG` de `cli.py` (importar `MAILBOXES_EPILOG` desde `mailquery.mailboxes_text`) para compensar las líneas añadidas.
  - Añadir `--account` (`metavar="ACCOUNT"`) y `--text` (`action="store_true"`) a `mailboxes_parser`.
  - En `_run_command` / `_execute`: aplicar `filter_mailboxes_payload` cuando `args.account` está presente (en JSON y en `--text`) y escribir `render_mailboxes_text(payload)` en `stdout` cuando `args.text` está activo (en lugar de `write_json`).
- Crear `tests/test_mailboxes_cli.py` con grupos `UT-MBX-06` y `UT-MCP-25`.

## Fuera de alcance

- Comandos `mailquery config` (M07) y `mailquery init` (M08).
- Documentación en READMEs / `SKILL.md` / `INTERFACES.md` (M09).

## Ámbito de escritura

- `src/mailquery/mailboxes_text.py` (nuevo)
- `src/mailquery/mcp_server.py`
- `src/mailquery/cli.py` (crecimiento neto `<= 0` líneas)
- `tests/test_mailboxes_cli.py` (nuevo)
- `docs/plan/empaquetado-init-config/M06-mailboxes-texto-y-cuenta.md`
- `docs/plan/empaquetado-init-config/evidence/M06.md`
- `docs/plan/empaquetado-init-config/work/M06-handoff.md`
- `docs/plan/empaquetado-init-config/work/M06-proposals.md`

## Especificación

Rangos de `docs/changes/init-y-config-cli.md`:

- `### 1. Vista legible y filtro por cuenta en mailquery mailboxes` (líneas 33–40)
- `**RF-104.**` (líneas 107–118)
- `**AC-152.**` (línea 154) y `**AC-161.**` (parte de MCP `mailboxes`, línea 172)

## Puntos de entrada en el código

- `src/mailquery/cli.py`: `_MAILBOXES_EPILOG` (línea 181), `mailboxes_parser` (453), `_run_command` (1538, salida `write_json` en 1695), `_execute` (1783) en commit `80e002e`.
- `src/mailquery/search.py`: `run_mailboxes` (línea 1229).
- `src/mailquery/config.py`: `_resolve_account` (línea 994), `_driver_not_loaded` (952).
- `src/mailquery/mcp_server.py`: `_HIDDEN_PARAMETERS` (línea 44), `tool_definitions` (120), `build_argv` (135).

## Refactors previos

- Extraer `_MAILBOXES_EPILOG` (~14 líneas) de `src/mailquery/cli.py` a `src/mailquery/mailboxes_text.py` antes de añadir `--account`/`--text` y su cableado en `cli.py`, asegurando crecimiento neto `<= 0`.

## Decisiones aplicables

- **D-04 (Contención de archivos legacy).** `src/mailquery/cli.py` no crece; la lógica de filtrado y formateo vive en `src/mailquery/mailboxes_text.py`.

## Fases

**Tabla: Fases de M06**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Crear `src/mailquery/mailboxes_text.py` y actualizar `_HIDDEN_PARAMETERS` en `mcp_server.py` | 🟢 |
| 2 | Extraer `_MAILBOXES_EPILOG` y cablear `--account` / `--text` en `cli.py` (crecimiento neto `<= 0`) | 🟢 |
| 3 | Crear `tests/test_mailboxes_cli.py` (`UT-MBX-06`, `UT-MCP-25`) y verificar con `run-test.py one` | 🟢 |
| 4 | Compuerta final (`suite`, `cov`, `verify-milestone.py`), evidencia y propuestas | 🟢 |

## Pruebas

- Grupo nuevo `UT-MBX-06` (AC-152, RF-104) en `tests/test_mailboxes_cli.py`:
  - `.01` `mailquery mailboxes --account "<label>"` (JSON): exit `0`, conserva contrato JSON y contiene solo esa cuenta.
  - `.02` `mailquery mailboxes --account "<email|uuid|prefijo>"` y `<driver>:<account>`: resuelve según §15.2.
  - `.03` `mailquery mailboxes --text`: exit `0`, texto plano en inglés agrupado por cuenta con `path` exacto, marcador `*` en carpetas incluidas y sin JSON.
  - `.04` `mailquery mailboxes --text --account "<account>"`: filtra la vista legible a esa única cuenta.
  - `.05` `mailquery mailboxes --text` con `excluded_stores`: muestra bloque final con el motivo.
  - `.06` Cuenta inexistente ⇒ `E_CONFIG_ACCOUNT_UNKNOWN` (exit `2`), cuenta ambigua ⇒ `E_ACCOUNT_AMBIGUOUS` (exit `2`), driver desconocido ⇒ `E_DRIVER_UNKNOWN` (exit `2`).
- Grupo nuevo `UT-MCP-25` (AC-161 parcial, RF-104) en `tests/test_mailboxes_cli.py`:
  - `.01` El esquema de la herramienta `mailboxes` en `tool_definitions` no contiene el parámetro `text` y sí expone `account`.
  - `.02` `build_argv("mailboxes", {"text": True})` falla con `E_USAGE` (exit `2`); `build_argv("mailboxes", {"account": "Work"})` genera `["mailboxes", "--account", "Work"]`.
- Comando puntual: `python3 scripts/run-test.py one tests/test_mailboxes_cli.py`

## Documentación

Ayuda `mailquery mailboxes --help` actualizada en `src/mailquery/mailboxes_text.py` (§12.7).

## Actualizaciones de especificación (propuestas)

Registrar en `work/M06-proposals.md`: contribución a `RC-01`, `RC-02`, `RC-05`, `RC-06`, `RC-10`, `RC-11`, y definiciones de `UT-MBX-06` y `UT-MCP-25` para `docs/tests/`.

## Compuertas

- Grupo: `python3 scripts/run-test.py one tests/test_mailboxes_cli.py`
- Suite completa: `python3 scripts/run-test.py suite /tmp/mailquery-plan-empaquetado-init-config-logs/m06-suite.log`
- Cobertura: `python3 scripts/run-test.py cov /tmp/mailquery-plan-empaquetado-init-config-logs/m06-cov.log --include=src/mailquery/mailboxes_text.py,src/mailquery/mcp_server.py`
- Cierre consolidado: `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La requerida en `RULES.md`, más: conteo de líneas de `src/mailquery/cli.py` (`<=` base) y `src/mailquery/mcp_server.py` (`<= 800`).

## Criterio de terminado

- `mailboxes --account` y `mailboxes --text` cumplen AC-152 y mantienen intacto el JSON por defecto.
- MCP `mailboxes` oculta `text` y acepta `account`.
- Suite completa y `verify-milestone.py` verdes.

## Registro de avance

**Tabla: Registro de avance de M06**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-06 | 1–3 | `mailboxes_text.py`, exclusión MCP, cableado en `cli.py` y `tests/test_mailboxes_cli.py`; grupo `UT-MBX-06`/`UT-MCP-25` en verde. |
| 2026-12-06 | 4 | Suite `Ran 2185 tests — FAILED (failures=14, errors=2, skipped=12)` (solo los 16 fallos conocidos D-09); cobertura y verificación registradas en `evidence/M06.md`. |
