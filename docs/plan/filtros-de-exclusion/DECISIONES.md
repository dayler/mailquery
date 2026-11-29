# Decisiones, riesgos y respuestas del dueño — filtros-de-exclusion

## Decisiones abiertas

Ninguna.

## Decisiones aplicadas

- **D-01. Dependencias declaradas (resuelta el 2026-11-29).** Las cinco dependencias de la unidad (`show-varios-uid`, `cuerpo-sin-citas`, `salida-compacta`, `tope-de-bytes`, `agrupar-por-conversacion`) quedaron `conciliado (2026-11-29)` en `develop` (`2c68a4c`), y la unidad sigue `aprobado` y sin cambios desde `cff21c8`. La fase 0 deja de estar bloqueada por D-01 y pasa a 🟢.
- **D-02. Versión del paquete.** `src/mailquery/__init__.py` no cambia: hoy anuncia `3.0.0a5` y la unidad es `3.0.0 (menor)`.
- **D-03. Workflow de CI.** `.github/workflows/tests.yml` no cambia: ya corre solo en PR y en push a `develop`, con `cancel-in-progress: true` y tiempos límite de 20 y 15 minutos.
- **D-04. Semántica de `--not-subject` frente a `--subject`.** En `--subject`, repetir la opción es AND y los términos de todos los valores se pueden aplanar con `_filter_terms(..., split=True)`. En `--not-subject`, cada valor es un grupo AND de términos separados por espacios y repetir la opción descarta si coincide **cualquier** valor (OR entre valores, AND dentro de cada valor). Por eso `src/mailquery/search.py` conserva cada valor de `filters.not_subject` como una tupla de términos saneados con A2 y descartando valores vacíos; una fila se excluye si `any(_matches_all_terms(group, row["subject"]) for group in not_subject_groups)`. En `--not-from`, cada valor saneado y no vacío es un patrón único y se excluye si `any(matches(term, _sender_haystack(row)) for term in not_from_terms)`.
- **D-05. Epílogo de `search --help`.** `_SEARCH_EPILOG` (`src/mailquery/cli.py:218-233`) hoy dice `"Repeating a flag is AND too. An empty value does not filter."`. M01 lo actualiza para distinguir filtros positivos (repetir es AND) y filtros de exclusión (`--not-from`, `--not-subject`: repetir descarta lo que coincide con cualquier valor), añadiendo un ejemplo con exclusiones, y actualiza `UT-ATC-09.04` en `tests/test_cli.py` en el mismo milestone.
- **D-06. Orden de exclusiones en `_apply_pattern_filters`.** Las exclusiones (`not_subject` y `not_from`) se aplican dentro de `_apply_pattern_filters`, antes de `_filter_recipients` y antes de sumar `candidates += len(rows)` en `run_search`. Así: nunca abren mensajes ni leen destinatarios ni cuerpos (ni en macOS ni en Windows), no cuentan en `scan.candidates` ni en `scan.messages_read` ni contra `[search].max_scan`, y se aplican antes de `_dedupe`, `--count`, `--group-by`, `--limit`, `W_RESULTS_TRUNCATED` y `--max-bytes`. `_require_bounded_scan` no incluye `not_from` ni `not_subject`.
- **D-07. SMOKE.** Los grupos SMOKE usan un cliente de correo real y CI los salta. Se ejecutan en la fase 3 en cada equipo con un cliente disponible; donde no lo hay, se anotan como saltados con el motivo.
- **D-08. Evidencia cruda.** El subagente escribe y confirma su evidencia cruda en `work/M<NN>-evidencia.md`; el orquestador redacta `evidence/M<NN>.md` a partir de ella.
- **D-09. Orden de milestones y lote único.** M01 corre solo en la oleada 1; M02, M03 y M04 corren en paralelo en la oleada 2 con alcances de escritura disjuntos. Los cuatro milestones caben en un único lote de integración (lote 1).
- **D-10. Renumeración de los grupos de test.** La comprobación de IDs libres de la fase 0 encontró ocupados los seis IDs provisionales: `UT-SR-18` y `UT-CLI-16` los tomó `show-varios-uid`, y `OL-37`, `UT-MD-08`, `UT-MCP-14` y `DOC-20` los tomó `agrupar-por-conversacion`. Se asignan los siguientes libres del catálogo: `UT-SR-23`, `UT-CLI-21`, `OL-44`, `UT-MD-13`, `UT-MCP-19` y `DOC-25`. Canon, matriz y trazabilidad usan los IDs nuevos; ningún ID ocupado se reutiliza.
- **D-11. Recolocación en `docs/tests/`.** `salida-compacta` troceó el catálogo: los grupos `UT-MD` viven ahora en `docs/tests/plugin-runtime.md` (no en `plugins.md`), `OL-` de datos en `outlook-data.md`, `DOC-14` y `DOC-15` en `docs-structure.md`. `UT-MD-13` se define en `plugin-runtime.md`; el resto de grupos nuevos quedan en el archivo que ya aloja su prefijo.
- **D-12. Línea base.** La suite en `develop` (`2c68a4c`) da 1960 tests, `OK (skipped=8)`, sin fallos. El primer intento mostró 3 fallos de `test_packaging` causados por un `src/mailquery.egg-info` obsoleto (regenerado por la propia suite); la corrida limpia es la segunda.

## Riesgos

- **R-01. Desfase de líneas tras integrar las cinco dependencias.** Los cinco cambios previos tocan `src/mailquery/search.py`, `src/mailquery/cli.py`, `tests/test_search.py`, `tests/test_cli.py`, `tests/test_outlook.py`, `tests/test_mcp_server.py` y la documentación. Mitigación: tarea 1 de la fase 0 recoloca los rangos y cada subagente localiza funciones por nombre si las líneas se movieron.
- **R-02. Colisión de IDs de grupos de test con planes anteriores.** Ocurrió con los seis IDs provisionales (`UT-SR-18`, `UT-CLI-16`, `OL-37`, `UT-MD-08`, `UT-MCP-14`, `DOC-20`), que unidades previas reservaron antes de la fase 0. Mitigación aplicada: D-10 renumeró a `UT-SR-23`, `UT-CLI-21`, `OL-44`, `UT-MD-13`, `UT-MCP-19` y `DOC-25` antes de lanzar ningún milestone.
- **R-03. Aplanado accidental de `--not-subject`.** Reutilizar `_filter_terms(filters.not_subject, split=True)` convertiría `--not-subject "weekly report" --not-subject "statuspage"` en AND de los tres términos en lugar de OR entre los dos valores. Mitigación: D-04 y caso específico `UT-SR-23.05` (AC-118).
- **R-04. Tamaño de los archivos de `docs/tests/`.** `outlook-data.md` y `docs-packaging.md` rozaban las 300 líneas. Mitigación aplicada en la fase 0: tras añadir los grupos nuevos el mayor queda en 294 líneas; no hizo falta partir ningún archivo.

## Respuestas del dueño

Ninguna todavía.
