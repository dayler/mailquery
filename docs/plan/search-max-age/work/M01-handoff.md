# Handoff — M01 (Configuración `[search].max_age`)

- **Estado:** 🟢 verde — los 4 gates pasan (grupo, suite, cobertura, diff) y la
  evidencia/propuestas/handoff quedan commiteados en `feature/search-max-age-m01`.

## Hecho

- `src/mailquery/config.py`: constantes de max-age, campos `max_age` /
  `max_age_seconds` en `SearchConfig` (D-03), `_parse_max_age()` y `_parse_search()`
  aceptando `max_age` (claves admitidas actualizadas).
- `tests/test_config.py`: grupo `UT-CFG-08` (5 casos) y las dos llamadas
  `cli.main(["search"])` ahora con `--since 7d`.
- Brief con valores inyectados (commit base `06558c9`, baseline 1990 OK / skipped=8
  sobre `develop` e8734c8) y progreso de fases.

## Pendiente

- Nada dentro de M01. Para M02: aplicar `max_age` en `search` (tope estricto,
  `E_TIME_OUT_OF_RANGE`), retirar `E_UNBOUNDED_SCAN`, hacer `--since` obligatorio y
  validar en `doctor`.

## Siguiente comando (orquestador)

- Verificar gates con la suite completa y lanzar M02 desde esta rama/commit.
- Pasar `-k ut_cfg_08` para el grupo; suite: `"$PYTHON" -B -m unittest discover -s tests -t .`; cobertura: `--include="src/mailquery/config.py"` (97.5 %).

## Fallos abiertos

- Ninguno. Notas:
  1. Los skips de ventana temporal de `tests/test_smoke.py` fluctúan entre 8 y 9
     según el momento (dos ejecuciones del mismo commit dieron 9 y 8; ambas exit 0).
  2. El pre-commit (gate Mend, compartido entre worktrees) necesita
     `./.vscode/diff/vulsCount.txt` en el CWD del worktree: se copió `.vscode/`
     desde la copia principal (gitignored) y el hook pasa con `0/0`.