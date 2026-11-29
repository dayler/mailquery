# M03 — Segmentos y pruebas de respuesta en Apple Mail y Outlook

- **Unidad:** `docs/changes/cuerpo-sin-citas.md` (contribuye).
- **Oleada / lote:** 2 / 1. **Rama del lote:** `feature/cuerpo-sin-citas-lote-1`. **Rama del milestone:** `feature/cuerpo-sin-citas-m03`, creada desde el tip de la rama del lote.
- **Commit base:** (lo da el orquestador al lanzar; cópialo aquí en tu primer commit). **Línea base de la suite:** (la da el orquestador al lanzar, con fallos y saltos conocidos; cópiala aquí).
- **Depende de:** M01 (`QuoteSegment`, `HtmlText.segments`, `plain_text_quotes`), integrado en el lote 1. **Lo usan:** M04.
- **ACs:** AC-97 (extracción en macOS y Windows), AC-100 (`In-Reply-To`, `References`, `PR_IN_REPLY_TO_ID`, `PR_INTERNET_REFERENCES`, `PR_CONVERSATION_INDEX` 27 vs 22 bytes).

## Objetivo

Extender `BodyRow` con las claves opcionales `quote_segments` y `reply_evidence` y hacer que Apple Mail (`emlx.py`, `apple_mail.py`) y Outlook (`outlook.py` y su doble) las entreguen en la misma lectura del cuerpo.

## Alcance

- `src/mailquery/backends/base.py`: añadir a `BodyRow` `quote_segments: NotRequired[tuple[QuoteSegment, ...]]` y `reply_evidence: NotRequired[bool]`.
- `src/mailquery/emlx.py` y `src/mailquery/backends/apple_mail.py`:
  - `EmlxMessage` añade `quote_segments: tuple[QuoteSegment, ...]` y `reply_evidence: bool`.
  - `_extract_body_text`: para HTML multiparte, concatena los segmentos de cada parte no vacía uniendo partes con `QuoteSegment("\n", "own")`; para texto plano, obtiene los segmentos con `plain_text_quotes` de cada parte (uniendo partes con `QuoteSegment("\n", "own")`). Se mantiene la invariante `"".join(s.text for s in quote_segments) == body_text`.
  - `reply_evidence`: `True` si el `.emlx` tiene cabecera `In-Reply-To` o `References` no vacía.
  - `AppleMailBackend.load_body` propaga `quote_segments` y `reply_evidence` al `BodyRow`.
- `src/mailquery/backends/outlook.py` y `tests/fakes/outlook.py`:
  - Añadir constantes `PR_IN_REPLY_TO_ID`, `PR_INTERNET_REFERENCES`, `PR_CONVERSATION_INDEX` (D-06).
  - En `_item_text`: devolver también `quote_segments` (desde `html_body_to_text` si es HTML o `plain_text_quotes` si es texto plano).
  - En `_load_body`: leer las tres propiedades MAPI vía `_get_property(item.PropertyAccessor, ...)` en el mismo ítem abierto; `reply_evidence` es `True` si `PR_IN_REPLY_TO_ID` o `PR_INTERNET_REFERENCES` tiene valor no vacío, o si `PR_CONVERSATION_INDEX` tiene más de 22 bytes (`== 22` ⇒ `False`). Propagar ambos campos en `_body(...)`.
  - Actualizar el doble de `tests/fakes/outlook.py` para soportar esas tres propiedades MAPI en ítems de prueba.
- Grupos de tests `UT-BOD-06` y `OL-40`.

## Fuera de alcance

- Corte de citas y cálculo de `quoted_chars` en `search.py` (M04).
- Plugins y servidor MCP (M05).
- Cambios en `outlook_com.py` (no se toca la whitelist COM, D-06).

## Alcance de escritura

`src/mailquery/backends/base.py`, `src/mailquery/emlx.py`, `src/mailquery/backends/apple_mail.py`, `src/mailquery/backends/outlook.py`, `tests/fakes/outlook.py`, `tests/test_body_sources.py`, `tests/test_emlx.py`, `tests/test_outlook.py`; este archivo, `docs/plan/cuerpo-sin-citas/work/M03-handoff.md`, `docs/plan/cuerpo-sin-citas/work/M03-propuestas.md`, `docs/plan/cuerpo-sin-citas/work/M03-evidencia.md`.

