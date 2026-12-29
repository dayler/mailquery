# Propuestas M15a (documentos compartidos)

Ninguna propuesta toca `docs/changes/` ni `docs/prd/`. Todas son para el orquestador.

## 1. Estado del milestone y split de `test_outlook.py`

**Destino:** `BITACORA.md` (entrada de ejecución), `M15a-legacy-tests-backends-outlook.md` (fase 2 y registro de progreso), `MASTER-PLAN.md`/`TRAZABILIDAD.md` si procede.

Texto propuesto para la bitácora (resumen):

> M15a: 4/5 módulos migrados (`test_uid.py`, `test_backends.py`, `test_body_sources.py`, `test_plugins.py`; commit `600ee2b`). Fallos restantes: solo bugs preexistentes `parse_native_id` (API Apple, 19 casos entre uid/backends) y fallback `HTMLBody`→`Body` de Outlook (1 caso), ambos enrutados a M16. `test_outlook.py` NO se migra en M15a: el archivo (7769 líneas) exige reescritura estructural, no sincronización mecánica (54 llamadas directas `cli.main(..., backend=...)`, uid `outlook:`, estado schema 3, doctor por `plugins[]`, retirada de `excluded_stores`/`labels_available`/`parse_uid`, allow-list del proxy COM, internos de caché), y depende de `tests/fakes/run_cli.py:99`, fuera del ámbito de escritura. Se propone abrir el slice `M15a-2` (o ampliar el brief y relanzar M15a) para `test_outlook.py` con presupuesto propio.

Cambios propuestos en el brief M15a:

- Fase 1: ✅ (4 módulos, commit `600ee2b`).
- Fase 2: ⏸️ pendiente, moverla a `M15a-2` o mantenerla bloqueada hasta ampliar ámbito.
- Fase 3: ejecutada; gate con 285 errores legados de `test_outlook.py` y 28 fallos (2 bugs preexistentes M16 + 8 fallos legados de `test_outlook.py`).
- **Ámbito de escritura** de `M15a-2`: añadir `tests/fakes/run_cli.py` (obligatorio, L99) y, si se quiere respetar el límite de 7769 líneas de `test_outlook.py`, `tests/fixtures/plugin_harness.py` (helpers de entry point/CLI) o un módulo nuevo bajo `tests/fixtures/`.
- **Puntos de entrada**: añadir `cli.main` (sin `backend=`), `tests/fixtures/plugin_harness.py`, `src/mailquery/native_ids.py::PluginNativeIds`, y el cambio de esquema/allow-list del proxy COM.

## 2. `tests/fakes/run_cli.py` fuera de ámbito

**Destino:** brief de `M15a-2` o corrección previa del orquestador (no lo modifiqué por ámbito).

Cambio requerido en `tests/fakes/run_cli.py`:

- L99: `return cli.main(cli_argv, home=home, backend=backend)` → inyectar registro, p. ej. construir `BackendRegistry(entry_points=[FakeEntryPoint("outlook", plugin=factory, version="3.0.0")])` con la factory que devuelve el `OutlookBackend` sobre el `PluginContext` que entrega el núcleo (o reutilizar `tests/fixtures/plugin_harness.py:outlook_entry`) y parchear `cli.BackendRegistry`; el script debe escribir/esperar un `config.toml` con `[scope."outlook:<cuenta>"]` (los casos de timeout/doctor/not-running lo preparan hoy sin prefijo de driver).
- El docstring L1 (`cli.main(argv, backend=...)`) también está obsoleto.

Sin este cambio no pueden pasar 9 tests de subproceso de `test_outlook.py` (6 `OutlookTimeoutTests`, 2 `OutlookDoctorFailuresTests`, 1 `OutlookNotRunningTests`).

## 3. Bugs preexistentes a M16 (sin cambios en `src/` en M15a)

**Destino:** `work/M16-proposals.md` / `evidencia/M14b.md` ya los registra; confirmar recepción.

1. **`parse_native_id` `int` vs `str`.** `src/mailquery_plugins/apple_mail/backend.py:317-318` devuelve `int`; `src/mailquery/plugins/runtime.py:591` exige `_valid_str`. Explica 1 fallo de `test_uid.py` (`UT-UID-03.01`) y 18 de `test_backends.py`. Opciones ya propuestas en `work/M14b-proposals.md`: ampliar el validador a `int|str` o que el plugin devuelva `str`.
2. **Fallback `HTMLBody`→`Body` en Outlook.** `src/mailquery_plugins/outlook/body.py:60-81`: el docstring (L67) promete caer al `Body` plano si falla la lectura de `BodyFormat` **o** de `HTMLBody`, pero el `except` de L78-79 devuelve `html=""` y luego `("", html)`. Explica el fallo `UT-BOD-02.06` en `test_body_sources.py`. Propuesta: en el `except (AttributeError, ComCallError)` de `HTMLBody`, devolver `text(item.Body).strip(), None` (con guarda si también falla `Body`), o bien reconciliar docstring/contrato y la expectativa del test en M16; no se enmascara en M15a.

