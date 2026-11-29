# M04 — Integración en el núcleo (`search`, `new`, `show`) y CLI (`--keep-quoted`)

- **Unidad:** `docs/changes/cuerpo-sin-citas.md` (contribuye).
- **Oleada / lote:** 3 / 2. **Rama del lote:** `feature/cuerpo-sin-citas-lote-2`. **Rama del milestone:** `feature/cuerpo-sin-citas-m04`, creada desde el tip de la rama del lote.
- **Commit base:** `1d2fd39` (`feature/cuerpo-sin-citas-lote-2`). **Línea base de la suite:** 1849 tests, `OK (skipped=8)`.
- **Depende de:** M02 (`strip_quoted_text`, `truncate_body`, `make_snippet`), M03 (`quote_segments`, `reply_evidence` en backends nativos), integrados en el lote 1. **Lo usan:** M05, M06.
- **ACs:** AC-97, AC-100 (flujo completo), AC-101 (flujo completo), AC-103, AC-105, AC-106, AC-107 (CLI y campos), AC-108, AC-89, AC-92.

## Objetivo

Conectar el corte de citas por defecto, `--keep-quoted`, `quoted_chars` y `body.quoted_chars` en `src/mailquery/search.py` y `src/mailquery/cli.py`, respetando la cadena del cuerpo, los topes de 20.000/60.000/200 caracteres y las señales A5/`W_HIDDEN_CONTENT`.

## Alcance

- `src/mailquery/search.py`:
  - Añadir `quoted_chars` a `SHOW_FIELDS` inmediatamente después de `body_truncated`, a la fila mínima de `show` (que hereda de `show-varios-uid`), al acoplamiento automático cuando se pide `body_text`, a `_SHOW_BODY_READ_FIELDS` y a `_SHOW_BODY_DELIVERED_FIELDS`.
  - Añadir `quoted_chars` al objeto `body` de `search` y `new`, en orden `available`, `readable`, `partial`, `truncated`, `quoted_chars`.
  - Aceptar `keep_quoted: bool = False` en `run_search`, `run_new` y `run_show`.
  - Aplicar la cadena del cuerpo: comprobar la identidad del driver (`driver in _INTERNAL_DRIVERS`, como en `src/mailquery/search.py:2290`); para drivers nativos usar `quote_segments` y `reply_evidence` del `BodyRow`, y para plugins ignorar explícitamente cualquier `quote_segments`/`reply_evidence` que devuelvan, obteniendo los segmentos con `output.plain_text_quotes(body_text)` y `reply_evidence=False` (solo cuenta el prefijo del asunto).
  - Mantener `--text` y `W_HIDDEN_CONTENT` sobre el cuerpo completo; calcular A5 (`W_EXTERNAL_LINKS`, `W_NON_ASCII_DOMAIN`, `W_LONG_URL`, `W_SCRIPT_LINK`), A4 y los topes (200 de `snippet`, 20.000 por cuerpo de `show`, 60.000 por respuesta de `show`) sobre el cuerpo cortado sin partir marcadores.
  - Garantizar `quoted_chars: 0` cuando no se quitó nada, con `--keep-quoted`, si no se corta o si el cuerpo no está disponible o no es legible.
  - `--count` y `--group-by` sin `snippet` ni `body` siguen sin leer cuerpos; el cursor de `new` avanza igual con o sin `--keep-quoted`.
- `src/mailquery/cli.py`:
  - Añadir `--keep-quoted` (`action="store_true"`) a `search`, `new` y `show` con el texto literal de "Ayuda" de la unidad; los demás comandos la rechazan con `E_USAGE`.
  - Actualizar la ayuda de `--fields` en `show` con el texto literal de "Ayuda" de la unidad.
- Actualizar tests existentes (incluidos `_SHOW_FIELDS` y los casos `OL-20` de `tests/test_outlook.py` que comparan el diccionario `body` exacto) y goldens de `tests/fixtures/expected/` afectados por `quoted_chars`, `body.quoted_chars` y el corte por defecto; añadir grupos `UT-SR-20`, `UT-FLD-10`, `UT-CW-15`, `UT-CLI-18`.

## Fuera de alcance

