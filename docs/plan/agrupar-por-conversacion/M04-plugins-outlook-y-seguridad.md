# M04 — Plugins, multi-driver, Outlook `--group-by thread` y seguridad

- **Unidad:** `docs/changes/agrupar-por-conversacion.md` (contribuye).
- **Oleada / lote:** 3 / 2. **Rama del lote:** `feature/agrupar-por-conversacion-lote-2`. **Rama del milestone:** `feature/agrupar-por-conversacion-m04`, creada desde el tip de la rama del lote (con el lote 1 integrado).
- **Commit base:** `71cff07` (tip de `feature/agrupar-por-conversacion-lote-2`). **Línea base de la suite:** `develop` en `e549de4`: 1717 tests, OK (skipped=8); el tip del lote 1 da 1736.
- **Directorio de logs:** `/tmp/mailquery-logs/agrupar-por-conversacion/M04/` (desviación de entorno: el sandbox deniega `../mailquery-logs`; ver `REGISTRO.md`).
- **Depende de:** M03 (núcleo y CLI), integrado en el lote 1. **Lo usan:** nadie.
- **ACs:** AC-82 (plugins), AC-83 (Outlook, plugins y multi-driver), AC-84 (Outlook `--group-by thread --limit 0`), criterio sin ID de A2/A4/enlaces y no uso de `cache.db`.

## Objetivo

Verificar `conversation_id` y `--group-by thread` con plugins API 1, ejecuciones multi-driver, Outlook punta a punta (`--limit 0` sin abrir ítems) y las garantías de seguridad (sin A2/A4, sin señales de enlaces y sin abrir ni escribir `cache.db`).

## Alcance

- `tests/fakes/plugin.py`: permitir pasar `conversation_id` (opcional, incluida clave ausente, `None`, `""` o valores inválidos) en las filas que construye el doble, sin cambiar `plugin_api = 1` ni sus capacidades.
- `tests/test_multidriver.py`: grupo nuevo `UT-MD-08` (plugins y multi-driver con `conversation_id` y `--group-by thread`).
- `tests/test_outlook.py`: grupo nuevo `OL-38` (`search --group-by thread --limit 0`, `search`/`new`/`show` con `--fields conversation_id` sobre el doble).
- `tests/test_content_wiring.py`: grupo nuevo `UT-CW-14` (`conversation_id` no pasa por A2/A4, no dispara señales de enlaces y no crea ni abre `~/.mailquery/db/cache.db`).

## Fuera de alcance

- Código de `src/`: si algún caso descubre un defecto en `src/`, releva al orquestador indicando el archivo y el cambio necesario en vez de editar fuera del alcance.
- Servidor MCP y `docs/INTERFACES.md` (M05).

## Alcance de escritura

`tests/fakes/plugin.py`, `tests/test_multidriver.py`, `tests/test_outlook.py`, `tests/test_content_wiring.py`; este archivo, `docs/plan/agrupar-por-conversacion/work/M04-handoff.md`, `docs/plan/agrupar-por-conversacion/work/M04-propuestas.md`, `docs/plan/agrupar-por-conversacion/work/M04-evidencia.md`.

## Especificación

Rangos de `docs/changes/agrupar-por-conversacion.md` en el commit `cff21c8` (encabezado y líneas):

- "Campo `conversation_id`" (formato, identificador opaco, sin caché): 97-103.
- "Extracción en cada backend y contrato de `MessageRow`" (plugins): 123.
- "Criterios de aceptación": AC-82 (227), AC-83 (229), AC-84 (231), seguridad y caché (237).

## Puntos de entrada en el código

Commit `cff21c8`; si la línea se movió, búscala por el nombre.

- `tests/fakes/plugin.py`: fila por defecto (95-110), `FakePluginBackend` (112).
- `tests/test_multidriver.py`: grupos `UT-MD-01` a `UT-MD-07`.
- `tests/test_outlook.py`: grupos `OL-35`, `OL-36` y `OL-37` (de M02).
- `tests/test_content_wiring.py`: grupos `UT-CW-01` a `UT-CW-13`.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-05.** El núcleo rechaza silenciosamente cualquier `conversation_id` que no cumpla `is_valid_native_id` (también si viene de un plugin) emitiendo `null` sin error ni warning.
- **D-10.** `UT-CW-14` se registra en `docs/tests/content-wiring.md`.

## Fases

**Tabla: Fases de M04**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Añadir soporte de `conversation_id` en `tests/fakes/plugin.py` y escribir `UT-MD-08` en `tests/test_multidriver.py` | 🟢 |
| 2 | Escribir `OL-38` en `tests/test_outlook.py` | 🟢 |
| 3 | Escribir `UT-CW-14` en `tests/test_content_wiring.py` | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `UT-MD-08 — conversation_id y --group-by thread en plugins y multi-driver` en `tests/test_multidriver.py` (Requisitos: RF-36, RF-38, RF-68, RF-70, AC-82, AC-83); definición en `docs/tests/plugins.md` (o el archivo que deje la Fase 0), detrás de `UT-MD-07`:

