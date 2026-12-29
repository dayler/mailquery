# M15d — Migración de tests legados de adjuntos y warnings

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 10 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m15d`, creada desde la punta de la rama de lote.
- **Commit base:** `9935d6e` (punta de `batch-4` tras M14b + nota BITACORA). **Línea base de suite:** los 3 módulos legados con imports retirados (`test_remote_attachments.py`, `test_warnings_search.py`, `test_warnings_integration.py`) están rojos en la base por R-01; `test_attachments.py` ya está verde (0 símbolos retirados). El implementador captura la línea base exacta (fallos/skips) ejecutando la puerta ANTES de editar y la registra en `evidencia/M15d.md`.
- **Depende de:** M13 (`cli.py` unificado y shims eliminados). **Usado por:** M16.
- **ACs:** AC-186, AC-188 (migración mecánica de tests legados de adjuntos y warnings).

## Objetivo

Migrar de forma exclusivamente mecánica (0 cambios en `src/`) los 4 módulos legados `test_attachments.py`, `test_remote_attachments.py`, `test_warnings_search.py` y `test_warnings_integration.py` al contrato agnóstico (`BackendRegistry`, sobre plano de errores, `source.location`, `W_*` extensible), sin hacer crecer `test_attachments.py`.

## Alcance

- Actualizar (0 cambios en `src/`):
  - `tests/test_attachments.py` (sin crecer sobre 2.130 líneas).
  - `tests/test_remote_attachments.py`.
  - `tests/test_warnings_search.py`.
  - `tests/test_warnings_integration.py`.

## Fuera de alcance

- `src/*` (0 cambios) y el resto de slices de oleada 10 (M14a, M14b, M15a–M15c, M15e).

## Ámbito de escritura

- `tests/test_attachments.py` (sin crecer)
- `tests/test_remote_attachments.py`
- `tests/test_warnings_search.py`
- `tests/test_warnings_integration.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M15d-legacy-tests-attachments-warnings.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15d.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15d-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15d-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` (461 líneas, sin cambios):

- Contrato agnóstico: `RF-112` (L65–91), `RF-114` (L92–121), `RF-116` (L122–146), `RF-117` (L147–159), `RF-118` (L160–178).
- `### Elementos que se eliminan` (L314–324) y `### Riesgos` (L325–328).
- AC: AC-186 (L346), AC-188 (L350); bloque AC L332–355.

## Puntos de entrada en código

Medidos en `9935d6e` (puntos de símbolo retirado por archivo; localizar con grep acotado y leer solo los rangos ≤200 pertinentes, NO los archivos enteros):

- `test_attachments.py` (2130): 0 imports/símbolos retirados (ya agnóstico; 81 tests OK en la base) — sin cambios, sin crecer.
- `test_remote_attachments.py` (988): `mail_root=`×1, `accounts_db=`×1, `["error"]["code"]`×2, `backend=`×1, imports×2.
- `test_warnings_search.py` (560): `get_backend`×2, `["error"]["code"]`×1, imports×1.
- `test_warnings_integration.py` (763): `excluded_stores`×3, imports×1.
- `_platform_override` y `emlx_path`: 0 ocurrencias. Warnings de clientes → `W_*` extensible (`W_STORE_EXCLUDED` etc.); `source.location` donde aplique.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03, D-05:** migración mecánica (0 archivos en `src/`, 4 archivos de test); sin crecer `test_attachments.py` (≤2130, legacy preexistente por encima del máximo aprobado 2100: NO crecer ni añadir violaciones); los otros 3 ≤1050.
- **NO-ENMASCARAR (lección M14b):** si un test migrado falla por un bug preexistente de `apple_mail` (afinidad SQLite, `parse_native_id` str-only `runtime.py:591` vs `base.py:277` int|str, `recipients()` uid str vs int), NO debilitar aserciones ni añadir `skipIf` sobre la ruta del bug: registrar known-failure en `evidencia/M15d.md` + proponer fix en `work/M15d-proposals.md` enrutado a M16 (D-05). Skips de plataforma/config preexistentes se conservan y registran.
- **IDs:** M15d no propone IDs nuevos (migración mecánica). Comentarios en `tests/` pueden citar RF/AC del PRD + UT/TC del catálogo, NUNCA milestones ni IDs de plan.
- **Eficiencia:** localizar símbolos con grep acotado (números de línea), leer solo rangos ≤200 pertinentes, editar agrupado con `apply_patch`. NO leer archivos grandes enteros (`test_attachments.py` 2130 l.). Presupuesto ~100 calls; handoff limpio con evidencia al acercarse.

## Fases

**Tabla: Fases de M15d**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Migrar `test_attachments.py` (sin crecer) y `test_remote_attachments.py` | ✅ |
| 2 | Migrar `test_warnings_search.py` y `test_warnings_integration.py` | ✅ |
| 3 | Ejecutar los 4 módulos con `tests.one`, verificar límites y escribir evidencia | ✅ |

## Pruebas

- Comando: `python3 scripts/run-test.py one tests/test_attachments.py tests/test_remote_attachments.py tests/test_warnings_search.py tests/test_warnings_integration.py`

## Documentación

Ninguna.

## Actualizaciones de especificación

Ninguna (propuestas solo si algún test cambia de marca en `docs/tests/`).

## Puertas

- `python3 scripts/run-test.py one tests/test_attachments.py tests/test_remote_attachments.py tests/test_warnings_search.py tests/test_warnings_integration.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero cambios en `src/` y cero crecimiento de `test_attachments.py`.

## Definición de Hecho

- Los 4 módulos de test pasan en verde, O los fallos restantes son bugs preexistentes de `apple_mail` registrados como conocidos y enrutados a M16 (sin enmascarar), sin violar límites de `AGENTS.md`.
- Evidencia comprometida en la rama del milestone.

## Registro de progreso

**Tabla: Registro de progreso de M15d**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–3 | 4 módulos migrados; conocido `UT-RMT-05.05` (timeout pierde `hint`/`detail`) enrutado a M16 y cerrado en `919ec70`. |
