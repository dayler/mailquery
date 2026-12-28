# M12 — Motor de adjuntos (`attachments/engine.py`) y tests de plugins de adjuntos

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (contribuye sin completarla sola).
- **Oleada / lote:** 8 / 3. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-3`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m12`, creada desde la punta de la rama de lote.
- **Commit base:** `660d105` (punta batch-3 con el brief M12; contenido de código `04e33dc`). **Línea base de suite:** no ejecutada en el arranque; R-01 (import de `mailquery.cli`) documentado en el brief.
- **Depende de:** M11 (`search_plugins.py`, `search.py`, `output.py`). **Usado por:** M13.
- **ACs:** AC-181 (paridad de adjuntos en plugins), AC-183 (fallo directo en `attachment` con `errors[]`), AC-188 (`source.location` y contrato actualizado en tests de búsqueda/adjuntos).

## Objetivo

Alinear `src/mailquery/attachments/engine.py` con el protocolo agnóstico (`check_compatibility()`, `uid` siempre prefijado, fallo directo con `errors[]`, sin referencias a clientes) y añadir el módulo de pruebas unitarias `tests/test_attachment_plugins.py` (`UT-RMT-06`).

## Alcance

- Actualizar `src/mailquery/attachments/engine.py` (sin crecer sobre 975 líneas):
  - Retirar aceptación de `uid` legado sin prefijo y referencias a clientes/backend nativo.
  - Alinear validación de driver con `BackendRegistry` (`check_compatibility()`) y fallo directo propagando `plugin_code` en `errors[]`.
- Crear `tests/test_attachment_plugins.py` (≤ 1.050 líneas, `UT-RMT-06`) probando directamente el motor de adjuntos sin `cli.main` (los tests CLI legados de adjuntos y búsqueda se migran en M15c–M15d).

## Fuera de alcance

- `cli.py`, `cli_doctor.py`, `cli_help.py`, `mcp_server.py` (M13–M14a).

## Ámbito de escritura

- `src/mailquery/attachments/engine.py` (sin crecer)
- `tests/test_attachment_plugins.py` (nuevo, ≤ 1.050 líneas)
- `docs/plan/plugins-agnosticos-y-telemetria/M12-attachments-search-tests.md`
- `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M12.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M12-handoff.md`
- `docs/plan/plugins-agnosticos-y-telemetria/work/M12-proposals.md`

## Especificación

Rangos de `docs/changes/arquitectura-plugins-agnostica.md` en `3b5b5f2`:

- `RF-114` (líneas 92–107), `RF-115` (líneas 108–121), `RF-118` (líneas 160–179).
- `AC-181`, `AC-183`, `AC-188` (líneas 336–351).

## Puntos de entrada en código

En `3b5b5f2`:

- `src/mailquery/attachments/engine.py` (975 líneas).

## Refactors previos

Ninguno (mantener `attachments/engine.py` ≤ 975 líneas).

## Decisiones aplicables

- **D-05:** 1 archivo en `src/` + 1 archivo de test nuevo no-CLI (`tests/test_attachment_plugins.py`); los tests CLI legados de búsqueda/adjuntos se migran en M15c–M15d tras M13.

## Fases

**Tabla: Fases de M12**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Alinear `src/mailquery/attachments/engine.py` sin crecer (docstring y `AttachmentDriver` agnósticos, `_native_uid`/`native_uid`, confirmar `parse_uid` y `_driver_error`) | ✅ |
| 2 | Crear `tests/test_attachment_plugins.py` (`UT-RMT-06`): paridad de plugin externo con `PluginContext` y `Capabilities.execution`, fallo directo con `plugin_code` en `errors[]`, `uid` sin prefijo ⇒ `E_USAGE` | ✅ |
| 3 | Tests, verificación de límites, evidencia, propuestas y cierre | ✅ |

## Pruebas

- Nuevo grupo `UT-RMT-06` en `tests/test_attachment_plugins.py`: (1) paridad de un plugin externo usando `PluginContext` y `Capabilities.execution` en `attachment` (AC-181); (2) fallo directo en `attachment` cuando el driver del `uid` falla por incompatibilidad/disponibilidad, devolviendo `ok: false`, `exit != 0` y la línea con `plugin_code` en `errors[]` (AC-183).
- Comando: `python3 scripts/run-test.py one tests/test_attachment_plugins.py`

## Documentación

Ninguna (M16 actualiza documentos consumidores).

## Actualizaciones de especificación

Proponer en `work/M12-proposals.md`: avance de `RC-26` y alta de `UT-RMT-06` en `docs/tests/attachments-command.md` y `docs/tests/acceptance-matrix.md`.

## Puertas

- `python3 scripts/run-test.py one tests/test_attachment_plugins.py`
- *(La cobertura global de `attachments/engine.py` se mide en M16 con la suite completa tras migrar `test_attachments.py` y `test_remote_attachments.py` en M15d.)*
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-3 --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 && git status --short && git diff --check`

## Evidencia

La indicada en `REGLAS.md`, más confirmación de que `attachments/engine.py` no creció.

## Definición de Hecho

- `attachments/engine.py` alineado con `check_compatibility()` y `<driver>:` obligatorio.
- Todos los tests del ámbito y verificación de cierre en verde.

## Registro de progreso

**Tabla: Registro de progreso de M12**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-28 | 1–3 | `attachments/engine.py` (975 líneas, no creció): docstring del módulo y `AttachmentDriver` sin `MailBackend`; `_legacy_uid`→`_native_uid` y `legacy_uid`→`native_uid`; `parse_uid` sigue rechazando `uid` sin prefijo con `E_USAGE` y `_driver_error` deja pasar `MailqueryError` con `plugin_code` intacto; sin imports nuevos de plugins/registry. `tests/test_attachment_plugins.py` (497 líneas, 6 tests: `UT-RMT-06.01–.06`): paridad de plugin externo en `attachment` con `PluginContext`, `Capabilities.execution` direct/worker_thread y `check_compatibility()`/`BackendRegistry`, fallo directo con `plugin_code` en `errors[]` y `uid` sin prefijo ⇒ `E_USAGE`. Puertas: gate 1 `Ran 6 tests in 0.078s` — `OK`; `verify-milestone.py` PASS (clean, 2 archivos Python comprobados). Propuestas RC-26 y alta de UT-RMT-06 en `work/M12-proposals.md`. |