- Tests específicos de plugins (`UT-MD-11`) y MCP (`UT-MCP-16`) (M05).
- Documentación de usuario (`README.md`, `README.es.md`, skill, `docs/INTERFACES.md`, recetas, `threat-model.md`) (M06).

## Alcance de escritura

`src/mailquery/search.py`, `src/mailquery/cli.py`, `tests/test_search.py`, `tests/test_fields.py`, `tests/test_content_wiring.py`, `tests/test_cli.py`, `tests/test_outlook.py` (actualizaciones de `_SHOW_FIELDS` y `OL-20`), `tests/test_integration.py` (solo goldens y lecturas de `show`/`search`/`new` afectadas), `tests/fixtures/expected/*`; este archivo, `docs/plan/cuerpo-sin-citas/work/M04-handoff.md`, `docs/plan/cuerpo-sin-citas/work/M04-propuestas.md`, `docs/plan/cuerpo-sin-citas/work/M04-evidencia.md`.

## Especificación

Rangos de `docs/changes/cuerpo-sin-citas.md` en el commit `cff21c8`:

- "Lo que no cambia" y RF-93: 66-128.
- "Contrato de salida": 210-216.
- "Cadena del cuerpo": 242-244.
- "Ayuda": 246-267.
- "Ejemplos": 269-317.
- Criterios: AC-97 (358), AC-100 (364), AC-101 (366), AC-103 (370), AC-105 (379), AC-106 (381), AC-107 (383), AC-108 (385), AC-89 y AC-92 (389-390).

## Puntos de entrada en el código

Commit `cff21c8` (recolocar tras conciliación de `show-varios-uid` en fase 0):

- `src/mailquery/search.py`: `SHOW_FIELDS` (94), `_SHOW_BODY_READ_FIELDS` (124), `show_message_fields` (168), `run_search` (550), `run_new` (757), `run_show` (936), `_content_warnings` (1889), `_body_snippet` (2669), `_body_payload` (2674), `_snippet_truncated` (2684).
- `src/mailquery/cli.py`: `build_parser` (407), `_execute` (1263).

## Refactorizaciones previas

Ninguna.

## Decisiones aplicables

- **D-08.** La deuda de README/skill/INTERFACES/recetas/threat-model queda para M06; en el gate de M04 se admiten como fallos temporales esperados `test_doc_10_06_skill_lists_the_fields_of_each_command` y `test_doc_10_08_readmes_list_the_show_fields_and_the_parameter_descriptions` (`tests/test_fields.py`), que pasan a verde al integrar M06.

## Fases

**Tabla: Fases de M04**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Tests `UT-SR-20`, `UT-FLD-10`, `UT-CW-15`, `UT-CLI-18` en rojo | 🟢 |
| 2 | Cableado en `search.py` y `--keep-quoted` / ayudas en `cli.py` | 🟢 |
| 3 | Actualización de tests existentes y goldens afectados | 🟢 |
| 4 | Gates, evidencia cruda y propuestas | 🟢 |

## Tests

- Grupo nuevo `UT-SR-20 — Corte de citas en show, search y new` en `tests/test_search.py` (Requisitos: RF-93, AC-97, AC-100, AC-101, AC-103, AC-105, AC-106); en `docs/tests/search.md`:
  - **.01 P.** `show` de respuesta HTML con `divRplyFwdMsg` devuelve `Yes. [quoted text omitted: N chars]` y `quoted_chars: N`; con `--keep-quoted`, cuerpo completo y `quoted_chars: 0`.
  - **.02 P.** `search --fields snippet,body` y `new --fields snippet,body`: `snippet` sobre cuerpo cortado y `body.quoted_chars`; con `--keep-quoted`, cuerpo completo y `0`; `new` avanza el cursor igual.
  - **.03 P.** Topes: 4 respuestas con 100 chars propios + 30.000 citados caben las 4 en `show` (`body_truncated: false`); con `--keep-quoted`, entrega 3 (`body_truncated: true`) y la 4.ª va a `not_delivered[]`.
  - **.04 B.** Cuerpo no disponible/no legible da `quoted_chars: 0`; cuerpo solo cita sale completo con `quoted_chars: 0`.
  - **.05 B.** Cuerpo en `show` con 19.990 chars propios + una cita + más texto propio: `body_text` termina antes del marcador sin partirlo, `body_truncated: true` y `quoted_chars` igual a la longitud de la cita.
  - **.06 P.** Flujo completo de `AC-100` y `AC-101` en `show`: `<hr>` + bloque de cabeceras corta con prueba de respuesta y no corta sin ella; un reenvío por prefijo de asunto o marca de reenvío sale completo con `quoted_chars: 0`.
