# M01 — Primitivas de marcado de citas en HTML y texto plano

- **Unidad:** `docs/changes/cuerpo-sin-citas.md` (contribuye).
- **Oleada / lote:** 1 / 1. **Rama del lote:** `feature/cuerpo-sin-citas-lote-1`. **Rama del milestone:** `feature/cuerpo-sin-citas-m01`, creada desde el tip de la rama del lote.
- **Commit base:** `d090751` (`feature/cuerpo-sin-citas-lote-1`). **Línea base de la suite:** `develop` en `c96132a`, 1849 tests, `OK (skipped=8)`.
- **Depende de:** ninguno. **Lo usan:** M02, M03.
- **ACs:** AC-98 (marcas envolventes HTML), AC-99 (Outlook escritorio), AC-100 (`<hr>` y elemento oculto), AC-101 (marcas de reenvío y prefijos de asunto), AC-102 (marcas anidadas y múltiples separadores), AC-104 (marcas de texto plano).

## Objetivo

Añadir a `src/mailquery/output.py` `QuoteSegment`, los segmentos en `HtmlText` y `html_body_to_text`, `plain_text_quotes` y el clasificador de prefijos de asunto, cumpliendo la invariante de concatenación exacta con `body_text`.

## Alcance

- Definir `QuoteSegment(NamedTuple | dataclass frozen)`: `text: str`, `kind: Literal["own", "wrap", "plain_wrap", "cut"]`, `forward_mark: bool = False`.
- Extender `HtmlText` con `segments: tuple[QuoteSegment, ...]` (con valor por defecto `()` si hace falta para no romper llamadas directas existentes, garantizando que `html_body_to_text` siempre la rellena y `"".join(s.text for s in result.segments) == result.text`).
- Reconocer en `_BodyTextExtractor` (tras `_inline_styles`):
  - Envolventes HTML (`wrap`): `<blockquote type="cite">`, `<div class="moz-cite-prefix">` (unido al `<blockquote type="cite">` que le sigue con solo espacio en blanco), `<div class="gmail_quote">`, `<div class="yahoo_quoted">`, `<blockquote class="protonmail_quote">`, `<div id="mail-editor-reference-message-container">`, `<div class="ms-outlook-mobile-reference-message">`, línea de atribución (1-2 líneas) justo delante de una envolvente con solo espacio en blanco. Ignorar `<blockquote>` sin atributos. Aceptar clases múltiples y prefijo `x_` en `id`/`class`.
  - Separadores HTML (`cut`): `<div id="divRplyFwdMsg">` (o `x_divRplyFwdMsg`), `<div>` con `style` `border:none` y `border-top` conteniendo `solid` (sin distinguir mayúsculas, espacios ni `!important`) cuyo contenido visible empieza con bloque de cabeceras, y `<hr>` seguido de bloque de cabeceras.
  - Solo texto visible (elementos omitidos por A3 no cuentan como marca ni para cabeceras/atribución). Marcas dentro de envolventes no producen segmento propio. Límites: segmentos no `own` empiezan y terminan en carácter no espacio; espacio delimitador va en `own`.
  - `forward_mark`: `True` en `own`/`cut` si alguna línea visible (antes de colapsar espacios en HTML) es marca de reenvío; en `wrap` si su primera línea visible no vacía lo es; en `plain_wrap` siempre `False`.
- Implementar `plain_text_quotes(text: str) -> tuple[QuoteSegment, ...]`:
  - Líneas `>` (`plain_wrap`) con atribución opcional previa (1-2 líneas y como mucho 1 línea en blanco).
  - Separadores (`cut`): atribución (1-2 líneas sin `>` detrás) en los 6 idiomas, `-----Original Message-----` y sus variantes/traducciones, línea de 32 `_` seguida de bloque de cabeceras (aceptando `*From:*`).
  - Bloques de cabeceras (≥3 líneas seguidas en los 6 idiomas, primera remitente, opcional `Cc:`) y marcas de reenvío (Gmail y Apple Mail en los 6 idiomas).
- Implementar clasificación del primer prefijo del asunto (`classify_subject_prefix(subject: str) -> Literal["reply", "forward", None]`): quita espacio inicial y etiquetas `[...]` iniciales, acepta espacio antes de `:` y contador `[N]`, distingue prefijos de respuesta (`RE:`, `AW:`, `R:`, `RIF:`, `RES:`) y de reenvío (`FW:`, `FWD:`, `RV:`, `TR:`, `WG:`, `I:`, `ENC:`).
- Añadir fixtures anonimizados en `tests/fixtures/quotes/` y grupos `UT-CNT-10` y `UT-CNT-11`.

## Fuera de alcance

- Decisión de corte, marcadores `[quoted text omitted: N chars]`, A2 por segmento y truncado seguro (M02).
- Backends nativos (`emlx.py`, `apple_mail.py`, `outlook.py`, `base.py`) (M03).
- `search.py`, `cli.py`, `mcp_server.py` (M04, M05).

## Alcance de escritura

`src/mailquery/output.py`, `tests/test_content.py`, `tests/fixtures/quotes/*` (nuevos); este archivo, `docs/plan/cuerpo-sin-citas/work/M01-handoff.md`, `docs/plan/cuerpo-sin-citas/work/M01-propuestas.md`, `docs/plan/cuerpo-sin-citas/work/M01-evidencia.md`.

