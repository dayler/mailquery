# Handoff — M01 (núcleo de `--text-any` en `search`)

## Estado

Completado (fases 1–4). Compuerta final en verde.

## Hecho

- `src/mailquery/search_filters.py` (nuevo, 163 líneas): helpers puros
  `_WILDCARD_SPLIT`, `_fold`, `wildcard_to_regex`, `matches`, `_filter_terms`,
  `_matches_all_terms`, `_matches_any_term`, `_not_subject_groups`,
  `_content_flags`, `_flag_names` y `_scan_too_large`; importados y
  re-exportados desde `src/mailquery/search.py`.
- `Filters.text_any` y `run_search`: `mode`/`cached_bodies` se activan con
  `text` o `text_any`; el escaneo de cuerpos evalúa AND de `--text` y OR de
  `--text-any` en una sola lectura por candidato; `_scan_too_large` nombra
  todas las banderas de contenido activas.
- `tests/test_search_text_any.py`: `UT-SR-25.01`…`UT-SR-25.13`, 13 tests en
  verde (fixture Apple Mail, doble de Outlook y doble de plugin).
- Evidencia en `docs/plan/search-text-any/evidence/M01.md`; propuestas en
  `docs/plan/search-text-any/work/M01-proposals.md`.

## Pendiente

- El orquestador aplica `M01-proposals.md` en los documentos compartidos
  (`docs/changes/`, `docs/tests/`).
- Integración del milestone en la rama de lote (no hecha por el subagente).

## Siguiente comando

`python3 scripts/run-test.py one discover -s tests -t . -k ut_sr_25`

## Fallos abiertos

Ninguno.
