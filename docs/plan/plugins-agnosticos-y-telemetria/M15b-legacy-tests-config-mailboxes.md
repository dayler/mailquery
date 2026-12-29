# M15b — Migración de tests legados de configuración, `init`, `mailboxes` y campos

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 10 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m15b`, creada desde la punta de la rama de lote.
- **Commit base:** `9935d6e` (punta de `batch-4` tras M14b + nota BITACORA). **Línea base de suite:** los 6 módulos legados están rojos en la base por imports/símbolos retirados (R-01); el implementador captura la línea base exacta (fallos/skips) ejecutando la puerta ANTES de editar y la registra en `evidencia/M15b.md`.
- **Depende de:** M13 (`cli.py` unificado y shims eliminados). **Usado por:** M16.
- **ACs:** AC-185, AC-186, AC-188 (migración mecánica de tests legados de configuración, `init`, `mailboxes` y `fields`).

## Objetivo

Migrar de forma exclusivamente mecánica (0 cambios en `src/`) los 6 módulos legados `test_config.py`, `test_config_cli.py`, `test_mailboxes_cli.py`, `test_init_wizard.py`, `test_fields.py` y `test_mailboxes.py` al contrato agnóstico (`<driver>:` obligatorio, `BackendRegistry`, sobre plano de errores, `source.location`, sin `excluded_stores`), sin hacer crecer los archivos legados > 1.050 líneas.

## Alcance

- Actualizar (0 cambios en `src/`):
  - `tests/test_config.py` (sin crecer sobre 1.699 líneas).
  - `tests/test_config_cli.py`, `tests/test_mailboxes_cli.py`, `tests/test_init_wizard.py`.
  - `tests/test_fields.py` (sin crecer sobre 1.483 líneas).
  - `tests/test_mailboxes.py`.

## Fuera de alcance

- `src/*` (0 cambios) y el resto de slices de oleada 10 (M14a, M14b, M15a, M15c–M15e).

## Ámbito de escritura

- `tests/test_config.py` (sin crecer)
- `tests/test_config_cli.py`
- `tests/test_mailboxes_cli.py`
- `tests/test_init_wizard.py`
- `tests/test_fields.py` (sin crecer)
- `tests/test_mailboxes.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M15b-legacy-tests-config-mailboxes.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15b.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15b-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15b-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` (461 líneas, sin cambios):

- Contrato agnóstico: `RF-112` (L65–91), `RF-114` (L92–121), `RF-116` (L122–146), `RF-117` (L147–159), `RF-118` (L160–178).
- `### Elementos que se eliminan` (L314–324) y `### Riesgos` (L325–328).
- AC: AC-185 (L344), AC-186 (L346), AC-188 (L350); bloque AC L332–355.

## Puntos de entrada en código

Medidos en `9935d6e` (puntos de símbolo retirado por archivo; localizar con grep acotado y leer solo los rangos ≤200 pertinentes, NO los archivos enteros):

- `test_config.py` (1699): `mail_root=`×4, `accounts_db=`×2, `excluded_stores`×3, `["error"]["code"]`×2, imports viejos×6.
- `test_config_cli.py` (435): `mail_root=`×1, `accounts_db=`×1, `["error"]["code"]`×1, `backend=`×2.
- `test_mailboxes_cli.py` (230): `mail_root=`×1, `accounts_db=`×1, `excluded_stores`×2, `["error"]["code"]`×1.
- `test_init_wizard.py` (724): `mail_root=`×2, `accounts_db=`×2, `excluded_stores`×1, `backend=`×11, imports×1.
- `test_fields.py` (1483): `mail_root=`×2, `accounts_db=`×1, `get_backend`×3, `["error"]["code"]`×3, imports×7.
- `test_mailboxes.py` (586): `mail_root=`×2, `accounts_db=`×1, `get_backend`×2, `excluded_stores`×2, `["error"]["code"]`×2, `backend=`×2, imports×5.
- `_platform_override` y `emlx_path`: 0 ocurrencias (retirar si emergen). Bloques `[scope."<cuenta>"]` sin prefijo → `<driver>:` obligatorio; `source.location` donde aplique.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03, D-04, D-05:** migración mecánica (0 archivos en `src/`, 6 archivos de test); sin crecer `test_config.py` (≤1699) ni `test_fields.py` (≤1483); los otros 4 ≤1050.
- **NO-ENMASCARAR (lección M14b):** si un test migrado falla por un bug preexistente de `apple_mail` (afinidad SQLite, `parse_native_id` str-only `runtime.py:591` vs `base.py:277` int|str, `recipients()` uid str vs int), NO debilitar aserciones ni añadir `skipIf` sobre la ruta del bug: registrar known-failure en `evidencia/M15b.md` + proponer fix en `work/M15b-proposals.md` enrutado a M16 (D-05). Skips de plataforma/config preexistentes se conservan y registran.
- **IDs:** M15b no propone IDs nuevos (migración mecánica). Comentarios en `tests/` pueden citar RF/AC del PRD + UT/TC del catálogo, NUNCA milestones ni IDs de plan.
- **Eficiencia:** localizar símbolos con grep acotado (números de línea), leer solo rangos ≤200 pertinentes, editar agrupado con `apply_patch` (varios hunks por llamada). NO leer archivos grandes enteros. Presupuesto ~100 calls; handoff limpio con evidencia al acercarse.

## Fases

**Tabla: Fases de M15b**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Migrar `test_config.py`, `test_config_cli.py` y `test_init_wizard.py` | ✅ |
| 2 | Migrar `test_mailboxes_cli.py`, `test_mailboxes.py` y `test_fields.py` | ✅ |
| 3 | Ejecutar los 6 módulos con `tests.one`, verificar límites y escribir evidencia | ✅ |

## Pruebas

- Comando: `python3 scripts/run-test.py one tests/test_config.py tests/test_config_cli.py tests/test_mailboxes_cli.py tests/test_init_wizard.py tests/test_fields.py tests/test_mailboxes.py`

## Documentación

Ninguna.

## Actualizaciones de especificación

Ninguna (propuestas solo si algún test cambia de marca en `docs/tests/`).

## Puertas

- `python3 scripts/run-test.py one tests/test_config.py tests/test_config_cli.py tests/test_mailboxes_cli.py tests/test_init_wizard.py tests/test_fields.py tests/test_mailboxes.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero cambios en `src/` y cero crecimiento de `test_config.py` y `test_fields.py`.

## Definición de Hecho

- Los 6 módulos de test pasan en verde, O los fallos restantes son bugs preexistentes de `apple_mail` registrados como conocidos y enrutados a M16 (sin enmascarar), sin violar límites de `AGENTS.md`.
- Evidencia comprometida en la rama del milestone.

## Registro de progreso

**Tabla: Registro de progreso de M15b**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–3 | 6 módulos en verde (226 tests, `4fdba01`); `verify-milestone` PASS; evidencia y handoff comprometidos. Parada del owner; pendiente reconciliar catálogo (`work/M15b-proposals.md`). |
