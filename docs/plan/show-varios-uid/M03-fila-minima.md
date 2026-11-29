# M03 — Fila mínima y `body_truncated`

- **Unidad:** `docs/changes/show-varios-uid.md` (contribuye).
- **Oleada / lote:** 3 / 1. **Rama del lote:** `feature/show-varios-uid-lote-1`. **Rama del milestone:** `feature/show-varios-uid-m03`, creada desde el tip de la rama del lote.
- **Commit base:** `052804c`. **Línea base de la suite:** 1787 tests, `OK (skipped=8)`; el noveno salto de SMOKE depende del store real.
- **Directorio de logs:** `/tmp/mailquery-logs/show-varios-uid/M03/` (desviación de entorno de `REGLAS.md`).
- **Depende de:** M01 (ayudante y `--fields all` en los tests), M02 (mismo `search.py`, textos de warnings ya cambiados). **Lo usan:** M04.
- **ACs:** AC-89; AC-48 (fila de `--fields attachments` y fila sin `--fields`); AC-35 (`--fields all` en `show`).

## Objetivo

Sin `--fields`, `show` entrega la fila mínima; `body_truncated` acompaña siempre a `body_text`; `W_BODY_TRUNCATED` desaparece. La forma de la salida sigue siendo la de un mensaje: `messages[]` llega con M04.

## Alcance

- `show_message_fields`: sin selección, la fila mínima `uid`, `subject`, `from`, `date_received`, `body_text`, `body_truncated`, `attachments`; con selección, `uid` y los campos pedidos en el orden canónico de `SHOW_FIELDS`, más `body_truncated` cuando se pide `body_text`; `all`, todos.
- `run_show`: sin `W_BODY_TRUNCATED`; `--fields body_truncated` solo sigue entregando `uid` y `body_truncated`; lo que se lee para cada campo no cambia (RF-69, RNF-22).
- Tests nuevos y existentes; goldens de `show` con la fila mínima.

## Fuera de alcance

- Texto de la ayuda de `--fields` (M04); forma `messages[]` (M04); documentación (M07).

## Alcance de escritura

`src/mailquery/search.py`; en `tests/`: `test_fields.py`, `test_search.py`, `test_content_wiring.py`, `test_integration.py`, `test_outlook.py`, `test_cli.py`, `test_show_native_id.py`, `test_multidriver.py`, `test_remote_attachments.py`, `test_readonly.py`, `test_smoke.py`; `tests/fixtures/expected/` (goldens); este archivo, `docs/plan/show-varios-uid/work/M03-handoff.md`, `docs/plan/show-varios-uid/work/M03-propuestas.md`, `docs/plan/show-varios-uid/work/M03-evidencia.md`.

## Especificación

Rangos de `docs/changes/show-varios-uid.md` en el commit `f10218a` (encabezado y líneas):

- "Solución elegida", fila mínima y truncado: 32-33.
- "Lo que no cambia", campos de `--fields` y lecturas: 62-63.
- "Fila mínima de `show`": 107-112.
- "Lo que se elimina": 227-231.
- "Criterios de aceptación": AC-89 (248), AC-48 (256), AC-35 (257).

## Puntos de entrada en el código

Commit `f10218a`; si la línea se movió, búscala por el nombre:

- `src/mailquery/search.py`: `SHOW_FIELDS` (94); `_SHOW_BODY_READ_FIELDS` y `_SHOW_BODY_DELIVERED_FIELDS` (124-127); `show_message_fields` (168-178); en `run_show` (936), la selección (970-975), el truncado con `W_BODY_TRUNCATED` (1029-1039) y los campos del cuerpo (1057-1069).
- `src/mailquery/output.py`: `SHOW_BODY_MAX_CHARS` (24).
- Tests: `test_ut_sr_11_08_body_limit_is_20000_characters` en `tests/test_search.py` (1538); grupos UT-FLD-04 y UT-FLD-07 en `tests/test_fields.py`; UT-CW-06.01 y UT-CW-08.04 en `tests/test_content_wiring.py`; goldens de `show` en `tests/test_integration.py` (783-838) y en `tests/test_outlook.py`.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-19.** Cada test existente cuyo esperado cambia se actualiza aquí, y cada golden se regenera aquí, con el diff limitado a lo que este milestone cambia.
- **D-21.** README, skill, `docs/INTERFACES.md` y recetas los pone al día M07; su deuda se admite hasta el cierre del lote 2.
- **R-04 (mitigación).** El diff de cada golden de `show` solo quita los campos que no son de la fila mínima y `W_BODY_TRUNCATED`.

