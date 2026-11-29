# M02 — Motor de corte, marcadores, A2 por segmento y truncado seguro

- **Unidad:** `docs/changes/cuerpo-sin-citas.md` (contribuye).
- **Oleada / lote:** 2 / 1. **Rama del lote:** `feature/cuerpo-sin-citas-lote-1`. **Rama del milestone:** `feature/cuerpo-sin-citas-m02`, creada desde el tip de la rama del lote.
- **Commit base:** `698424d` (`feature/cuerpo-sin-citas-lote-1`). **Línea base de la suite:** 1849 tests, `OK (skipped=8)`.
- **Depende de:** M01 (`QuoteSegment`, `HtmlText.segments`, `plain_text_quotes`, `classify_subject_prefix`), integrado en el lote 1. **Lo usan:** M04.
- **ACs:** AC-97 (A2 `U+200B`, cita vacía, `--keep-quoted`), AC-98 (marcadores, `N=1`, sin prueba), AC-100 (`<hr>` sin prueba + `gmail_quote`), AC-101 (decisión de reenvío), AC-102 (múltiples separadores y envolventes tras separador), AC-103 (sin texto propio), AC-104 (corte en texto plano: marcador en línea propia, intercalado y sin prueba), AC-106 (truncado sin partir marcador).

## Objetivo

Implementar en `src/mailquery/output.py` la función pura de corte de citas sobre `QuoteSegment` (con A2 por segmento, marcadores, fusión de citas seguidas y reglas de reenvío/sin texto propio) y el truncado que nunca parte un marcador en `make_snippet` y en el truncado de cuerpo.

## Alcance

- Añadir `StrippedBody(NamedTuple)` (`text: str`, `quoted_chars: int`) y `strip_quoted_text(segments: Sequence[QuoteSegment], *, reply_evidence: bool, subject: str, keep_quoted: bool) -> StrippedBody` (o firma equivalente limpia, sin requerir flag `is_html` en `BodyRow`):
  - Si `keep_quoted` o `segments` vacío: aplica A2 al texto completo y devuelve `quoted_chars=0`.
  - Prueba de respuesta efectiva: `reply_evidence or classify_subject_prefix(subject) == "reply"`.
  - Clasificación de segmentos: con prueba, se quitan `wrap`, `plain_wrap` y todo desde el primer `cut` hasta el final; sin prueba, solo `wrap` (`plain_wrap` y `cut` pasan a texto propio).
  - Reenvío: si `classify_subject_prefix(subject) == "forward"`, o algún segmento que queda como texto propio tiene `forward_mark=True`, o algún `wrap` que no va detrás de un `cut` activo tiene `forward_mark=True` ⇒ no se corta (`quoted_chars=0`, A2 al cuerpo completo).
  - Sin texto propio: si los segmentos de texto propio (tras A2) son vacíos o solo espacio en blanco ⇒ no se corta (`quoted_chars=0`).
  - A2 por segmento: aplicar `sanitize_text` por separado a cada cita y a cada tramo propio. Recortar espacio en los bordes de cada cita tras A2 sin duplicarlo en el vecino; si una cita queda vacía tras A2, omitirla sin marcador (`quoted_chars` no suma) y, cuando el segmento no es `plain_wrap` y el espacio adyacente es espacio horizontal sin `\n` (caso HTML), retirar el espacio separador sobrante para no dejar espacios al principio, al final ni duplicados.
  - Fusión de citas seguidas separadas solo por espacio en blanco (ese espacio cuenta en `N`).
  - Sustitución de cada cita quitada (`N >= 1`) por `[quoted text omitted: N chars]` (también `N=1`), con espacio antes/después si el carácter contiguo no es espacio (ese espacio no cuenta en `N`). En texto plano el marcador queda en línea propia. El marcador no pasa por A2 ni por A4.
  - `quoted_chars` es la suma de todos los `N` quitados.
- Implementar truncado seguro frente a marcadores: `truncate_body(text: str, max_chars: int) -> tuple[str, bool]` y actualizar `make_snippet` para que si `max_chars` cae dentro de `[quoted text omitted: N chars]`, el corte se haga justo antes del marcador (y `make_snippet` conserve su `…` final sin superar `max_chars`).
- Grupo de tests `UT-CNT-12` en `tests/test_content.py`.

## Fuera de alcance

- Reconocimiento de marcas HTML y texto plano (M01).
- Backends nativos (M03) y cableado en `search.py` / `cli.py` (M04).

