# Decisiones, riesgos y respuestas del dueño — agrupar-por-conversacion

## Decisiones abiertas

Ninguna.

## Decisiones aplicadas

- **D-01.** La unidad está lista para implementarse: `aprobado` por el dueño el 2026-11-27, en `develop` en el commit `cff21c8`, con los IDs finales `AC-82…AC-84` y sin preguntas abiertas; su dependencia `campos-documentados` está `conciliado (2026-11-26)`. Los rangos de los briefs son de la unidad en el commit `cff21c8`.
- **D-02.** La versión no cambia: `src/mailquery/__init__.py` ya anuncia `3.0.0a4` y la unidad es `3.0.0 (menor)`.
- **D-03.** El workflow de CI no cambia: `.github/workflows/tests.yml` ya corre solo en PR y en push a `develop`, con cancelación de corridas y tiempo límite.
- **D-04. Sincronización de `DOC-10`, `DOC-11`, `test_search.py` y SMOKE en M03.** `tests/test_fields.py` (`DOC-10.06`, `DOC-10.08`) importa `SEARCH_ROW_FIELDS` y `SHOW_FIELDS` y exige que las listas exactas aparezcan en `skills/mailquery/SKILL.md`, `README.md` y `README.es.md`; `tests/test_group_count.py` (`DOC-11.01`) exige cada clave de `GROUP_KEYS` en `search --help`; `tests/test_search.py` fija `MESSAGE_KEYS` (L103) y `ShowTest.SHOW_KEYS` (L1377); `tests/test_outlook.py` fija `_SHOW_FIELDS` en una constante local; y `tests/test_smoke.py` (`_check_full_list_shape`) fija la lista de campos de `--fields all`. Para que el gate local de M03 y SMOKE sean verdes sin romper la suite, M03 actualiza en el mismo milestone `search.py`, `cli.py`, `SKILL.md`, `README.md`, `README.es.md`, `MESSAGE_KEYS` y `ShowTest.SHOW_KEYS` en `tests/test_search.py`, `_SHOW_FIELDS` en `tests/test_outlook.py`, `_check_full_list_shape` en `tests/test_smoke.py` y los ocho goldens de `show`.
- **D-05. Validación de `conversation_id` en el núcleo.** El núcleo valida la parte nativa de `row.get("conversation_id")` con `uid_module.is_valid_native_id` (mismo patrón `[A-Za-z0-9._=-]{1,1024}`, sin punto inicial, sin `..`, sin espacios) y solo si pasa emite `f"{driver}:{native}"`; en caso contrario (clave ausente, `None`, `""`, no `str` o fuera de formato) emite `None`, sin error ni warning. La misma función se usa en `_message_metadata` y en `_group_value("thread", ...)`.
- **D-06. Detección de columna en Apple Mail.** `AppleMailBackend` comprueba si `"conversation_id"` está en las columnas de la tabla `messages` usando `store._table_columns(connection, "messages")` (o un helper equivalente de `PRAGMA table_info(messages)` en `apple_mail.py`, cacheado como `self._tables`), sin añadir `conversation_id` a `REQUIRED_COLUMNS["messages"]` en `store.py`. Si la columna falta, `_select_sql` proyecta `NULL`; si existe, proyecta `m.conversation_id`. `_row_dict` convierte `None`, `0` y `-1` a `None` y cualquier otro entero a `str(int(val))`.
- **D-07. Omisión de `conversation_id` con `--group-by thread`.** `_group_row_fields` en `src/mailquery/search.py` mapea la clave de agrupación `thread` al campo de fila `conversation_id` (junto con `from` → `from` y `mailbox` → `mailbox`), de modo que si `"thread"` está en `keys`, `"conversation_id"` se omite de `groups[].messages[]` incluso con `--fields conversation_id` o `--fields all`.
- **D-08. Comprobación real en macOS antes de `implementado`.** El criterio sin ID de la unidad exige una lectura de solo lectura de un `Envelope Index` real de macOS antes de pasar la unidad a `implementado` para comprobar que recibidos y enviados de un hilo comparten `messages.conversation_id` y qué centinelas marcan la ausencia de conversación. Esta comprobación se ejecuta en la Fase 3; si difiere de la unidad, se detiene el cierre y se pide al dueño una desviación aprobada.
- **D-09. SMOKE.** Los grupos SMOKE usan el cliente de correo real y CI los salta. Se ejecutan en la Fase 3 en cada equipo con cliente disponible; donde no lo hay, se anotan como saltados con el motivo.
- **D-10. Catálogo de contenido (`content.md` vs. `content-wiring.md`).** La unidad lista `docs/tests/content.md` en "Documentos consumidores", pero los grupos `UT-CW-*` viven en `docs/tests/content-wiring.md` (`tests/test_content_wiring.py`). El nuevo grupo `UT-CW-14` se registra en `docs/tests/content-wiring.md`; en la Fase 3 se comprueba `docs/tests/content.md` y se marca en la unidad si requiere actualización o `sin cambio` (o se anota el hallazgo).
- **D-11. Evidencia cruda.** El subagente escribe y confirma su evidencia cruda en `work/M<NN>-evidencia.md`; el orquestador redacta `evidence/M<NN>.md` a partir de ella.
- **D-12. Tests existentes y goldens.** Cada test existente cuyo esperado cambia se actualiza en el milestone que cambia ese comportamiento; los ocho goldens de `show` se regeneran una sola vez en M03, revisando que el diff solo añade `"conversation_id"` justo después de `"message_id"`.

