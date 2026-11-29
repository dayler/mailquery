# Decisiones, riesgos y respuestas del dueño — filtros-de-exclusion

## Decisiones abiertas

- **D-01 (bloquea la fase 0). Dependencias declaradas aún no conciliadas.** La unidad `docs/changes/filtros-de-exclusion.md` está `aprobado` por el dueño (2026-11-28), confirmada en `develop` (`cff21c8`), con IDs finales (`RF-95`, `AC-117`…`AC-122`) y sin preguntas abiertas, pero sus cinco dependencias declaradas (`show-varios-uid`, `cuerpo-sin-citas`, `salida-compacta`, `tope-de-bytes`, `agrupar-por-conversacion`) siguen en estado `aprobado` y no están `conciliado` en `develop`. En particular, `--max-bytes` (probado en AC-119) llega con `tope-de-bytes`, y las anclas de conciliación RC-01, RC-04, RC-09, RC-10 y RC-11 dependen de esas cinco unidades. Por tanto, la fase 0 queda 🔴 hasta que las cinco dependencias estén conciliadas en `develop` (o hasta que el dueño ordene una excepción explícita).

## Decisiones aplicadas

- **D-02. Versión del paquete.** `src/mailquery/__init__.py` no cambia: ya anuncia `3.0.0a4` y la unidad es `3.0.0 (menor)`.
- **D-03. Workflow de CI.** `.github/workflows/tests.yml` no cambia: ya corre solo en PR y en push a `develop`, con `cancel-in-progress: true` y tiempos límite de 20 y 15 minutos.
- **D-04. Semántica de `--not-subject` frente a `--subject`.** En `--subject`, repetir la opción es AND y los términos de todos los valores se pueden aplanar con `_filter_terms(..., split=True)`. En `--not-subject`, cada valor es un grupo AND de términos separados por espacios y repetir la opción descarta si coincide **cualquier** valor (OR entre valores, AND dentro de cada valor). Por eso `src/mailquery/search.py` conserva cada valor de `filters.not_subject` como una tupla de términos saneados con A2 y descartando valores vacíos; una fila se excluye si `any(_matches_all_terms(group, row["subject"]) for group in not_subject_groups)`. En `--not-from`, cada valor saneado y no vacío es un patrón único y se excluye si `any(matches(term, _sender_haystack(row)) for term in not_from_terms)`.
- **D-05. Epílogo de `search --help`.** `_SEARCH_EPILOG` (`src/mailquery/cli.py:218-233`) hoy dice `"Repeating a flag is AND too. An empty value does not filter."`. M01 lo actualiza para distinguir filtros positivos (repetir es AND) y filtros de exclusión (`--not-from`, `--not-subject`: repetir descarta lo que coincide con cualquier valor), añadiendo un ejemplo con exclusiones, y actualiza `UT-ATC-09.04` en `tests/test_cli.py` en el mismo milestone.
- **D-06. Orden de exclusiones en `_apply_pattern_filters`.** Las exclusiones (`not_subject` y `not_from`) se aplican dentro de `_apply_pattern_filters`, antes de `_filter_recipients` y antes de sumar `candidates += len(rows)` en `run_search`. Así: nunca abren mensajes ni leen destinatarios ni cuerpos (ni en macOS ni en Windows), no cuentan en `scan.candidates` ni en `scan.messages_read` ni contra `[search].max_scan`, y se aplican antes de `_dedupe`, `--count`, `--group-by`, `--limit`, `W_RESULTS_TRUNCATED` y `--max-bytes`. `_require_bounded_scan` no incluye `not_from` ni `not_subject`.
- **D-07. SMOKE.** Los grupos SMOKE usan un cliente de correo real y CI los salta. Se ejecutan en la fase 3 en cada equipo con un cliente disponible; donde no lo hay, se anotan como saltados con el motivo.
- **D-08. Evidencia cruda.** El subagente escribe y confirma su evidencia cruda en `work/M<NN>-evidencia.md`; el orquestador redacta `evidence/M<NN>.md` a partir de ella.
- **D-09. Orden de milestones y lote único.** M01 corre solo en la oleada 1; M02, M03 y M04 corren en paralelo en la oleada 2 con alcances de escritura disjuntos. Los cuatro milestones caben en un único lote de integración (lote 1).

## Riesgos

- **R-01. Desfase de líneas tras integrar las cinco dependencias.** Los cinco cambios previos tocan `src/mailquery/search.py`, `src/mailquery/cli.py`, `tests/test_search.py`, `tests/test_cli.py`, `tests/test_outlook.py`, `tests/test_mcp_server.py` y la documentación. Mitigación: tarea 1 de la fase 0 recoloca los rangos y cada subagente localiza funciones por nombre si las líneas se movieron.
- **R-02. Colisión de IDs de grupos de test con planes anteriores.** Los IDs provisionales (`UT-SR-18`, `UT-CLI-16`, `OL-37`, `UT-MD-08`, `UT-MCP-14`, `DOC-20`) son los libres en `develop` (`cff21c8`), pero unidades previas (como `show-varios-uid`) pueden reservar esos mismos números antes de abrir la fase 0. Mitigación: tarea 2 de la fase 0 reasigna el siguiente ID libre antes de lanzar ningún milestone.
- **R-03. Aplanado accidental de `--not-subject`.** Reutilizar `_filter_terms(filters.not_subject, split=True)` convertiría `--not-subject "weekly report" --not-subject "statuspage"` en AND de los tres términos en lugar de OR entre los dos valores. Mitigación: D-04 y caso específico `UT-SR-18.05` (AC-118).
- **R-04. Tamaño de `docs/tests/plugins.md` y `docs/tests/docs-packaging.md`.** Ya están en 276 y 277 líneas y pueden superar 300 al añadir los grupos nuevos. Mitigación: tarea 4 de la fase 0 parte por prefijo todo archivo que pase de 300 líneas.

## Respuestas del dueño

Ninguna todavía.