- **.01 P.** Plugin API 1 con `conversation_id` válido: `search` y `new` sin `--fields` mantienen la fila por defecto de seis campos sin `conversation_id`; `search`/`new` con `--fields conversation_id` o `--fields all` y `show` sin `--fields` incluyen `"<plugin>:<id>"` justo después de `message_id`; `show --fields conversation_id` devuelve solo `uid` y `conversation_id` sin leer cuerpo ni adjuntos.
- **.02 N.** Plugin API 1 que omite `conversation_id`, devuelve `None`, `""`, un valor no cadena (p. ej. `123`) o un valor fuera del formato de RF-38 (con espacio, salto de línea, `\x1b`, punto inicial `.abc`, `a..b` o > 1.024 caracteres) emite `conversation_id: null` sin error ni warning, y todos sus mensajes sin conversación caen en un único grupo `"thread": null` al final.
- **.03 P.** Multi-driver (`apple_mail` + plugin): cuando ambos drivers emiten el mismo id nativo de conversación (p. ej. `"999"`), `search --group-by thread` produce dos grupos distintos (`"apple_mail:999"` y `"<plugin>:999"`), sin mezclarlos.
- **.04 P.** `search --group-by thread` con un plugin respeta `--limit`, el tope de 50 grupos y la omisión de `conversation_id` en las filas de grupo.

Grupo nuevo `OL-38 — conversation_id y --group-by thread en Outlook punta a punta` en `tests/test_outlook.py` (Requisitos: RF-68, RF-69, RF-70, AC-82, AC-83, AC-84); definición en `docs/tests/outlook-runtime.md`, detrás de `OL-36`:

- **.01 P.** `search --group-by thread` sobre el doble reúne mensajes con el mismo `PR_CONVERSATION_ID` (incluyendo `INBOX` y `Sent` con `--include-mailbox`), emite `"outlook:<HEX>"`, coloca los ítems sin `PR_CONVERSATION_ID` en `"thread": null` al final y omite `conversation_id` en las filas.
- **.02 P.** `search --group-by thread --limit 0` sobre el doble lee `PR_CONVERSATION_ID` desde `GetTable` con `scan.messages_read == 0`, 0 llamadas a `GetItemFromID` y sin mutaciones COM.
- **.03 P.** `show <uid> --fields conversation_id` sobre el doble devuelve solo `uid` y `conversation_id` sin leer el cuerpo ni consultar adjuntos.
- **.04 P.** `search` y `new` sobre el doble sin `--fields` mantienen la fila por defecto de seis campos sin `conversation_id`; con `--fields conversation_id` o `--fields all` incluyen `conversation_id` tras `message_id` con `"outlook:<HEX>"` o `null` sin leer cuerpos.

Grupo nuevo `UT-CW-14 — Seguridad y ausencia de caché en conversation_id` en `tests/test_content_wiring.py` (Requisitos: RF-52, RF-54, RF-55, AC-82); definición en `docs/tests/content-wiring.md`, detrás de `UT-CW-13`:

- **.01 N.** Un `conversation_id` válido que el detector de URLs reconocería si pasara por A4 (p. ej. `www.example.com`) no se altera en ninguno de los modos de URL (`neutralize`, `keep`, `strip` / `--strip-links`), no pasa por A2/A4 y no genera `W_EXTERNAL_LINKS` ni otras señales de enlaces.
- **.02 N.** Ejecutar `search --fields conversation_id`, `search --group-by thread` y `show --fields conversation_id` sobre Apple Mail (sin driver que use caché de ids) no crea ni abre `~/.mailquery/db/cache.db`.

Tests que cambian: ninguno. Comandos: `-k ut_md_08`, `-k test_ol_38`, `-k ut_cw_14`.

## Documentación

Ninguna.

## Actualizaciones de la unidad

Propón al orquestador:

- Quitar `[pendiente]` de `UT-MD-08`, `OL-38` y `UT-CW-14` en `docs/tests/`.
- Marcar `RC-04` (RF-52) como `implementado`.

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_md_08`, `-k test_ol_38`, `-k ut_cw_14`, `-k test_tc_03`, `git diff --check`.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: confirmación de que `src/` no cambió.

## Definition of Done

- `UT-MD-08`, `OL-38` y `UT-CW-14` pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Fases en 🟢; `work/M04-propuestas.md` y `work/M04-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M04**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | `tests/fakes/plugin.py` documenta las claves opcionales de API 1; `UT-MD-08.01` a `.04` en `tests/test_multidriver.py`. |
| 2026-11-29 | 2 | `OL-38.01` a `.04` en `tests/test_outlook.py`, con `Sent Items` mediante `--include-mailbox` y `--limit 0` sin abrir ítems. |
| 2026-11-29 | 3 | `UT-CW-14.01` y `.02` en `tests/test_content_wiring.py`. |
| 2026-11-29 | 4 | Suite 1746 tests, OK (skipped=8); grupos del milestone y `test_tc_03` verdes; evidencia y propuestas confirmadas. |
