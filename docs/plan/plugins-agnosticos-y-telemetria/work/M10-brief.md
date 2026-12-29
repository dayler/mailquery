# Brief M10 — config CLI + init + mailboxes con prefijo `<driver>:` obligatorio

**Workdir de todos los comandos (nunca prefijar `cd`):** `/Users/dayler/dev/github/mailquery/.worktrees/m10`
**Rama:** `feature/plugins-agnosticos-y-telemetria-m10` · **Base:** punta batch-3 (contenido `3394fbf`; worktree creado desde la punta que ya incluye este brief). Lote 3 / W7. Depende M09 (integrado); paralelo con M11 (ámbitos disjuntos).
**Logs:** `/tmp/mplan-plugins-agnosticos-y-telemetria`.

Leer primero: `REGLAS.md` + `M10-config-cli-init-mailboxes.md` + este brief (íntegros; AGENTS.md ya inyectado). Luego solo los rangos citados. Primer commit: rellenar placeholders del milestone (Fases).

## Objetivo
AC-185 (prefijo `<driver>:` obligatorio en `config add`/`remove` e `init --yes --account`; `E_USAGE` exit 2 si falta) y AC-188 (`mailboxes --text` sin bloque `excluded_stores`). RF-112/115/117.

## Ámbito de escritura (8 archivos; nada más)
`src/mailquery/{config_cli,init_wizard,mailboxes_text}.py`; `tests/test_config_cli_unit.py` (nuevo ≤1050); `docs/plan/plugins-agnosticos-y-telemetria/M10-config-cli-init-mailboxes.md`; `.../evidencia/M10.md`; `.../work/M10-handoff.md`; `.../work/M10-proposals.md`.
Fuera de ámbito → handoff nombrando archivo+cambio. Docs compartidos (`docs/tests/`, UC, matriz) → solo propuestas en `work/M10-proposals.md`. NO tocar `test_config_cli.py`/`test_init_wizard.py`/`test_mailboxes_cli.py` (M15b).

## Especificación (UC `docs/changes/arquitectura-plugins-agnostica.md`, base 3394fbf; relocalizar por heading)
RF-112 L65–90 · RF-115 L108–120 · RF-117 L147–158 · AC-185 L344 · AC-188 L350.
Catálogo: `docs/tests/cli-config.md` UT-CFG-10 L372 / UT-CFG-11 L392 / UT-CLI-25 L427; `docs/tests/acceptance-matrix.md` AC-185 L188 / AC-188 L191.
Interfaces: `docs/interfaces/12-cli/12.07-2-ayuda.md` (ayuda subcomandos config/init, RC-22) y sección `config add`/`remove`/`mailboxes` (relocalizar por heading).

## IDs libres de test
Nuevo grupo **UT-CFG-12** en `tests/test_config_cli_unit.py` (UT-CFG llega a 11; **UT-CLI-28 RESERVADO** a M13/M15 CLI con `cli.main`, NO usarlo). Proponer alta UT-CFG-12 en proposals.