## Alcance de escritura

`src/mailquery/output.py`, `tests/test_content.py`; este archivo, `docs/plan/cuerpo-sin-citas/work/M02-handoff.md`, `docs/plan/cuerpo-sin-citas/work/M02-propuestas.md`, `docs/plan/cuerpo-sin-citas/work/M02-evidencia.md`.

## Especificación

Rangos de `docs/changes/cuerpo-sin-citas.md` en el commit `cff21c8`:

- RF-93 (reglas de decisión, reenvío, sin texto propio, marcador, límites, citas seguidas, espacio junto al marcador, A2 por segmento, marcador entero): 92-121.
- "Contrato del driver" (decisión del núcleo): 235.
- Criterios: AC-97 (358), AC-98 (360), AC-100 (364), AC-101 (366), AC-102 (368), AC-103 (370), AC-104 (372-377), AC-106 (381).

## Puntos de entrada en el código

Commit `cff21c8` (más lo añadido por M01 en `output.py`):

- `src/mailquery/output.py`: `sanitize_text` (61), `make_snippet` (348-365), `render_urls` (712), `QuoteSegment` y `classify_subject_prefix` (de M01).
- `tests/test_content.py`: pruebas de `sanitize_text` y `make_snippet`.

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-05.** El motor de corte y el truncado seguro viven en `output.py` para mantenerse puros y reutilizables desde `search.py`.

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Tests de `UT-CNT-12` en rojo | 🟢 |
| 2 | `strip_quoted_text` y A2 por segmento en `output.py` | 🟢 |
| 3 | Truncado seguro de marcadores (`truncate_body` y `make_snippet`) | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

Grupo nuevo `UT-CNT-12 — Motor de corte, marcadores y truncado seguro` en `tests/test_content.py` (Requisitos: RF-93, AC-97, AC-98, AC-100, AC-101, AC-102, AC-103, AC-104, AC-106); definición en `docs/tests/content.md`, detrás de `UT-CNT-11`:

- **.01 P.** `U+200B` dentro de una cita no cuenta en `N`; una cita que solo tiene `U+200B` se omite sin marcador, da `quoted_chars: 0` y en HTML no deja espacios sobrantes; `--keep-quoted` devuelve cuerpo completo con `quoted_chars: 0`.
- **.02 P.** Dos citas separadas por texto propio dejan dos marcadores y suman sus `N`; dos citas seguidas separadas solo por espacio se funden en un marcador incluyendo ese espacio en `N`; cita de 1 carácter deja `[quoted text omitted: 1 chars]`.
- **.03 P.** Sin prueba de respuesta, `<hr>` (`cut`) + texto + `gmail_quote` (`wrap`) conserva el `<hr>` y quita solo el `wrap`; con prueba, primer `cut` quita hasta el final (incluyendo `wrap` y segundo `cut` posteriores).
- **.04 P.** Reenvío por prefijo de asunto, por `forward_mark` en `own` o al inicio de `wrap` (sin `cut` previo) no corta (`quoted_chars: 0`); `RE: FW:` y `forward_mark` tras `cut` activo sí cortan.
- **.05 B.** Cuerpo solo cita o solo espacio propio sale completo (`quoted_chars: 0`).
- **.06 B.** Truncado a 20.000 y `make_snippet` a 200 cuando el límite cae dentro de `[quoted text omitted: N chars]`: cortan justo antes del marcador (`snippet` termina con `…` sin pasar de 200).
- **.07 P.** Corte de texto plano sobre la salida de `plain_text_quotes`: bloque `>` con atribución previa deja el marcador en una línea propia; respuesta intercalada entre dos bloques `>` conserva el texto propio en medio con sus marcadores; el mismo cuerpo sin prueba de respuesta sale completo con `quoted_chars: 0`.

Comando: `-k ut_cnt_12`.

## Documentación

Ninguna (M06).

## Actualizaciones de la unidad

Propón al orquestador quitar `[pendiente]` de `UT-CNT-12` en `docs/tests/`.

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_cnt_12`, `-k ut_cnt`, cobertura de `src/mailquery/output.py`, `git diff --check`.

## Datos crudos de evidencia

Los de `REGLAS.md`.

## Definition of Done

- Los siete casos de `UT-CNT-12` pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base.
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M02-propuestas.md` y `work/M02-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M02**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1–4 | `UT-CNT-12` verde solo; `-k ut_cnt` 91 verdes; evidencia en `work/M02-evidencia.md`. |
