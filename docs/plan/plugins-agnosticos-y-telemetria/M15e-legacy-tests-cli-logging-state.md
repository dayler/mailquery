# M15e — Migración de tests legados de CLI, `logging` y `state`

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 10 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m15e`, creada desde la punta de la rama de lote.
- **Commit base:** `9935d6e` (punta de `batch-4` tras M14b + nota BITACORA). **Línea base de suite:** los 3 módulos legados están rojos en la base por imports/símbolos retirados (R-01) y por `UT-LOG-03.02` que aún exige `backend=`; el implementador captura la línea base exacta (fallos/skips) ejecutando la puerta ANTES de editar y la registra en `evidencia/M15e.md`.
- **Depende de:** M13 (`cli.py` unificado, `event=start` sin `backend=` y shims eliminados). **Usado por:** M16.
- **ACs:** AC-179 (`UT-LOG-03`: `event=start` sin `backend=`), AC-185 (`state.json` `schema: 3` y `<driver>:` obligatorio), AC-186 (sobre plano de errores en `test_cli.py`), AC-188 (`--version`, `source.location`, sin `excluded_stores`).

## Objetivo

Migrar de forma exclusivamente mecánica (0 cambios en `src/`) los 3 módulos legados `test_cli.py`, `test_logging.py` y `test_state.py` al contrato agnóstico post-M13 —añadiendo la aserción `UT-LOG-03` de `event=start` sin `backend=` en `tests/test_logging.py`— sin hacer crecer `test_cli.py` ni `test_state.py`.

## Alcance

- Actualizar (0 cambios en `src/`):
  - `tests/test_cli.py` (sin crecer sobre 4.536 líneas): migrar llamadas a `cli.main` (`mail_root`/`accounts_db`/`_platform_override` → `BackendRegistry`), sobre plano de errores (`code`/`errors`), `--version` sin `backend` y `<driver>:` obligatorio.
  - `tests/test_logging.py` (≤ 1.050 líneas): actualizar imports post-extracción y añadir/actualizar la aserción `UT-LOG-03` verificando que `event=start` omite `backend=`.
  - `tests/test_state.py` (sin crecer sobre 1.176 líneas): actualizar imports post-extracción y aserciones al contrato `schema: 3`.

## Fuera de alcance

- `src/*` (0 cambios) y el resto de slices de oleada 10 (M14a, M14b, M15a–M15d).

## Ámbito de escritura

- `tests/test_cli.py` (sin crecer)
- `tests/test_logging.py`
- `tests/test_state.py` (sin crecer)
- `tests/fixtures/cli_harness.py` (nuevo)
- `docs/plan/plugins-agnosticos-y-telemetria/M15e-legacy-tests-cli-logging-state.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15e.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15e-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15e-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` (461 líneas, sin cambios):

- Contrato agnóstico: `RF-112` (L65–91), `RF-114` (L92–121), `RF-116` (L122–146), `RF-117` (L147–159), `RF-118` (L160–178).
- `### Elementos que se eliminan` (L314–324) y `### Riesgos` (L325–328).
- AC: AC-179 (L332–334), AC-185 (L344), AC-186 (L346), AC-188 (L350); bloque AC L332–355.

## Puntos de entrada en código

Medidos en `9935d6e` (puntos de símbolo retirado por archivo; localizar con grep acotado y leer solo los rangos ≤200 pertinentes, NO los archivos enteros):

- `test_cli.py` (4536, PESADO ~77 puntos): `mail_root=`×12, `accounts_db=`×11, `get_backend`×9, `emlx_path`×1, `["error"]["code"]`×23, `backend=`×15, imports×6. Migrar `cli.main` a `BackendRegistry`, sobre plano (`code`/`errors`), `--version` sin `backend`, `<driver>:` obligatorio.
- `test_logging.py` (919): `mail_root=`×12, `accounts_db=`×3, `backend=`×4, imports×3. `UT-LOG-03.02` en `test_logging.py:153–167` (`test_ut_log_03_02_start_line_names_command_and_backend`) hoy exige `backend=` → actualizar a `event=start` SIN `backend=` (AC-179). El catálogo `docs/tests/log-output.md:31` aún describe `.02` con `backend=apple_mail`: PROPONER el sync en `work/M15e-proposals.md` (docs/tests solo lo edita orquestador/scribe).
- `test_state.py` (1176): `mail_root=`×1, imports×4; aserciones al contrato `schema: 3` y `<driver>:` obligatorio.
- `_platform_override`: 0 ocurrencias (retirar si emerge).

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03, D-05:** migración mecánica (0 archivos en `src/`, 3 archivos de test); sin crecer `test_cli.py` (≤4536) ni `test_state.py` (≤1176); `test_logging.py` ≤1050 (919 actual).
- **NO-ENMASCARAR (lección M14b):** si un test migrado falla por un bug preexistente de `apple_mail` (afinidad SQLite, `parse_native_id` str-only `runtime.py:591` vs `base.py:277` int|str, `recipients()` uid str vs int), NO debilitar aserciones ni añadir `skipIf` sobre la ruta del bug: registrar known-failure en `evidencia/M15e.md` + proponer fix en `work/M15e-proposals.md` enrutado a M16 (D-05). Skips de plataforma/config preexistentes se conservan y registran.
- **IDs:** M15e actualiza `UT-LOG-03.02` (no propone grupo nuevo); siguiente libre UT-LOG-07. Comentarios en `tests/` pueden citar RF/AC del PRD + UT/TC del catálogo, NUNCA milestones ni IDs de plan.
- **Eficiencia:** localizar símbolos con grep acotado (números de línea), leer solo rangos ≤200 pertinentes, editar agrupado con `apply_patch` (varios hunks por llamada). NO leer `test_cli.py` (4536 l.) entero. Presupuesto ~100 calls; handoff limpio con evidencia al acercarse (test_cli.py es el grueso; si se agota, handoff con lo migrado + pendiente).

## Fases

**Tabla: Fases de M15e**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Migrar `test_logging.py` (`UT-LOG-03` sin `backend=`) y `test_state.py` (sin crecer) — 949/965 líneas, 93 tests OK | ✅ |
| 2 | M15e-2: `test_cli.py` DispatchTests/BackendInjectionTests contra `BackendRegistry`, retirar duplicado + nuevo `tests/fixtures/cli_harness.py`; receta de 10 puntos en `work/M15e-handoff.md` | ✅ |
| 3 | Ejecutar los 3 módulos con `tests.one`, verificar límites y escribir evidencia | ✅ |

## Pruebas

- `UT-LOG-03` en `tests/test_logging.py`: verificar que `event=start` omite `backend=` (AC-179).
- Comando: `python3 scripts/run-test.py one tests/test_cli.py tests/test_logging.py tests/test_state.py`

## Documentación

Ninguna.

## Actualizaciones de especificación

Ninguna (propuestas solo si algún test cambia de marca en `docs/tests/`).

## Puertas

- `python3 scripts/run-test.py one tests/test_cli.py tests/test_logging.py tests/test_state.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero cambios en `src/`, `UT-LOG-03` en verde y cero crecimiento de `test_cli.py` y `test_state.py`.

## Definición de Hecho

- Los 3 módulos de test (`test_cli.py`, `test_logging.py`, `test_state.py`) pasan en verde, O los fallos restantes son bugs preexistentes de `apple_mail` registrados como conocidos y enrutados a M16 (sin enmascarar), sin violar límites de `AGENTS.md`.
- `UT-LOG-03` verifica `event=start` sin `backend=`.
- Evidencia comprometida en la rama del milestone.

## Registro de progreso

**Tabla: Registro de progreso de M15e**

| Fecha | Fase | Nota |
|---|---|---|
