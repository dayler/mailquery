# M01 — Handoff

## Hecho

- Fases 1–2: `Filters.not_from`/`not_subject` y aplicación en `_apply_pattern_filters` (`src/mailquery/search.py`); opciones, `_build_filters` y `_SEARCH_EPILOG` en `src/mailquery/cli.py`.
- Fase 3: `UT-SR-23` (14 casos) y `UT-CLI-21` (2 casos); `UT-ATC-09.04` actualizado según D-05.
- Fase 4: gates por grupo, `test_tc_03`, suite completa, cobertura y `git diff --check/--stat`.
- Evidencia y propuestas confirmadas en la rama.

## Pendiente

- Nada de implementación. Solo la verificación e integración del orquestador.
- Decisiones abiertas (detalle en `work/M01-propuestas.md` y en la evidencia): enunciado "sobre Apple Mail" de `UT-SR-23` frente al doble de plugin; valor mínimo de `[search].max_scan` (100) que obligó a 120 filas en `.13`; textos retirados del PRD §12.2 (RC-06).

## Siguiente comando

`python -B -m unittest discover -s tests -t . -k ut_sr_23` y `-k ut_cli_21` en este worktree; después, `git diff --stat 2315619` y la suite completa.

## Fallos abiertos

Ninguno. Suite: `OK (skipped=8)`; cobertura: `cli.py` 92.8%, `search.py` 95.1%.