## 4. Catálogo de tests (`docs/tests/`)

Sin cambios propuestos: no hay IDs nuevos (M15a es migración mecánica de casos existentes; `UT-PL-12` sigue libre) ni cambios de marcas. Las expectativas ajustadas en `test_body_sources.py` (segmentos de cita HTML `'Primera. Segunda.'`) y `test_plugins.py` (nombres de drivers no reservados, `Reason` 19 miembros, versión sin `backend`) reflejan el contrato vigente y no cambian la cobertura de catálogo.

## 5. Cobertura

**Destino:** decisión del orquestador / M16.

M15a no ejecuta `cov`: no hay módulos `src/` tocados y el brief no la incluye; D-05 difiere la cobertura global a M16/M18. Si el orquestador quiere cobertura de los módulos ejercitados por los 4 módulos migrados, el comando está en `evidencia/M15a.md`; conviene ejecutarlo tras M15a-2 o en M16 para evitar un falso rojo por `fail_under`.

## 6. Regresiones de núcleo descubiertas en M15a-2 (routing M16, D-05)

**Destino:** `work/M16-proposals.md`, `evidencia/M15a.md`. No tocadas en M15a (0 `src/`).

1. **Watchdog timeout Outlook no termina el proceso.** `src/mailquery_plugins/outlook/com_proxy.py::default_on_expire` llama `context.abort_on_timeout`; `src/mailquery/plugins/api.py` default lanza `MailqueryError` en el hilo watchdog (swallowed) y `src/mailquery/search_plugins.py::_context` no inyecta callback de salida. El `outlook_com.default_on_expire` anterior escribía el JSON `E_CLIENT_TIMEOUT` y hacía `os._exit(3)`. Fix: inyectar en `_context` un `abort_on_timeout` que reporte `E_CLIENT_TIMEOUT`, haga flush de streams/log y `os._exit(3)` (o restaurar el comportamiento en el plugin).
2. **`MessageNotFound` de plugin se convierte en `E_PLUGIN_FAILED`.** `src/mailquery/plugins/runtime.py::_execute` captura `Exception` antes de dejar pasar `MessageNotFound` (LookupError), por lo que `find_message` de un plugin que lanza `MessageNotFound` pierde el `hint` y el `E_USAGE` not-found. Fix: re-lanzar `MessageNotFound` antes del `except Exception` (y actualizar el docstring de `backends/base.py`).
3. **`run_show` no valida `parse_native_id`.** `src/mailquery/search.py` solo llama `find_message`; `parse_native_id` solo se invoca en `attachments/engine.py`. Fix: validar la parte nativa del uid con `driver.parse_native_id` en `show` (y mapear `invalid_uid` a `E_USAGE`).
4. **Razón `com_call_failed` sin mapa.** `com_proxy.UNEXPECTED_COM_REASON = "com_call_failed"` no está en `_BASE_REASON_CODES`; `map_plugin_error` lo colapsa a `E_PLUGIN_FAILED` (exit 3) en vez de `E_INTERNAL` (exit 1). Fix: mapear la razón o usar `Reason` compatible.
5. **Goldens de error TC-09.03/09.04** conservan `payload["error"]`; actualizar goldens al sobre plano (fuera del write scope de M15a).

## 7. Cierre M15a-2 (relanzamiento #1)

**Destino:** `BITACORA.md`, brief M15a (fase 2 ✅), `work/M16-proposals.md`.

- Gate final de los 5 módulos: `Ran 456 tests in 326.679s; FAILED (failures=82, skipped=1)`, todos los fallos en los known failures de §6 y bugs apple preexistentes; 0 `errors`; 1 skip preexistente de host. `test_outlook.py` queda en 7767 líneas (sin crecer) y 0 cambios en `src/`.
- Manifestaciones adicionales del `MessageNotFound` swallow (mismo fix de §6.2): `OL-34.04` y `OL-31.06` (show/attachment con uid prefijado válido sin fila crean cache pero devuelven exit 3 `E_PLUGIN_FAILED`; con el fix volverán a exit 2 `E_USAGE` not-found).
- `OL-31.05` (comparación Apple) queda fallando por el bug preexistente de `apple_mail` `parse_native_id` int|str (§3.1), no por claves JSON: el uid `apple_mail:2714` ya se rechaza/valida por el núcleo y el show pasa; falla `attachment`.
- `test_com_internal_error_is_logged_with_traceback` cae por el mismo `com_call_failed` sin mapa de §6.4.