## Especificación

Rangos de `docs/changes/cuerpo-sin-citas.md` en el commit `cff21c8`:

- "Pruebas de respuesta": 202-208.
- "Contrato del driver" (`BodyRow`, reglas de partes y segmentos): 217-236.
- Criterios: AC-97 (358), AC-100 (364).

## Puntos de entrada en el código

Commit `cff21c8`:

- `src/mailquery/backends/base.py`: `BodyRow` (149-170).
- `src/mailquery/emlx.py`: `EmlxMessage` (55), `_extract_body_text` (444-476).
- `src/mailquery/backends/apple_mail.py`: `load_body` (293-335).
- `src/mailquery/backends/outlook.py`: constantes `PR_*` (106-126), `_load_body` (1218-1265), `_item_text` (2092-2120), `_body` (2168-2193).

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-06.** `PR_IN_REPLY_TO_ID`, `PR_INTERNET_REFERENCES` y `PR_CONVERSATION_INDEX` se leen vía `PropertyAccessor.GetProperty` dentro de `_load_body`, sin tocar `outlook_com.py`. `PR_CONVERSATION_INDEX` cuenta como respuesta solo cuando su longitud en bytes es `> 22`.

## Fases

**Tabla: Fases de M03**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Tests `UT-BOD-06` y `OL-40` en rojo | ⚪ |
| 2 | `BodyRow`, `emlx.py` y `apple_mail.py` | ⚪ |
| 3 | `outlook.py` y `tests/fakes/outlook.py` | ⚪ |
| 4 | Gates, evidencia cruda y propuestas | ⚪ |

## Tests

- Grupo nuevo `UT-BOD-06 — Segmentos de cita y pruebas de respuesta en Apple Mail` en `tests/test_body_sources.py` (Requisitos: RF-93, ADR-52, AC-97, AC-100); definición en `docs/tests/content.md`, detrás de `UT-BOD-05`:
  - **.01 P.** `.emlx` HTML con `divRplyFwdMsg` entrega `quote_segments` cuya concatenación iguala `body_text`; multiparte HTML une partes con `QuoteSegment("\n", "own")`.
  - **.02 P.** `.emlx` texto plano entrega `quote_segments` de `plain_text_quotes`.
  - **.03 P.** `reply_evidence=True` con `In-Reply-To` solo, con `References` solo, y `False` sin ninguno (o vacíos/espacios).
- Grupo nuevo `OL-40 — Segmentos de cita y pruebas de respuesta en Outlook` en `tests/test_outlook.py` (Requisitos: RF-93, ADR-52, AC-97, AC-100); definición en `docs/tests/outlook-runtime.md`, detrás de `OL-39` (o el último libre en fase 0):
  - **.01 P.** Ítem HTML con `divRplyFwdMsg` y texto plano con `>` entregan `quote_segments` con invariante de concatenación.
  - **.02 P.** `reply_evidence=True` con `PR_IN_REPLY_TO_ID`, con `PR_INTERNET_REFERENCES`, y con `PR_CONVERSATION_INDEX` de 27 bytes.
  - **.03 B.** `PR_CONVERSATION_INDEX` de 22 bytes (sin las otras dos propiedades) da `reply_evidence=False`; ítem sin ninguna de las tres da `False`.

Comando: `-k ut_bod_06 -k ol_40`.

## Documentación

Ninguna (M06).

## Actualizaciones de la unidad

Propón al orquestador quitar `[pendiente]` de `UT-BOD-06` y `OL-40` en `docs/tests/`.

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_bod_06 -k ol_40`, cobertura de `src/mailquery/emlx.py`, `src/mailquery/backends/apple_mail.py` y `src/mailquery/backends/outlook.py`, `git diff --check`.

## Datos crudos de evidencia

Los de `REGLAS.md`.

## Definition of Done

- Todos los casos de `UT-BOD-06` y `OL-40` pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M03-propuestas.md` y `work/M03-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M03**

| Fecha | Fase | Nota |
|---|---|---|
