# M07 — Módulos base del plugin `outlook` (COM y auxiliares)

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 4 / 2. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-2`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m07`, creada desde la punta de la rama de lote.
- **Commit base:** `b3f9ee9` (punta de `feature/plugins-agnosticos-y-telemetria-batch-2`). **Línea base de suite:** Ran 2333 tests, OK (skipped=9).
- **Depende de:** M04 (`mailquery.plugins` ampliado y `BackendRegistry` agnóstico). **Usado por:** M08.
- **ACs:** AC-180 (módulos internos de `outlook` bajo `src/mailquery_plugins/outlook/` consumiendo solo `mailquery.plugins`, stdlib y `pywin32`), AC-187 (`W_STORE_EXCLUDED` y `W_BODY_NOT_LOCAL` vía `PluginContext.emit_warning` / `BodyRow.warnings`).

## Objetivo

Dividir y portar la lógica interna de `src/mailquery/backends/outlook_com.py` (892 líneas) y `src/mailquery/backends/outlook.py` (2.408 líneas) en 6 módulos cohesivos ≤ 800 líneas bajo `src/mailquery_plugins/outlook/` consumiendo exclusivamente `mailquery.plugins`, stdlib y `pywin32`.

## Alcance

- Crear bajo `src/mailquery_plugins/outlook/` (sin tocar `src/mailquery_plugins/__init__.py`, propiedad de M05 en la misma oleada; todo archivo ≤ 800 líneas, ≤ 120 caracteres, ≤ 4 niveles de anidamiento):
  - `com_proxy.py` y `com_client.py` (división de `outlook_com.py`; usan `PluginContext.abort_on_timeout()` para el watchdog COM y `PluginContext.log_event()`, sin importar `mailquery.cli` ni `mailquery.logging_setup`; mapean fallos COM a `PluginError(Reason.CLIENT_NOT_RUNNING, plugin_code="E_OUTLOOK_COM_UNAVAILABLE", ...)`, `Reason.CLIENT_UNSUPPORTED`, `Reason.BUSY`).
  - `mailboxes.py` (resolución de stores/carpetas, `AccountRow.excluded_reason`, emisión de `W_STORE_EXCLUDED` vía `PluginContext.emit_warning`, retirando `excluded_stores()` y `ExcludedStoreError`).
  - `messages.py` (consultas, `MessageRow.dedupe_key`, sin `message_class` en el contrato público).
  - `body.py` (lectura de cuerpo, `BodySource.location`, `BodyRow.body_html` + `reply_evidence`, `load_headers()`, `W_BODY_NOT_LOCAL` en `BodyRow.warnings`, sin importar `mailquery.output`).
  - `attachments.py` (metadatos y streaming de adjuntos).
- No borrar aún los archivos legados `outlook.py` / `outlook_com.py` (los borra M08 al cerrar `OutlookBackend`).

## Fuera de alcance

- `src/mailquery_plugins/__init__.py` y `apple_mail` (M05–M06).
- `src/mailquery_plugins/outlook/{__init__,backend}.py`, borrado de legados y actualización de `tests/test_outlook.py` (M08).

## Ámbito de escritura

- `src/mailquery_plugins/outlook/com_proxy.py` (nuevo)
- `src/mailquery_plugins/outlook/com_client.py` (nuevo)
- `src/mailquery_plugins/outlook/mailboxes.py` (nuevo)
- `src/mailquery_plugins/outlook/messages.py` (nuevo)
- `src/mailquery_plugins/outlook/body.py` (nuevo)
- `src/mailquery_plugins/outlook/attachments.py` (nuevo)
- `docs/plan/plugins-agnosticos-y-telemetria/M07-outlook-modulos.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M07.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M07-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M07-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-113` (líneas 79–91), `RF-116` (líneas 122–146), `RF-118` (líneas 160–179), `RNF-23` (líneas 180–191).
- `### Arquitectura y diseño de contratos` — estructura bajo `src/` (líneas 293–297).
- `AC-180`, `AC-187` (líneas 334–349).

## Puntos de entrada en código

En `3b5b5f2` (solo lectura como origen del portado):

- `src/mailquery/backends/outlook_com.py` (892 líneas), `src/mailquery/backends/outlook.py` (2.408 líneas).

## Refactors previos

- **Partición modular (D-02):** dividir `outlook_com.py` y `outlook.py` en 6 módulos cohesivos ≤ 800 líneas bajo `src/mailquery_plugins/outlook/`.

## Decisiones aplicables

- **D-02, D-04:** partición modular de `outlook` en 2 milestones (M07 auxiliares, M08 backend + tests).

## Fases

**Tabla: Fases de M07**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Crear `com_proxy.py` y `com_client.py` usando `PluginContext.abort_on_timeout` / `log_event` | ✅ |
| 2 | Crear `mailboxes.py`, `messages.py`, `body.py` y `attachments.py` solo sobre `mailquery.plugins` | ✅ |
| 3 | Comprobación de compilación/imports, límites de código y evidencia | ✅ |

## Pruebas

- Verificar compilación e importación limpia de los 6 módulos nuevos (`python3 -m py_compile src/mailquery_plugins/outlook/*.py`); las pruebas funcionales completas sobre dobles COM se ejecutan en M08 al conectar `OutlookBackend`.

## Documentación

Ninguna (M16 actualiza documentos consumidores).

## Actualizaciones de especificación

Proponer en `work/M07-proposals.md`: avance parcial de `RC-11`, `RC-12`, `RC-30`.

## Puertas

- `python3 -m py_compile src/mailquery_plugins/outlook/com_proxy.py src/mailquery_plugins/outlook/com_client.py src/mailquery_plugins/outlook/mailboxes.py src/mailquery_plugins/outlook/messages.py src/mailquery_plugins/outlook/body.py src/mailquery_plugins/outlook/attachments.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-2 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de que los 6 archivos son ≤ 800 líneas y tienen cero imports de `mailquery` fuera de `mailquery.plugins`.

## Definición de Hecho

- Los 6 módulos base de `outlook` creados bajo `src/mailquery_plugins/outlook/`, todos ≤ 800 líneas y sin imports internos de `mailquery`.
- Verificación de cierre y compilación en verde.

## Registro de progreso

**Tabla: Registro de progreso de M07**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1 | `com_proxy.py` y `com_client.py` creados; proxy COM, watchdog vía `context.abort_on_timeout` y helpers de detección/registro/WMI portados |
| 2026-12-28 | 2 | `mailboxes.py`, `messages.py`, `body.py` y `attachments.py` creados solo sobre `mailquery.plugins` |
| 2026-12-28 | 3 | `py_compile` e imports limpios; 6 módulos ≤ 800 líneas (778/289/728/764/320/470); puerta verde y evidencia escrita |
