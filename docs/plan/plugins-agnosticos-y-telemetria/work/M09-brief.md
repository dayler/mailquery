# Brief M09 — empaquetado + config con prefijo `<driver>:` obligatorio

**Workdir de todos los comandos (nunca prefijar `cd`):** `/Users/dayler/dev/github/mailquery/.worktrees/m09`
**Rama:** `feature/plugins-agnosticos-y-telemetria-m09` · **Base:** `75735c8` (punta batch-3). Lote 3 / W6. Depende M03/M06/M08 (integrados); lo consumen M10/M11/M17.
**Logs:** `/tmp/mplan-plugins-agnosticos-y-telemetria`.

Leer primero: `REGLAS.md` + `M09-packaging-config.md` + este brief (íntegros; AGENTS.md ya inyectado). Luego solo los rangos citados. Primer commit: rellenar placeholders del milestone (Fases).

## Objetivo
AC-180 (entry points de plugin + `src/mailquery_plugins` en coverage.source) y AC-185 (prefijo `<driver>:` obligatorio en `[scope]`, sin inferencia por SO).

## Ámbito de escritura (14 archivos; nada más)
`pyproject.toml`; `src/mailquery/{config_schema,config,config_writer}.py`; `tests/{test_config_writer,test_config_reorg,test_packaging,test_cli_style}.py`; `tests/fakes/{plugin,run_cli}.py`; `docs/plan/plugins-agnosticos-y-telemetria/M09-packaging-config.md`; `.../evidencia/M09.md`; `.../work/M09-handoff.md`; `.../work/M09-proposals.md`.
`test_cli_style.py` añadido por D-08 (delta 4). Fuera de ámbito → handoff nombrando archivo+cambio. Docs compartidos → solo propuestas en `work/M09-proposals.md`.

## Especificación (UC arquitectura-plugins-agnostica.md @ 3b5b5f2)
RF-113 L79–91 · RF-115 L108–121 · RF-118 L176–179 · AC-180/185 L334–345. `pyproject.toml` L35–63.
IDs libres: `UT-PL-11` (nuevo); `PKG-01` existe en test_packaging.py (actualizar test_pkg_01_02).

## Puntos de entrada (base 75735c8; relocalizar por función si se movieron)
- **pyproject.toml**: entry points L36–38 → legados BORRADOS `mailquery.backends.*`; cambiar a `apple_mail = "mailquery_plugins.apple_mail:AppleMailBackend"`, `outlook = "mailquery_plugins.outlook:OutlookBackend"`. coverage.source L61 → añadir `"src/mailquery_plugins"`.
- **config_schema.py**: `_parse_scopes` (L659), rama sin prefijo L676–696 (hoy `driver=None` nativo) → exigir prefijo `[a-z0-9_]{1,64}` (`is_valid_driver`); falta → `E_CONFIG_INVALID` exit 2 + hint `<driver>:<cuenta>`. `ScopeEntry.driver` L190, `resolve_scope` (localizar).
- **config.py**: L106 import ROTO `platform_native_driver` → retirar. L113 `_INTERNAL_DRIVERS` literal → D-07 `RESERVED_DRIVER_NAMES` (`plugins/api.py:55`); conservar `_is_internal_driver`. L619–636 `declared_drivers` (L626 `platform_native_driver()`, L630 `uses_native`), L639 `driver_in_scope`, L644 `require_driver_in_scope` → sin inferencia SO. L508/566–582 `_unknown_account` (filtra `excluded` L568, lanza `E_CONFIG_ACCOUNT_UNKNOWN` L578) → cuenta declarada con `excluded_reason` se OMITE con warning, no error. L536–549 `labels_available`/`E_ACCOUNT_LABELS_UNAVAILABLE` L545 + `_CONSERVATIVE_LABELS_HINT` L122–126 → generalizar, sin refs apple_mail (alinear `W_ACCOUNT_LABELS_UNAVAILABLE` del plugin).
- **config_writer.py**: `_ensure_home` L568/571, `_write_backup` L581/588, `_atomic_write` L603/619: `sys.platform != "win32"` → delegar permisos privados a `_platform.py`.
- **tests/fakes/{plugin,run_cli}.py**: imports post-extracción (legados borrados). NO tocar test_config.py/test_backends.py/test_body_sources.py (M15a–b tras M13).

