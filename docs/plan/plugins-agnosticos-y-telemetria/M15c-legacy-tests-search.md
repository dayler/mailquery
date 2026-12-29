# M15c — Migración de tests legados de búsqueda, `group_count` y multidriver

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 10 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m15c`, creada desde la punta de la rama de lote.
- **Commit base:** `9935d6e` (punta de `batch-4` tras M14b + nota BITACORA). **Línea base de suite:** los 8 módulos legados están rojos en la base por imports/símbolos retirados (R-01); el implementador captura la línea base exacta (fallos/skips) ejecutando la puerta ANTES de editar y la registra en `evidencia/M15c.md`.
- **Depende de:** M13 (`cli.py` unificado y shims eliminados). **Usado por:** M16.
- **ACs:** AC-185, AC-186, AC-188 (migración mecánica de tests legados de búsqueda, cursors, agrupación y multidriver).

## Objetivo

Migrar de forma exclusivamente mecánica (0 cambios en `src/`) los 8 módulos legados `test_search.py`, `test_group_count.py`, `test_multidriver.py`, `test_search_matches.py`, `test_show_native_id.py`, `test_search_cursor.py`, `test_search_limits.py` y `test_search_text_any.py` al contrato agnóstico (`BackendRegistry`, `cursors`, `source.location`, sobre plano de errores, `<driver>:` obligatorio), sin hacer crecer los archivos legados > 1.050 líneas.

## Alcance

- Actualizar (0 cambios en `src/`):
  - `tests/test_search.py` (sin crecer sobre 3.876 líneas).
  - `tests/test_group_count.py` (sin crecer sobre 1.830 líneas).
  - `tests/test_multidriver.py` (sin crecer sobre 1.596 líneas).
  - `tests/test_search_matches.py`, `tests/test_show_native_id.py`, `tests/test_search_cursor.py`, `tests/test_search_limits.py`, `tests/test_search_text_any.py`.

## Fuera de alcance

- `src/*` (0 cambios) y el resto de slices de oleada 10 (M14a, M14b, M15a, M15b, M15d, M15e).

## Ámbito de escritura

- `tests/test_search.py` (sin crecer)
- `tests/test_group_count.py` (sin crecer)
- `tests/test_multidriver.py` (sin crecer)
- `tests/test_search_matches.py`
- `tests/test_show_native_id.py`
- `tests/test_search_cursor.py`
- `tests/test_search_limits.py`
- `tests/test_search_text_any.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M15c-legacy-tests-search.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M15c.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15c-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M15c-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` (461 líneas, sin cambios):

- Contrato agnóstico: `RF-112` (L65–91), `RF-114` (L92–121), `RF-116` (L122–146), `RF-117` (L147–159), `RF-118` (L160–178).
- `### Elementos que se eliminan` (L314–324) y `### Riesgos` (L325–328).
- AC: AC-185 (L344), AC-186 (L346), AC-188 (L350); bloque AC L332–355.

## Puntos de entrada en código

Medidos en `9935d6e` (puntos de símbolo retirado por archivo; localizar con grep acotado y leer solo los rangos ≤200 pertinentes, NO los archivos enteros):

- `test_search.py` (3876): `mail_root=`×7, `accounts_db=`×1, `get_backend`×2, `excluded_stores`×2, `emlx_path`×5, `["error"]["code"]`×5, `backend=`×2, imports×8.
- `test_group_count.py` (1830): `mail_root=`×1, `accounts_db=`×1, `get_backend`×2, `["error"]["code"]`×6, `backend=`×2, imports×3.
- `test_multidriver.py` (1596): `mail_root=`×3, `accounts_db=`×1, `get_backend`×1, `excluded_stores`×4, `["error"]["code"]`×7, `backend=`×10, imports×4.
- `test_search_matches.py` (755): `mail_root=`×2, `accounts_db=`×1, `get_backend`×2, `["error"]["code"]`×1, imports×4.
- `test_show_native_id.py` (306): `mail_root=`×3, `accounts_db=`×3, `["error"]["code"]`×3, imports×1.
- `test_search_cursor.py` (581): `["error"]["code"]`×6.
- `test_search_limits.py` (266): `["error"]["code"]`×3.
- `test_search_text_any.py` (487): `mail_root=`×1, `get_backend`×2, imports×4.
- `_platform_override`: 0 ocurrencias. `cursor` en `new` → `cursors` agnóstico; `[scope]` sin prefijo → `<driver>:` obligatorio; `source.location` donde aplique.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03, D-04, D-05:** migración mecánica (0 archivos en `src/`, 8 archivos de test del área de búsqueda); sin crecer `test_search.py` (≤3876), `test_group_count.py` (≤1830) ni `test_multidriver.py` (≤1596); los otros 5 ≤1050.
- **NO-ENMASCARAR (lección M14b):** si un test migrado falla por un bug preexistente de `apple_mail` (afinidad SQLite, `parse_native_id` str-only `runtime.py:591` vs `base.py:277` int|str, `recipients()` uid str vs int), NO debilitar aserciones ni añadir `skipIf` sobre la ruta del bug: registrar known-failure en `evidencia/M15c.md` + proponer fix en `work/M15c-proposals.md` enrutado a M16 (D-05). Skips de plataforma/config preexistentes se conservan y registran.
- **IDs:** M15c no propone IDs nuevos (migración mecánica). Comentarios en `tests/` pueden citar RF/AC del PRD + UT/TC del catálogo, NUNCA milestones ni IDs de plan.
- **Eficiencia:** localizar símbolos con grep acotado (números de línea), leer solo rangos ≤200 pertinentes, editar agrupado con `apply_patch` (varios hunks por llamada). NO leer archivos grandes enteros (`test_search.py` 3876 l.). Presupuesto ~100 calls; handoff limpio con evidencia al acercarse.

## Fases

**Tabla: Fases de M15c**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Migrar `test_search.py`, `test_group_count.py` y `test_multidriver.py` sin crecer | ✅ |
| 2 | Migrar `test_search_matches.py`, `test_show_native_id.py`, `test_search_cursor.py`, `test_search_limits.py` y `test_search_text_any.py` | ✅ |
| 3 | Ejecutar los 8 módulos con `tests.one`, verificar límites y escribir evidencia | ✅ |

## Pruebas

- Comando: `python3 scripts/run-test.py one tests/test_search.py tests/test_group_count.py tests/test_multidriver.py tests/test_search_matches.py tests/test_show_native_id.py tests/test_search_cursor.py tests/test_search_limits.py tests/test_search_text_any.py`

## Documentación

Ninguna.

## Actualizaciones de especificación

Ninguna (propuestas solo si algún test cambia de marca en `docs/tests/`).

## Puertas

- `python3 scripts/run-test.py one tests/test_search.py tests/test_group_count.py tests/test_multidriver.py tests/test_search_matches.py tests/test_show_native_id.py tests/test_search_cursor.py tests/test_search_limits.py tests/test_search_text_any.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero cambios en `src/` y cero crecimiento de `test_search.py`, `test_group_count.py` y `test_multidriver.py`.

## Definición de Hecho

- Los 8 módulos de test pasan en verde, O los fallos restantes son bugs preexistentes de `apple_mail` registrados como conocidos y enrutados a M16 (sin enmascarar), sin violar límites de `AGENTS.md`.
- Evidencia comprometida en la rama del milestone.

## Registro de progreso

**Tabla: Registro de progreso de M15c**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–3 | 8 módulos migrados sin crecer; conocido `UT-SR-11.01` (`recipients` uid `str`/`int`) y bugs `apple_mail` enrutados a M16 y cerrados en `919ec70`. |