## Especificación

Rangos de `docs/changes/cuerpo-sin-citas.md` en el commit `cff21c8`:

- RF-93 (condiciones de marcas y visibilidad): 91-101.
- ADR-52: 132-137.
- "Formatos de cita" completo (envolventes HTML, separadores HTML, texto plano, bloque de cabeceras, marcas de reenvío, prefijos del asunto, reglas comunes): 139-200.
- "Contrato del driver" (reglas de segmentos y firmas de `output.py`): 219-240.
- Criterios: AC-98 (360), AC-99 (362), AC-100 (364), AC-101 (366), AC-102 (368), AC-104 (372-377).

## Puntos de entrada en el código

Commit `cff21c8`; si la línea se movió, búscala por el nombre:

- `src/mailquery/output.py`: `HtmlText` (167), `_inline_styles` (192), `_declares_hidden` (222), `_hides_element` (241), `_BodyTextExtractor` (252-318), `html_body_to_text` (321-340).
- `tests/test_content.py`: pruebas de `html_body_to_text` y `css_inline`.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-05.** El marcado de segmentos va en M01; el corte y los marcadores en M02.
- **D-07.** Los tests usan fixtures anonimizados que reproducen los clientes y los 6 idiomas sin datos reales.

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Fixtures anonimizados y tests `UT-CNT-10` y `UT-CNT-11` en rojo | 🟢 |
| 2 | `QuoteSegment`, `HtmlText.segments` y marcado HTML en `output.py` | 🟢 |
| 3 | `plain_text_quotes` y `classify_subject_prefix` en `output.py` | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

En `tests/test_content.py` (definiciones en `docs/tests/content.md`, detrás de `UT-CNT-09`):

- Grupo nuevo `UT-CNT-10 — Marcado de citas y reenvíos en HTML` (Requisitos: RF-93, ADR-52, AC-98, AC-99, AC-100, AC-101, AC-102):
  - **.01 P.** Todas las envolventes HTML (`blockquote[type=cite]`, `gmail_quote` con múltiples clases, `x_gmail_quote`, `yahoo_quoted`, `protonmail_quote`, `mail-editor-reference-message-container`, `ms-outlook-mobile-reference-message`, `moz-cite-prefix` + `blockquote[type=cite]`, atribución previa a envolvente) producen `wrap` e invariante `"".join == text`.
  - **.02 N.** `<blockquote>` sin atributos queda como `own`.
  - **.03 P.** Separadores HTML: `divRplyFwdMsg`, `x_divRplyFwdMsg`, Outlook escritorio (`border:none;border-top:solid #E1E1E1 1.0pt` con cabeceras ES/PT y tras `<style>` inline), `<hr>` + cabeceras producen `cut`; Outlook escritorio o `<hr>` sin bloque de cabeceras quedan como `own`.
  - **.04 N.** `<hr>` + cabeceras dentro de `display:none` no produce `cut` (texto oculto).
  - **.05 P.** Marcas anidadas (`mail-editor-reference-message-container` con `divRplyFwdMsg` dentro) producen un único `wrap`.
  - **.06 P.** `forward_mark=True` en `own`/`cut` y al inicio de `wrap` (Gmail y Apple Mail, 6 idiomas); `False` cuando aparece tras atribución dentro de `wrap`.
- Grupo nuevo `UT-CNT-11 — Marcado de citas en texto plano y prefijos de asunto` (Requisitos: RF-93, ADR-52, AC-100, AC-101, AC-102, AC-104):
  - **.01 P.** `plain_text_quotes`: atribución en 2 líneas + línea en blanco + `>` produce `plain_wrap`; respuesta intercalada entre dos bloques `>` conserva `own` en medio; invariante `"".join == text`.
  - **.02 P.** Separadores de texto plano: `-----Original Message-----` y sus 6 traducciones, atribución en 1-2 líneas sin `>` en los 6 idiomas, 32 `_` + bloque de cabeceras (`*De:*`, `Envoyé :`, `À :`, `Objet :`) producen `cut`; 32 `_` sin cabeceras queda `own`.
  - **.03 P.** Marcas de reenvío en texto plano (Gmail y Apple Mail, 6 idiomas) marcan `forward_mark=True`.
  - **.04 P.** `classify_subject_prefix`: todos los prefijos de respuesta y reenvío, `[EXT] RE:`, `RE :`, `RE[2]:`, `RE: FW: Contrato` (cuenta solo el primero → `reply`), asunto sin prefijo → `None`.

Comando: `-k ut_cnt_10 -k ut_cnt_11`.

## Documentación

Ninguna (M06).

## Actualizaciones de la unidad

Propón al orquestador quitar `[pendiente]` de `UT-CNT-10` y `UT-CNT-11` en `docs/tests/`.

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_cnt_10 -k ut_cnt_11`, `-k ut_cnt`, cobertura de `src/mailquery/output.py`, `git diff --check`.

## Datos crudos de evidencia

Los de `REGLAS.md`, más la lista de fixtures anonimizados creados en `tests/fixtures/quotes/`.

## Definition of Done

- Todos los casos de `UT-CNT-10` y `UT-CNT-11` pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M01-propuestas.md` y `work/M01-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M01**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1–4 | `UT-CNT-10` y `UT-CNT-11` verdes solos; suite 1859 tests, `OK`; evidencia en `work/M01-evidencia.md`. |