## Fases

**Tabla: Fases de M03**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Tests de UT-FLD-09, en rojo | 🟢 |
| 2 | Fila mínima, `body_truncated` y fin de `W_BODY_TRUNCATED` | 🟢 |
| 3 | Tests existentes y goldens | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `UT-FLD-09 — Fila mínima de show` en `tests/test_fields.py` (Requisitos: RF-69, AC-89, AC-48, AC-35); definición en `docs/tests/output-shape.md`, detrás de UT-FLD-07. Los mensajes se leen con `tests/show_helpers.py`:

- **.01 P.** Sin `--fields`, Apple Mail: el mensaje tiene exactamente `uid`, `subject`, `from`, `date_received`, `body_text`, `body_truncated` y `attachments`, en ese orden.
- **.02 P.** Lo mismo con el doble de Outlook.
- **.03 P.** `--fields all`: todos los campos de `SHOW_FIELDS`, en su orden.
- **.04 P.** `--fields headers`: `uid` y `headers`.
- **.05 P.** `--fields body_text`: `uid`, `body_text` y `body_truncated`.
- **.06 B.** `--fields body_truncated`: `uid` y `body_truncated`.
- **.07 P.** Cuerpo de 20.001 caracteres, sin `--fields` y con `--fields body_text`: `body_truncated: true`, 20.000 caracteres y ningún `W_BODY_TRUNCATED` en `warnings`.
- **.08 P.** `--fields attachments` sobre un mensaje con cuerpo ilegible y adjuntos: `uid` y `attachments`, sin `body_text` ni warnings del cuerpo.
- **.09 N.** `--fields subject`: `uid` y `subject`, sin `body_truncated`.

Tests que cambian: UT-SR-11.08 (sin `W_BODY_TRUNCATED`), UT-CW-06.01 (claves de `show` con `--fields all`), UT-CW-08.04 (sin `W_BODY_TRUNCATED`), UT-FLD-04 y UT-FLD-07 (AC-48 y AC-35), los goldens de `show` y cualquier otro test que espere el mensaje completo sin `--fields`. Comando: `-k ut_fld_08`.

## Documentación

Ninguna (la ayuda de `--fields` es de M04; los documentos, de M07).

## Actualizaciones de la unidad

Propón al orquestador:

- Quitar `[pendiente]` de UT-FLD-09 y `[por actualizar]` de los casos resueltos, con sus IDs.
- RC-06, RC-07, RC-25, RC-27 y RC-28 (fila mínima, fin de `W_BODY_TRUNCATED`, truncado): de `pendiente` a `implementado` cuando M07 haya puesto al día los documentos consumidores; hasta entonces, anótalo como pendiente de M07.

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_fld`, `-k ut_sr`, `-k ut_cw`, `-k test_ol_`, `-k test_tc_`, cobertura de `src/mailquery/search.py`, `git diff --check`. Búsqueda: `W_BODY_TRUNCATED` no aparece en `src/`.

## Datos crudos de evidencia

Los de la sección "Evidencia cruda" de `REGLAS.md`, más: las claves de cada golden de `show` antes y después.

## Definition of Done

- Los nueve casos de UT-FLD-09 pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `W_BODY_TRUNCATED` no aparece en `src/`.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M03-propuestas.md` y `work/M03-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M03**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | Nueve casos de UT-FLD-09. |
| 2026-11-29 | 2 | `SHOW_DEFAULT_FIELDS`, `show_message_fields` y fin de `W_BODY_TRUNCATED`. |
| 2026-11-29 | 3 | 22 tests existentes y 8 goldens con la fila mínima. |
| 2026-11-29 | 4 | Suite 1787 tests `OK (skipped=9)`; cobertura de `search.py` 89,7 %. |