## Puntos de entrada (base 3394fbf; relocalizar por función)
`config_cli.py` (717 líneas, ≤800): import roto L36 `platform_native_driver` (borrado M09 ⇒ ImportError de toda la cadena cli; ARREGLAR reanuda DOC-17.03/28.01 del guard test_packaging) · `run_config` L236 / `_dispatch` L267 (params `mail_root`/`accounts_db` L240–241/271–272 a retirar) · `_run_list` L313 (L324 `entry.driver or platform_native_driver()` → driver siempre str) · `_run_add` L414 (L426 `_native_driver(backend,_platform_override(...))`) · `_run_remove` L473 · `_split_account` L534 · `_native_driver` L548 (L550 `platform_native_driver` → BORRAR) · `_split_scope_key` L580 · `_platform_override` L649 (BORRAR) · `_open_driver` L654 (retirar platform/mail_root/accounts_db; **L680 `PluginContext(...)` YA existe ⇒ cablear `emit_warning=...`**, deuda sink §4) · `_close_native_ids` L710.
`init_wizard.py` (761 líneas, ≤800): L22 `get_backend` legado → BackendRegistry · import roto L35 `platform_native_driver` (BORRAR) · `run_init` L130 (mail_root/accounts_db L134–135; L166–172 `get_backend(...)`+`_native_driver` → retirar) · `_run_environment_checks` L270 (**L283/289/296/302 `sys.platform` = detección de SO AUTORIZADA para guías de permisos: CONSERVAR**) · `_collect_targets` L316 (L333 `registry.installed()`, L341 `metadata.get("internal")` → RESERVED_DRIVER_NAMES, L345 `PluginContext` ⇒ cablear sink) · `_report_excluded_stores` L362 (retirar) · `_split_account` L495 · `_existing_key` L544 · `_native_driver` L703 (BORRAR) · `_platform_override` L708 (BORRAR). `init --yes --account` sin prefijo ⇒ `E_USAGE` exit 2.
`mailboxes_text.py` (132 líneas, ≤800): L12 import `_resolve_account` · `filter_mailboxes_payload` L38 (L59–62 `_resolve_account(..., bool(labels_available))` → contrato M09 `_resolve_account(key, accounts, *, opaque=False)`; el 3er posicional ya es TypeError, adaptar) · `render_mailboxes_text` L75 (L92–97 bloque `excluded_stores` → ELIMINAR, AC-188) · `_split_account_ref` L105 · `_driver_backend` L115.

## Contrato M09 consumido (ya en config.py)
`ScopeEntry.driver/account: str` siempre; `resolve_scope(config, backend, excluded=None, *, drivers=None, with_mailboxes=True)` sin `native=`; `_resolve_account(key, accounts, *, opaque=False)` sin labels_available; `AccountRow.excluded_reason` (omitir sin duplicar warning); labels → `W_ACCOUNT_LABELS_UNAVAILABLE` por sink plugin; `RESERVED_DRIVER_NAMES` de `mailquery.plugins.api` (alias D-07 hasta M13/M15). Sink §4: `emit_warning(code, detail)` → `"<code>: <detail>"` a warnings, sanitizar; NO fabricar segundo `W_STORE_EXCLUDED`.

## Baseline y fallos conocidos (R-01)
Base `3394fbf`. `config_cli.py` L36 + `init_wizard.py` L35 importan `platform_native_driver` (borrado M09) ⇒ `mailquery.cli` no importa ⇒ todo lo que colecciona cli está ROJO por diseño (test_cli.py, DOC de test_packaging con guard skipIf). M10 lo repara. Su gate `test_config_cli_unit.py` importa config_cli/init_wizard/mailboxes_text directo (no cli) y queda verde tras el arreglo. Registrar al inicio la línea de resumen del gate. Al arreglar L36/L35 los 2 DOC skipIf de test_packaging se reanudan solos (verificar; retirar el guard = M13/M15, fuera de ámbito).

## Decisiones aplicables
D-04, D-05, D-07, R-01, R-02. Límites/lectura/retorno: REGLAS.md (~100 calls, final ≤60 líneas, sin merge/push/tags, handoff si fuera de ámbito). src/comments NUNCA citan IDs plan/AC/milestone; tests sí PRD/catálogo, nunca milestones.

## Puertas (workdir = worktree; logs a /tmp/mplan-…)
1. `python3 scripts/run-test.py one tests/test_config_cli_unit.py`
2. `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m10-cov.log --include="src/mailquery/mailboxes_text.py" -- tests/test_config_cli_unit.py`
3. `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-3 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`
Confirmar los 3 src ≤800. Propuestas RC-07/19/22 + alta UT-CFG-12.

## Relanzamiento
Mismo worktree/rama; leer brief actualizado + work/M10-handoff.md; primer paso verificar estado git.