- Grupo nuevo `UT-FLD-10 — Campo quoted_chars en show y body.quoted_chars` en `tests/test_fields.py` (Requisitos: RF-69, RF-72, RF-93, AC-107, AC-89); en `docs/tests/output-shape.md`:
  - **.01 P.** `show` sin `--fields` emite `uid`, `subject`, `from`, `date_received`, `body_text`, `body_truncated`, `quoted_chars`, `attachments` en ese orden.
  - **.02 P.** `--fields body_text` da `uid`, `body_text`, `body_truncated`, `quoted_chars`; `--fields quoted_chars` da `uid`, `quoted_chars` y emite los warnings de estado del cuerpo.
  - **.03 P.** `body` en `search` y `new` tiene claves en orden `available`, `readable`, `partial`, `truncated`, `quoted_chars`.
- Grupo nuevo `UT-CW-15 — Señales A5, W_HIDDEN_CONTENT y --text con corte de citas` en `tests/test_content_wiring.py` (Requisitos: RF-55, RF-56, RF-72, RF-93, AC-105, AC-106); en `docs/tests/content-wiring.md`:
  - **.01 P.** `search --text` encuentra texto que solo está en la cita.
  - **.02 P.** Elemento oculto en la cita da el mismo conteo de `W_HIDDEN_CONTENT` con y sin `--keep-quoted`.
  - **.03 P.** Enlace externo solo en la cita no dispara `W_EXTERNAL_LINKS` sin `--keep-quoted` y sí con `--keep-quoted`.
- Grupo nuevo `UT-CLI-18 — Opción --keep-quoted y ayuda de show` en `tests/test_cli.py` (Requisitos: RF-73, RF-93, AC-108, AC-92); en `docs/tests/cli-config.md`:
  - **.01 P.** `show --help`, `search --help` y `new --help` muestran el texto literal de `--keep-quoted`; `show --help` muestra el de `--fields`.
  - **.02 N.** `--keep-quoted` en `mailboxes`, `doctor`, `attachment` y `mcp` devuelve `E_USAGE`.

Comando: `-k ut_sr_19 -k ut_fld_10 -k ut_cw_15 -k ut_cli_18`.

## Documentación

Solo textos de ayuda de la CLI en `cli.py` (el resto es de M06).

## Actualizaciones de la unidad

Propón al orquestador quitar `[pendiente]` de `UT-SR-20`, `UT-FLD-10`, `UT-CW-15`, `UT-CLI-18` y `[por actualizar]` de los casos existentes resueltos, y pasar a `implementado` las filas RC de núcleo/CLI que correspondan.

## Gates

Los de `REGLAS.md`: suite completa, `-k ut_sr_19 -k ut_fld_10 -k ut_cw_15 -k ut_cli_18`, `-k test_tc_03`, cobertura de `src/mailquery/search.py` y `src/mailquery/cli.py`, `git diff --check`.

## Datos crudos de evidencia

Los de `REGLAS.md`, más la lista de goldens regenerados y el motivo de cada cambio.

## Definition of Done

- Todos los casos nuevos pasan solos y en la suite.
- La suite completa no tiene fallos nuevos frente a la línea base (salvo `DOC-10.06` y `DOC-10.08` admitidos por D-08 hasta M06).
- `git diff --stat` solo muestra archivos del alcance de escritura.
- Ningún comentario de `src/` cita IDs ni documentos.
- Fases en 🟢; `work/M04-propuestas.md` y `work/M04-evidencia.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M04**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1–4 | Grupos nuevos verdes solos; suite 1886 tests con los 3 fallos de documentación que D-08 admite; evidencia en `work/M04-evidencia.md`. |
