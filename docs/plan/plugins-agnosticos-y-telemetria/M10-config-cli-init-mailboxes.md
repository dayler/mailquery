# M10 — `config_cli`, `init_wizard` y `mailboxes_text` sin backend nativo

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 7 / 3. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-3`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m10`, creada desde la punta de la rama de lote.
- **Commit base:** (entregado por el orquestador al lanzar). **Línea base de suite:** (entregada por el orquestador al lanzar).
- **Depende de:** M09 (configuración con `<driver>:` obligatorio). **Usado por:** M13.
- **ACs:** AC-185 (`<driver>:` obligatorio en `config add`/`remove` e `init --yes --account`), AC-188 (`mailboxes --text` sin bloque `excluded_stores`).

## Objetivo

Exigir `<driver>:` en `config_cli.py` e `init_wizard.py`, eliminar los parámetros de inyección específicos de cliente (`mail_root`, `accounts_db`, `_platform_override`), mantener en `init_wizard.py` únicamente la detección autorizada de clientes instalados y retirar `excluded_stores` de `mailboxes_text.py`.

## Alcance

- `src/mailquery/config_cli.py`:
  - Exigir `<driver>:<cuenta>` en `config add` y `config remove`; sin prefijo falla con `E_USAGE` (exit 2) y hint `<driver>:<cuenta>`.
  - Retirar `mail_root`, `accounts_db`, `_platform_override` y referencias a `native_driver`/`sys.platform`.
- `src/mailquery/init_wizard.py`:
  - Exigir `<driver>:<cuenta>` en `init --yes --account` (`E_USAGE` si falta).
  - Retirar `mail_root`, `accounts_db`, `_platform_override`; descubrir clientes/plugins disponibles vía `BackendRegistry` (conservando únicamente la detección autorizada de SO para ofrecer guías de permisos e inicializar cuentas).
- `src/mailquery/mailboxes_text.py`:
  - Eliminar el renderizado del bloque `excluded_stores` (RF-104/RF-117).

## Fuera de alcance

- `search.py` / `output.py` (M11, corre en paralelo en oleada 7).
- `cli.py` / `cli_help.py` (M13).

## Ámbito de escritura

- `src/mailquery/config_cli.py`
- `src/mailquery/init_wizard.py`
- `src/mailquery/mailboxes_text.py`
- `tests/test_config_cli_unit.py` (nuevo, ≤ 1.050 líneas; tests unitarios directos sin `cli.main`)
- `docs/plan/plugins-agnosticos-y-telemetria/M10-config-cli-init-mailboxes.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M10.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M10-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M10-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-112` (líneas 65–78), `RF-115` (líneas 108–121), `RF-117` (líneas 147–159).
- `AC-185`, `AC-188` (líneas 344–351).

## Puntos de entrada en código

En `3b5b5f2`:

- `src/mailquery/config_cli.py` (717 líneas), `src/mailquery/init_wizard.py` (761 líneas), `src/mailquery/mailboxes_text.py` (132 líneas).

## Refactors previos

Ninguno (mantener los 3 archivos ≤ 800 líneas).

## Decisiones aplicables

- **D-04, D-05:** 3 `src/` + 1 módulo unitario no-CLI nuevo (`tests/test_config_cli_unit.py`); los tests que invocan `cli.main` (`tests/test_config_cli.py`, `tests/test_mailboxes_cli.py`, `tests/test_init_wizard.py`) se migran en M15b tras M13.

## Fases

**Tabla: Fases de M10**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `config_cli.py` (`<driver>:` obligatorio, sin parámetros de cliente) | ✅ |
| 2 | Actualizar `init_wizard.py` y retirar `excluded_stores` de `mailboxes_text.py` | ✅ |
| 3 | Crear `tests/test_config_cli_unit.py` (pruebas unitarias directas de `config_cli`, `init_wizard` y `mailboxes_text`), evidencia y cierre | ✅ |

## Pruebas

- Crear `tests/test_config_cli_unit.py` probando directamente sin `cli.main`: `<driver>:` obligatorio en `config add`/`remove` e `init --yes --account` (`E_USAGE` si falta), ausencia de `mail_root`/`accounts_db`/`_platform_override`, y renderizado de `mailboxes_text.py` sin `excluded_stores`.
- Comando: `python3 scripts/run-test.py one tests/test_config_cli_unit.py`

## Documentación

Ninguna (M16 actualiza documentos consumidores).

## Actualizaciones de especificación

Proponer en `work/M10-proposals.md`: avance de `RC-07`, `RC-19`, `RC-22`.

## Puertas

- `python3 scripts/run-test.py one tests/test_config_cli_unit.py`
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m10-cov.log --include="src/mailquery/mailboxes_text.py" -- tests/test_config_cli_unit.py` *(la cobertura global de `config_cli.py` e `init_wizard.py` se mide en M16 con la suite completa).*
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-3 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de que los 3 archivos permanecen ≤ 800 líneas.

## Definición de Hecho

- `config_cli.py`, `init_wizard.py` y `mailboxes_text.py` cumplen RF-112, RF-115 y RF-117.
- Tests del ámbito y verificación de cierre en verde.

## Registro de progreso

**Tabla: Registro de progreso de M10**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–3 | `config_cli.py`: `<driver>:` obligatorio en `add`/`remove` (`E_USAGE` exit 2, hint `<driver>:<cuenta>`), sin `mail_root`/`accounts_db`/`backend`/`_platform_override`/`_native_driver`/`_BUILTIN_DRIVERS`/`get_backend`, apertura solo por `BackendRegistry` con `PluginContext(emit_warning=...)` y `driver`; `_resolve_account` por contrato M09; `RESERVED_DRIVER_NAMES` para `opaque`; avisos saneados `"<code>: <detail>"` impresos antes del resultado. `init_wizard.py`: prefijo obligatorio en `--account`, apertura de plugins por registro con sink, comprobaciones de entorno sobre plugins sanos (se conserva `sys.platform` solo para guías de permisos), `excluded_reason` omite cuentas y el aviso del plugin sustituye el bloque de excluidos, `_new_key`/`_existing_key` siempre con prefijo. `mailboxes_text.py`: `_resolve_account` sin `labels_available`, prefijo obligatorio y sin fallback `native_name`, sin bloque `excluded_stores`. `tests/test_config_cli_unit.py`: UT-CFG-12 (.01–.15). Puertas: gate 1 `Ran 15 tests OK`; cobertura `mailboxes_text.py` 90.5 %; `verify-milestone.py` PASS; `test_packaging.py` 38 OK (1 skip) con DOC reanudados. Ver `evidencia/M10.md`. |
