# M07 — Documentación

- **Unidad:** `docs/changes/show-varios-uid.md` (la completa, con M05 y M06).
- **Oleada / lote:** 5 / 2. **Rama del lote:** `feature/show-varios-uid-lote-2`. **Rama del milestone:** `feature/show-varios-uid-m07`, creada desde el tip de la rama del lote.
- **Commit base:** `63c5974`. **Línea base de la suite:** 1828 tests, `OK (skipped=10)`.
- **Directorio de logs:** `/tmp/mailquery-logs/show-varios-uid/M07/` (desviación de entorno de `REGLAS.md`).
- **Depende de:** M04 (la CLI acepta varios uids: las recetas se ejecutan en TC-04), integrado en el lote 2. **Lo usan:** nadie.
- **ACs:** ninguno propio; cubre los documentos consumidores de la unidad que no son del PRD ni de `docs/tests/`.

## Objetivo

`README.md`, `README.es.md`, la skill, `docs/INTERFACES.md` y las recetas describen `show` como queda: varios uids por llamada, `messages[]`, `failed[]`, `not_delivered[]`, fila mínima, topes de 50 uids y 60.000 caracteres, `body_truncated` junto a `body_text`, sin `W_BODY_TRUNCATED`, y el uid completo en todo warning de un mensaje de `search`, `new` y `show`.

## Alcance

- **README.md y README.es.md**, con el mismo contenido: sección de `show` (encabezado con `show <uid> [<uid>…]`, forma de la salida, fila mínima, `--fields`, varios uids con un ejemplo, duplicados, orden, `failed[]`, `not_delivered[]`, topes, exit), el ejemplo JSON de `show` (el de un uid de la unidad), `messages[].uid` con `--show-native-id`, la sección "Body and warnings" (sin `W_BODY_TRUNCATED`; el uid completo en todo warning de un mensaje) y el parámetro `uid` de `show` en el servidor MCP como `array`.
- **`skills/mailquery/SKILL.md`:** tabla de comandos, `show UID [UID ...]`, `messages[].attachments[]`, leer varios mensajes elegidos en una sola llamada en lugar de una por mensaje, `failed[]` y `not_delivered[]` (volver a pedir los de `not_delivered[]` en otra llamada), fila mínima, topes, el `uid` `array` de la herramienta MCP `show` y la regla del uid en los warnings.
- **`docs/INTERFACES.md`:** las menciones de la salida de `show` (`message.attachments[]`, el ejemplo `{"message": …}`) con la forma nueva.
- **`docs/recipes/01-new-mail-digest.md` y `docs/recipes/02-search-invoices.md`:** `messages[].attachments[]` en lugar de `message.attachments[]`, y el detalle de varios mensajes elegidos con un solo `show`. Cada línea `mailquery …` de un bloque de código sigue funcionando en TC-04.
- Grupo DOC-21 en `tests/test_integration.py`; tests de documentación existentes que cambien.

## Fuera de alcance

- El PRD y `docs/tests/` (orquestador); la ayuda de la CLI (M04); el código.
- `docs/config.example.toml` y `docs/security/threat-model.md`: la unidad los deja `sin cambio`.

## Alcance de escritura

`README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`, `docs/recipes/01-new-mail-digest.md`, `docs/recipes/02-search-invoices.md`, `tests/test_integration.py`; este archivo, `docs/plan/show-varios-uid/work/M07-handoff.md`, `docs/plan/show-varios-uid/work/M07-propuestas.md`, `docs/plan/show-varios-uid/work/M07-evidencia.md`.

## Especificación

Rangos de `docs/changes/show-varios-uid.md` en el commit `f10218a` (encabezado y líneas):

- "Solución elegida": 30-34.
- RF-90 y sus condiciones: 71-90.
- "Salida de `show`", "Fila mínima de `show`" y "Warnings de un mensaje": 92-122.
- "Ejemplos": 124-188.
- "Ayuda": 190-209.
- "Criterios de aceptación", documentos: 261.
- "Documentos consumidores": 331-352.
- CL-06 (textos obsoletos): 365.

## Puntos de entrada en el código

Commit `f10218a`; si la línea se movió, búscala por el nombre:

- `README.md`: `### \`mailquery show <uid>\`` (706-781), `## Body and warnings` (909), la lista de warnings (928); `README.es.md`: las secciones equivalentes (720-770, 949).
- `skills/mailquery/SKILL.md`: 42, 85, 100-125, `## \`show\` and \`attachment\`` (159-195), 224, 256-261.
- `docs/INTERFACES.md`: 1384, 2153, 2238.
- `docs/recipes/01-new-mail-digest.md`: 64-67, 150, 226; `docs/recipes/02-search-invoices.md`: 84-93, 182, 200, 216, 279.
- `tests/test_integration.py`: `_recipe_commands` (1528) y TC-04 (1721-1735); DOC-01.05 (1969); DOC-04 (2102-2130); DOC-19 (2321-2370), detrás del cual va DOC-21.
- Comprobaciones de documentos de otros archivos que no deben romperse: DOC-10 en `tests/test_fields.py` (869-1012), que exige en los README y en la skill la lista de campos de `show` y frases de `--fields`.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-13.** `messages[].uid` es siempre el uid prefijado del mensaje, aunque se pida con la forma legada; `failed[].uid` y `not_delivered[]` llevan la forma escrita.
- **D-14.** El mensaje que haría pasar los 60.000 caracteres y todos los siguientes van a `not_delivered[]` sin leerse; sin `body_text` en la salida no hay tope.

## Fases

**Tabla: Fases de M07**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Tests de DOC-21, en rojo | ⚪ |
| 2 | `README.md` y `README.es.md` | 🟢 |
| 3 | Skill, `docs/INTERFACES.md` y recetas | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `DOC-21 — Documentación de show con varios uids` en `tests/test_integration.py` (Requisitos: RF-90, RF-69); definición en `docs/tests/docs-packaging.md`, detrás de DOC-19:

- **.01 P.** `README.md` y `README.es.md` documentan `messages`, `failed`, `not_delivered`, la fila mínima (`uid`, `subject`, `from`, `date_received`, `body_text`, `body_truncated`, `attachments`), un ejemplo `mailquery show` con dos o más uids, el tope de 50 uids, el de 60.000 caracteres (`60,000` o `60.000`), que `body_truncated` acompaña siempre a `body_text` y que todo warning de un mensaje nombra el uid completo.
- **.02 P.** La skill documenta lo mismo, un `"uid": [` de la herramienta MCP `show` y leer varios mensajes elegidos en una sola llamada.
- **.03 N.** Ni los README, ni la skill, ni `docs/INTERFACES.md`, ni `docs/recipes/` contienen `W_BODY_TRUNCATED`, `show one message by uid`, `Show the full detail of one message by uid`, `message.uid`, `message.attachments` ni `"message": {`.
- **.04 P.** El ejemplo JSON de `show` de cada README se carga como JSON y sus claves de primer nivel son `ok`, `command`, `generated_at`, `content_notice`, `messages`, `failed`, `not_delivered` y `warnings`.

Tests que cambian: DOC-01.05 y DOC-04.01 si comprueban textos de la forma anterior; TC-04 si una receta cambia de comandos. Comando: `-k doc_20`.

## Documentación

La de "Alcance".

## Actualizaciones de la unidad

Propón al orquestador:

- Quitar `[pendiente]` de DOC-21 y `[por actualizar]` de los casos resueltos, con sus IDs.
- Documentos consumidores `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md` y `docs/recipes/`: de `pendiente` a `actualizado`.

## Gates

Los de `REGLAS.md`: suite completa, `-k doc_20`, `-k doc_`, `-k test_tc_04`, `-k test_tc_07`, `git diff --check`. Búsqueda de los textos de DOC-21.03 en los archivos del alcance: ninguna aparición.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: las secciones cambiadas de cada documento (encabezado y líneas).

## Definition of Done

- Los cuatro casos de DOC-21 pasan solos y en la suite; TC-04 y DOC-10 siguen verdes.
- `README.md` y `README.es.md` tienen el mismo contenido.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Fases en 🟢; `work/M07-propuestas.md` y `work/M07-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M07**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | Cuatro casos de DOC-21 en `tests/test_integration.py`. |
| 2026-11-29 | 2 | Sección de `show` y de warnings de los dos README, con el ejemplo JSON nuevo. |
| 2026-11-29 | 3 | Skill, contrato de `docs/INTERFACES.md` y las dos recetas. |
| 2026-11-29 | 4 | Suite 1832 tests `OK (skipped=10)`; textos obsoletos: ninguno. |
