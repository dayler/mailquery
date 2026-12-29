# Brief — test-runner-b3 (puerta de cierre lote 3, parte 1: gate en batch-3)

Rol: test-runner del orquestador. Solo lee/ejecuta puertas y escribe su evidencia. NO implementa código/tests, NO merge/push, NO suite completa, NO cobertura global.

## Entorno
- workdir: `/Users/dayler/dev/github/mailquery/.worktrees/batch-3` (usar `workdir` en bash; nunca prefijar `cd`).
- rama: `feature/plugins-agnosticos-y-telemetria-batch-3`; punta `92795fa`; base de lote `dc962dc` (= punta de unidad / cierre B2).
- log dir: `/tmp/mplan-plugins-agnosticos-y-telemetria` (salida larga; `one` ya acota a ≤60 líneas).
- AGENTS.md del worktree auto-cargado. Lee `REGLAS.md` (63) y este brief completos; nada más salvo rangos citados.

## Write scope (exacto)
`docs/plan/plugins-agnosticos-y-telemetria/evidencia/runner-b3-close.md` (nueva) y `work/runner-b3-handoff.md` (solo si hay bloqueo). EXCLUYE: `src/`, `scripts/`, `tests/`, documentos compartidos (MASTER-PLAN/TRAZABILIDAD/BITACORA/DECISIONES, `docs/tests`, `docs/changes`), briefs/evidencia M0X.

## Puerta (una sola llamada shell por bloque; salida acotada)
1. Grupos de test del lote (M09–M12), `tests.one` no verboso, 7 módulos juntos:
   `python3 scripts/run-test.py one tests/test_config_writer.py tests/test_config_reorg.py tests/test_config_cli_unit.py tests/test_multidriver_degradation.py tests/test_output.py tests/test_attachment_plugins.py tests/test_cli_style.py`
   Esperado: `Ran ~93 tests`, `OK`, exit 0, **0 skips** (conteos por módulo: 15+19+15+30+6+8; reportar el `Ran N` real). Esta corrida conjunta valida la interacción M10×M11×M12 (import sano de `config_cli`, degradación `search_plugins`, motor de adjuntos).
2. Verificación consolidada + diff (una llamada):
   `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base dc962dc --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check dc962dc...HEAD && git diff --stat dc962dc...HEAD`
   Esperado: `status: PASS`, `functional_status: PASS`, `clean: True`; `git status --short` vacío; `git diff --check` exit 0.

## Conocidos (no correr / no esperar)
- NO correr los legados CLI rojos BY DESIGN hasta M15b: `test_config_cli`, `test_init_wizard`, `test_mailboxes_cli`, `test_cli`, `test_attachments`, `test_remote_attachments`. NO son parte de esta puerta.
- `test_packaging.py` NO va en esta puerta de worktree: se valida completo (PKG-01.02 sin skip de metadatos editables) en el checkout principal TRAS el merge a unidad (parte 2, instrucción posterior del orquestador). Aquí no se corre.
- Sin cobertura: la acotada por módulo ya está en `evidencia/M09.md`–`M12.md` (config_writer 96.6 %, mailboxes_text 90.5 %, search_plugins 93.8 %); la global se difiere a M16/M18 (REGLAS L31). Sin suite completa (D-05; reservada a M16/M18).
- Legados sobre límite que NO crecieron en el lote (engine.py 975, plugins/api.py 876, output.py 1915, search.py 3124, cli.py): verify los tolera sin crecimiento; no es violación.

## Si rojo
Cualquier `FAIL`/`ERROR` o exit ≠ 0 (salvo skips conocidos, aquí ninguno) = puerta roja. Diagnosticar desde la salida acotada / log en rangos, registrar causa en la evidencia y hacer handoff nombrando módulo/test y cambio requerido. NO arreglar código (el runner no implementa).

## Commits y salida
- Commits en inglés, docs only, en la rama batch-3 (1 commit de evidencia). Sug: `docs(plan): record batch-3 close gate evidence`. NO merge/push.
- Escribe `evidencia/runner-b3-close.md` (comandos, `Ran N`/exit, verify status/clean, diff --stat, legados ausentes, interacción M10×M11×M12) y commitea.
- Mensaje final ≤60 líneas: estado (GREEN/RED), calls usados, `Ran N`+exit+skips, verify status/clean, resumen diff --stat, paths de evidencia/handoff. Suite completa «not run», cobertura «not run». Sin logs crudos ni archivos completos.
- Presupuesto ~100 calls. La parte 2 (packaging en checkout principal) llega tras el merge del orquestador; no la adelantar.