- **D-13. Goldens de `show` regenerados en M03.** Además de los ocho nombres que fija el brief, el almacén sintético produce `show_2714_with_cache.json`, que también lleva objeto `message` y por tanto cambia con `conversation_id`; `show_not_in_scope_error.json` es un error sin `message` y no cambia. Se regeneraron los ocho goldens con objeto `message` y se revisó que cada diff solo añade `"conversation_id": null` tras `"message_id"`.

- **D-15. Colisión de IDs con `filtros-de-exclusion`.** Ese plan (ola 4) asigna `OL-37.01`, `OL-37.02`, `OL-37.03`, `UT-MD-08.01` y `UT-MD-08.02` a su AC-117. Como esta unidad concilia primero, ocupa esos IDs; `filtros-de-exclusion` renumera en su fase 0 y sus archivos no se tocan desde aquí. Queda como deuda conocida en `REGISTRO.md`.

- **D-14. Carpeta `Sent` en el test de hilos de Apple Mail.** El `Envelope Index` sintético no trae carpeta de enviados; `UT-GRP-11.07` inserta una carpeta `Sent` y dos mensajes en la base del fixture antes de abrir el backend, para probar que un recibido y un enviado del mismo hilo caen en el mismo grupo cuando la carpeta se incluye con `--include-mailbox`.

## Riesgos

- **R-01. Semántica real de `messages.conversation_id` en macOS.** No ha habido captura previa en un `Envelope Index` real. Mitigación: D-08 en Fase 3 antes de pasar la unidad a `implementado`.
- **R-02. Unidades en paralelo en la oleada 1 del proyecto.** `show-varios-uid`, `filtros-de-exclusion` y `remitente-exchange` pueden avanzar a la vez en `develop` y tocar `search.py`, `cli.py`, `test_outlook.py`, los goldens de `show` y los próximos IDs libres de `docs/tests/`. Mitigación: el orquestador comprueba en Fase 0 y antes de cada lote si `develop` avanzó, integra `develop` en `feature/agrupar-por-conversacion` y reasigna IDs libres si otro plan los tomó.
- **R-03. Tope de 300 líneas en `docs/tests/`.** `output-shape.md` (252 L), `plugins.md` (276 L), `docs-packaging.md` (277 L), `outlook-data.md` (247 L) y `outlook-runtime.md` (255 L) están cerca del tope de 300 líneas. Mitigación: tarea 4 de la Fase 0 parte por prefijo los que pasen de 300 líneas antes de lanzar subagentes.
- **R-04. Fixture de `make_fixtures.py` y goldens de `show`.** Añadir `conversation_id` al fixture de Apple Mail y a `FakeOutlook` cambia el valor de `"conversation_id"` en los goldens de `show`. Mitigación: los fixtures dejan `conversation_id=None` por defecto para mensajes que no lo declaren (o valores deterministas fijos y explícitos), de modo que el diff de los goldens sea mínimo y predecible.

- **R-05. IDs compartidos con `filtros-de-exclusion`.** El plan de la ola 4 usa IDs de caso que esta unidad ocupa (`OL-37.*`, `UT-MD-08.01/.02`). Mitigación: D-15; renumeración en la fase 0 de ese plan antes de implementarse.

## Respuestas del dueño

Ninguna todavía.
