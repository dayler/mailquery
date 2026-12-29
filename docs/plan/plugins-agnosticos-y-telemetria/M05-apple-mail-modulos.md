# M05 — Módulos base del plugin `apple_mail` (`store`, `emlx`, `accounts`)

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 4 / 2. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-2`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m05`, creada desde la punta de la rama de lote.
- **Commit base:** `b3f9ee9`. **Línea base de suite:** Ran 2333 tests, OK (skipped=9).
- **Depende de:** M04 (`mailquery.plugins` ampliado y `BackendRegistry` agnóstico). **Usado por:** M06.
- **ACs:** AC-180 (módulos internos de `apple_mail` bajo `src/mailquery_plugins/apple_mail/` consumiendo solo `mailquery.plugins` + stdlib), AC-187 (warnings `W_EMLX_*` por `BodyRow.warnings`).

## Objetivo

Crear el paquete `src/mailquery_plugins/` y portar `store.py` (855 líneas), `emlx.py` (958 líneas) y `accounts.py` (353 líneas) como módulos limpios ≤ 800 líneas bajo `src/mailquery_plugins/apple_mail/` sin ningún import interno de `mailquery`, actualizando `test_store.py`, `test_emlx.py` y `test_accounts.py`.

## Alcance

- Crear `src/mailquery_plugins/__init__.py` (vacío o docstring neutro).
- Crear bajo `src/mailquery_plugins/apple_mail/` (todo archivo ≤ 800 líneas, ≤ 120 caracteres, ≤ 4 niveles de anidamiento, solo `mailquery.plugins` + stdlib):
  - `store.py` y `store_query.py` (división de `src/mailquery/store.py`; mapea fallos de store/schema/permisos/busy a `PluginError(Reason.*, plugin_code=...)`).
  - `emlx.py` y `emlx_parse.py` (división de `src/mailquery/emlx.py`; devuelve `body_html` unido y `reply_evidence` sin importar `mailquery.output`, emite `W_EMLX_*` en `warnings` y `BodySource.location`).
  - `accounts.py` (portado de `src/mailquery/accounts.py`; sin `store_index`/`labelled` en `AccountRow`, reporta ausencia de etiquetas para `W_ACCOUNT_LABELS_UNAVAILABLE`).
- Actualizar `tests/test_store.py`, `tests/test_emlx.py` y `tests/test_accounts.py` para importar desde `mailquery_plugins.apple_mail.*`.
- No borrar aún los archivos legados de `src/mailquery/` (los borra M06 al cerrar `AppleMailBackend`).

## Fuera de alcance

- `src/mailquery_plugins/apple_mail/backend.py`, `__init__.py` y borrado de archivos legados (M06).
- Plugin `outlook` (M07, corre en paralelo en oleada 4).

## Ámbito de escritura

- `src/mailquery_plugins/__init__.py` (nuevo)
- `src/mailquery_plugins/apple_mail/store.py` (nuevo)
- `src/mailquery_plugins/apple_mail/store_query.py` (nuevo)
- `src/mailquery_plugins/apple_mail/emlx.py` (nuevo)
- `src/mailquery_plugins/apple_mail/emlx_parse.py` (nuevo)
- `src/mailquery_plugins/apple_mail/accounts.py` (nuevo)
- `tests/test_store.py`
- `tests/test_emlx.py`
- `tests/test_accounts.py`
- `docs/plan/plugins-agnosticos-y-telemetria/M05-apple-mail-modulos.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M05.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M05-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M05-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-113` (líneas 79–91), `RF-118` (líneas 160–179), `RNF-23` (líneas 180–191).
- `### Arquitectura y diseño de contratos` — estructura bajo `src/` (líneas 293–297).
- `AC-180`, `AC-187` (líneas 334–349).

## Puntos de entrada en código

En `3b5b5f2` (solo lectura como origen del portado):

- `src/mailquery/store.py` (855 líneas), `src/mailquery/emlx.py` (958 líneas), `src/mailquery/accounts.py` (353 líneas).

## Refactors previos

- **Partición modular (D-02):** dividir `store.py` en `store.py` + `store_query.py` y `emlx.py` en `emlx.py` + `emlx_parse.py` para cumplir ≤ 800 líneas por archivo nuevo.

## Decisiones aplicables

- **D-02, D-04, D-05:** partición modular de los módulos base de `apple_mail`; cobertura acotada `-- <tests>`.

## Fases

**Tabla: Fases de M05**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Crear `mailquery_plugins/__init__.py` y `apple_mail/{store,store_query}.py` | ✅ |
| 2 | Crear `apple_mail/{emlx,emlx_parse,accounts}.py` sin imports internos de `mailquery` | ✅ |
| 3 | Actualizar `test_store.py`, `test_emlx.py`, `test_accounts.py`, evidencia y cierre | ✅ |

## Pruebas

- Actualizar y ejecutar `tests/test_store.py`, `tests/test_emlx.py`, `tests/test_accounts.py` contra `mailquery_plugins.apple_mail.*`.
- Comando: `python3 scripts/run-test.py one tests/test_store.py tests/test_emlx.py tests/test_accounts.py`

## Documentación

Ninguna (M16 actualiza documentos consumidores).

## Actualizaciones de especificación

Proponer en `work/M05-proposals.md`: avance parcial de `RC-11`, `RC-12`, `RC-25`.

## Puertas

- `python3 scripts/run-test.py one tests/test_store.py tests/test_emlx.py tests/test_accounts.py`
- *(La cobertura sobre `src/mailquery_plugins/` se mide desde M09 tras añadir `src/mailquery_plugins` a `[tool.coverage.run].source` en `pyproject.toml`.)*
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-2 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de cero imports de `mailquery` fuera de `mailquery.plugins` y que todos los archivos nuevos son ≤ 800 líneas.

## Definición de Hecho

- Módulos base de `apple_mail` creados bajo `src/mailquery_plugins/apple_mail/` cumpliendo RF-113 y RNF-23.
- `test_store.py`, `test_emlx.py` y `test_accounts.py` en verde y verificación de cierre en verde.

## Registro de progreso

**Tabla: Registro de progreso de M05**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–3 | Módulos base de `apple_mail` creados en `src/mailquery_plugins/apple_mail/` (`store`, `store_query`, `emlx`, `emlx_parse`, `accounts`; todos ≤800 líneas, solo `mailquery.plugins` + stdlib); `test_store.py`, `test_emlx.py` y `test_accounts.py` migrados (121 tests OK); cobertura acotada 87.4 %; `verify-milestone.py` PASS en `a32a974`; evidencia, propuestas y handoff en commit posterior. |