## Deltas de integración (obligatorios)
1. **Sink `emit_warning` FUERA de M09.** `PluginContext` solo se construye en init_wizard.py:345 / config_cli.py:680 / cli.py:1417,2774 (M10/M13). M09 NO construye ni cablea el sink; warnings confinados a la tríada (omitir `excluded_reason`, migrar `E_ACCOUNT_LABELS_UNAVAILABLE`, prefijo). Deuda de wiring → `work/M09-handoff.md`: M10 (config_cli/init_wizard), M13 (cli), M11 (search.py). Resuelve M08-handoff L17 (excedía ámbito).
2. **Doble `W_STORE_EXCLUDED`:** al omitir cuenta con `excluded_reason`, NO fabricar segundo aviso; el warning lo emite el plugin (subeditar el del plugin si procede). Evitar agrupación `(2)`.
3. **D-07:** config usa `RESERVED_DRIVER_NAMES`, sin nombres hardcodeados; retirada total del alias en M13/M15.
4. **D-08 / test_cli_style.py (ámbito ensanchado):** el guard M04 (import tolerante L13–17 + skipIf L78 sobre InitAndInstallViewTests) reanuda solo al arreglar config.py (cadena init_view→harness_install→cli_help.py:9→config.py, confirmada; NO config_cli/M10). Tras arreglar config.py: correr `tests/test_cli_style.py`, confirmar 4 tests activos (0 skips), RETIRAR el guard (import estricto + quitar skipIf) → ≤121 líneas, re-correr verde. Si no reanudaran, NO forzar import estricto: dejar guard + handoff.
5. **Cov acotada SÍ corre en M09** (REGLAS L30): puerta mide config_writer.py (ya en src/mailquery). El cambio de coverage.source (añadir src/mailquery_plugins) es requerido por milestone L17 (empaquetado/M16) y va commiteado; no afecta la puerta acotada.
6. **Refresco editable = SOLO orquestador** en checkout principal tras integrar M09, NUNCA el hijo en worktree. test_packaging.py en worktree valida entry points en pyproject.toml DIRECTAMENTE y omite comprobación contra metadatos editables de .venv cuando difieren (milestone L18).
7. **Baseline 75735c8.** Known skips: 4 InitAndInstallViewTests (D-08) hasta reanudar. Known failures: regresiones transitorias R-01/D-05 en módulos que importan legados apple_mail/outlook borrados (test_outlook.py, test_attachments.py, etc.) — BY DESIGN hasta M13/M15; NO son fallo de puerta. Suite COMPLETA no se corre (REGLAS L29).
8. `E_ACCOUNT_LABELS_UNAVAILABLE` → M09 (migrar/alinear contrato plugin).
9. tests/fakes: solo imports post-extracción; no migrar tests CLI (M15).
10. **test_packaging.py / cadena cli (resolución bloqueo gate 1, opción c):** test_packaging importa `mailquery.cli` en el top del módulo; cli→config_cli (M10) aún importa `uid.platform_native_driver` (borrado) → ImportError de colección (baseline 75735c8 también rojo = R-01 transitoria). Edición EN ÁMBITO (test_packaging.py es de M09): mover el import de cli a un guard tolerante try/except ImportError (patrón D-08) y skipIf los 2 tests DOC basados en cli cuando cli no importe; los tests de entry points/PKG corren sin importar cli (validan pyproject.toml directamente, milestone L18). NO tocar config_cli.py (M10). El guard se auto-reanuda cuando cli/config_cli importen limpios (M10/M13); retirar el guard entonces (deuda en handoff, M13/M15). Skip reason neutral, sin IDs de milestone (tests solo citan PRD/catálogo). Gate 1 = config_writer + config_reorg + test_packaging colectable; skips conocidos/expected: 1 worktree (PKG-01.02) + 2 DOC → documentar en evidencia. AC-180 (entry points) corre verde; los 2 DOC se difieren, no fallan.

## Puertas (workdir = worktree; salida larga a logs)
1. `python3 scripts/run-test.py one tests/test_config_writer.py tests/test_config_reorg.py tests/test_packaging.py`
2. `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m09-cov.log --include="src/mailquery/config_writer.py" -- tests/test_config_writer.py tests/test_config_reorg.py`
3. `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-3 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`
Requerido (D-08, no puerta de lote): `python3 scripts/run-test.py one tests/test_cli_style.py` → 4 tests, 0 skips, ≤121 líneas.
Evidencia extra: cero refs `apple_mail`/`outlook`/`sys.platform` en los 3 módulos de config.

## Decisiones aplicables
D-04, D-05, D-07, D-08, R-01, R-02. Límites/lectura/retorno: REGLAS.md (~100 calls, mensaje final índice ≤60 líneas, sin merge/push/tags, handoff si fuera de ámbito).

## Relanzamiento
Mismo worktree/rama; leer brief actualizado + work/M09-handoff.md; primer paso verificar estado git.
