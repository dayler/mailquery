# Propuestas M15d — documentos compartidos y fix enrutado a M16

Propuestas para el orquestador; M15d no escribe documentos compartidos ni `src/`.

## 1. M16 (D-05): fix de `timeout` en `engine._reason_error` (UT-RMT-05.05)

**Archivo:** `src/mailquery/attachments/engine.py` (`_driver_error` ~L663-680; `_reason_error` L850-876; `_REASON_RULES["timeout"]` L158-162).

**Problema observado (preexistente en la base, no de la migración de tests):**

- El test `UT-RMT-05.05` (`tests/test_remote_attachments.py`) espera el mensaje y el hint de RF-31 (`"Outlook did not respond within 0.05 s"` y hint con `"security prompt"`, distinto de `_TIMEOUT_HINT`) cuando vence el watchdog COM antes del tope del adjunto, como exige PRD RF-49 («Si vencen antes los 30 s de una llamada COM de Outlook (RF-31), el error conserva el mensaje y el hint de RF-31») y el catálogo `docs/tests/attachments-command.md` UT-RMT-05.05 (P).
- Antes de retirar los módulos nativos, `mailquery.backends.outlook_com.client_timeout` devolvía `MailqueryError("E_CLIENT_TIMEOUT", "Outlook did not respond within 0.05 s (possible security prompt)", HINT_TIMEOUT)`; `_driver_error` propaga `MailqueryError` sin cambios (`if isinstance(exc, MailqueryError): return exc`) y el test pasaba.
- Tras la migración a plugin, `mailquery_plugins.outlook.com_proxy.client_timeout` devuelve `PluginError(Reason.TIMEOUT, hint=HINT_TIMEOUT, detail="Outlook did not respond within 0.05 s (possible security prompt)")`. `_reason_error` ignora `hint`/`detail` y construye la plantilla genérica de RF-49 (`attachment <i> ('<name>') of message <uid> did not respond within the timeout` + `_TIMEOUT_HINT`), perdiendo el texto de RF-31. `map_plugin_error` sí conservaría `hint`/`detail`, pero el motor no lo usa (y `mailquery.attachments` no debe importar `mailquery.plugins`, lo prohíbe el propio test de frontera de `test_attachments.py`).

**Fix propuesto (M16, D-05):** en `_driver_error`, pasar la excepción a `_reason_error` (o un helper) y, cuando `reason == "timeout"` y la excepción exponga `hint`/`detail` no vacíos por duck typing, construir `MailqueryError("E_CLIENT_TIMEOUT", ...)` conservando el `hint` del plugin y el `detail` en el mensaje (p. ej. plantilla + `": " + detail`, o el `detail` si ya es el texto de RF-31), con fallback a `_REASON_RULES["timeout"]`/`_TIMEOUT_HINT` cuando el plugin no aporte nada. Mantener `E_CLIENT_TIMEOUT` (exit 3), saneado y `log_message`. No hace falta cambiar `tests/test_remote_attachments.py`: sus aserciones de RF-31 son las correctas y deben pasar con el fix.

**Verificación tras el fix:** `python3 scripts/run-test.py one tests/test_remote_attachments.py` ⇒ `Ran 24 tests ... OK` y compuerta verde.

## 2. `docs/tests/log-output.md` — UT-OUT-06.02 y UT-OUT-06.05

- **UT-OUT-06.02 (L~170):** indicar que `W_FIRST_RUN` incluye el/los drivers afectados por la ventana de lookback (`first run for <driver>`), por RF-115 y el cambio de `new` a `cursors` por driver. En M15d se actualizó la cadena esperada del test a `W_FIRST_RUN: first run for graph: emitted the messages received in the last 10min before the newest message`.
- **UT-OUT-06.05 (L~175):** la fila describe `W_STORE_EXCLUDED (<N>): <store_1> (<reason_1>), ...`; con el contrato agnóstico el detalle lo define el plugin que emite el warning de sesión (RF-116/RF-117/AC-187). `outlook` emite `<store> at <path> is excluded: <reason>` (o `<store> is excluded: <reason>` sin ruta), coherente con `docs/tests/outlook-data.md` .01, y `warnings.py` agrupa por código usando ese detalle. M15d actualizó `EXCLUDED_WARNING` en `tests/test_warnings_integration.py` a ese formato; se propone alinear la fila .05 de `log-output.md` con el detalle del plugin (o indicar que el formato del ítem es el detalle `W_STORE_EXCLUDED`).
- **UT-RMT-05.05 (`docs/tests/attachments-command.md` L~248):** sin cambio de marca ni de texto; sigue P y debe pasar cuando se aplique el fix del punto 1. Se registra como fallo conocido en `evidencia/M15d.md`.

## 3. Nota para el brief M15d / orquestador

- El punto de entrada «`test_attachments.py` (2130): imports viejos×3» está desactualizado en `bdbea34`: medido no hay imports ni símbolos retirados en ese archivo (solo la lista de módulos prohibidos contiene las cadenas `mailquery.backends`/`mailquery.emlx`, válidas como aserción de frontera) y sus 81 tests ya pasaban en la base. M15d no lo modificó (2130 líneas, sin crecimiento).
