# Decisiones, riesgos y respuestas del dueño — warnings-costly-scan-grouping

## Decisiones abiertas

- **D-02 (no bloquea).** La sección "Documentos consumidores" de `docs/changes/warnings-costly-scan-grouping.md` lista `docs/tests/output.md`, pero ese archivo no existe en el repositorio: el catálogo real del prefijo `UT-OUT` es `docs/tests/log-output.md` (y `docs/tests/output-shape.md` cubre `UT-FLD`/`UT-MBX`). Al aprobar o actualizar la unidad conviene corregir esa referencia a `docs/tests/log-output.md`.

## Decisiones aplicadas

- **D-01 (resuelto 2026-12-02).** `docs/changes/warnings-costly-scan-grouping.md` aprobada por Ariel Salazar Hinojosa (2026-12-02) con IDs definitivos `RF-99…RF-100`, `AC-140…AC-145` sustituidos en la unidad y en los archivos del plan.

- **D-03.** Crear el nuevo módulo `src/mailquery/warnings.py` para alojar constantes y lógica de `W_COSTLY_SCAN`, `assemble_search_warnings()` y `group_warnings()`, y mantener `src/mailquery/output.py` (1.931 líneas totales en `4dcb1a4`) y `src/mailquery/search.py` (3.507 líneas totales en `4dcb1a4`) sin incremento de líneas, cumpliendo los topes duros de `CLAUDE.md` para archivos legados por encima de 800 líneas.
- **D-04.** Colocar todos los tests nuevos en archivos nuevos (`tests/test_warnings.py`, `tests/test_warnings_search.py`, `tests/test_warnings_docs.py`, `tests/test_warnings_integration.py`) para no hacer crecer archivos de test legados que ya superan las 1.050 líneas (`tests/test_search.py`, `tests/test_mcp_server.py`, `tests/test_integration.py`, `tests/test_cli.py`).
- **D-05.** Para `W_ATTACHMENT_ACTIVE_CONTENT`, el emisor actual en `cli.py` genera `W_ATTACHMENT_ACTIVE_CONTENT: attachment {index} contains {kind} in {uid}` sin incluir `sanitized_name`. Como `build_success_envelope(command, payload)` recibe `payload["attachments"]` (con `index` y `sanitized_name`), `group_warnings()` resolverá `sanitized_name` a partir de `payload.get("attachments")` al agrupar `N >= 2` ocurrencias (manteniendo el texto individual intacto para `N == 1`, y usando `attachment <index>` como respaldo si el índice no está presente).
- **D-06.** `W_COSTLY_SCAN` se inserta en `search.py` (mediante `assemble_search_warnings()` de `warnings.py`) después de los warnings de alcance y `W_RESULTS_TRUNCATED`, y antes de los warnings de cuerpo/contenido (`scan_warnings` de `_scan_bodies`, `body_warnings`, `row_warnings` y `group_warnings`), cumpliendo RF-99 incluso cuando `--fields snippet`/`body` entrega warnings de lectura de cuerpo.
- **D-07.** No se modifica `.github/workflows/tests.yml`: ya cumple CI solo en PR/push a `develop`, `concurrency: cancel-in-progress: true` y `timeout-minutes` ajustados.
- **D-08.** Regla de extracción de `<motivo>` en `W_BODY_UNREADABLE` y `W_EMLX_CORRUPT` al agrupar `N >= 2` ocurrencias (`<uid> (<motivo>)`):
  - Si el detalle termina en ` in <uid>` (p. ej. S/MIME o avisos de `emlx.py` sufijados por `_message_warning_uid`), `<motivo>` es el texto previo a ` in <uid>`.
  - Si el detalle incrusta `for uid <uid>` (p. ej. `apple_mail.py` u `outlook.py`: `the Outlook item for uid outlook:a1 cannot be opened` o `no mailbox information for uid apple_mail:1`), se extrae `<uid>` tras `for uid ` y `<motivo>` se obtiene quitando `for uid <uid>` y colapsando espacios múltiples (`the Outlook item cannot be opened`, `no mailbox information`).
- **D-09.** Por indicación del dueño (2026-12-02), M05 incrementa la pre-release alpha de `3.0.0a5` a `3.0.0a6` editando únicamente `__version__` en `src/mailquery/__init__.py` (`docs/changes/PROTOCOLO.md` §Pre-release: no lleva unidad de cambio y no modifica PRD ni documentos consumidores).

## Riesgos

- **R-01. Regresiones en tests existentes que esperan warnings repetidos sin agrupar.** Al activar la agrupación en `build_success_envelope()` (M02), tests previos que verificaban dos o más entradas separadas del mismo código en una misma respuesta (p. ej. `UT-ACT-05` en `tests/test_active_content.py` con dos `W_ATTACHMENT_ACTIVE_CONTENT`, o tests multi-mensaje en `tests/test_content_wiring.py` / `tests/test_outlook.py`) fallarán hasta actualizar sus aserciones. Mitigación: M02 se dedica exclusivamente a la conexión en `output.py` y al ajuste de hasta 5 archivos de test legados; si algún otro archivo fallara, M02 entrega fuera de alcance al orquestador según `CLAUDE.md`.
- **R-02. Crecimiento accidental de archivos legados (`output.py`, `search.py`, tests > 1.050 líneas).** Mitigación: la puerta de cada milestone verifica el conteo exacto de líneas (incluyendo líneas en blanco) antes y después del diff para asegurar crecimiento ≤ 0 en archivos legados.
- **R-03. Smoke tests de Outlook fallando en el host Windows si classic Outlook está cerrado.** En la línea base (`4dcb1a4`), `tests/test_smoke.py` devuelve `E_OUTLOOK_NOT_RUNNING` cuando Outlook no está abierto. Mitigación: registrar el entorno del host en la línea base de cada brief y verificar cero fallos fuera de `test_smoke.py` en la puerta local (y matriz completa en CI).
- **R-04. Fallo local de `test_tc_06_02` tras subir `__version__` a `3.0.0a6` si el host tiene una distribución previa instalada.** `tests/test_packaging.py` (`test_tc_06_02_version_matches_metadata_and_entry_points_resolve`) compara `importlib.metadata.version("mailquery")` con `mailquery.__version__` cuando hay un paquete instalado en el intérprete. Mitigación: documentarlo como fallo conocido local en M05 (pasando el resto de `tests.test_packaging`) y validarlo en CI donde `mailquery` no está preinstalado.

## Respuestas del dueño

- **2026-12-02 — Incremento de versión alpha:** añadir al plan un incremento de versión pre-release alpha (`3.0.0a5` → `3.0.0a6` en `src/mailquery/__init__.py`, asignado a M05, D-09).
- **2026-12-02 — Aprobación de unidad y confirmación de plan:** Ariel Salazar Hinojosa aprueba `docs/changes/warnings-costly-scan-grouping.md` (`RF-99…RF-100`, `AC-140…AC-145`) y confirma la aprobación del plan `docs/plan/warnings-costly-scan-grouping/` sin corrida adicional de `--check`.
