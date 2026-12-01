# Handoff de M02 — `--since` obligatorio, validación de `max_age`, `E_TIME_OUT_OF_RANGE`

## Hecho

- `errors.py`: `_EXIT_ERRORS[4]` ahora mapea `E_TIME_OUT_OF_RANGE` (exit 4) en lugar de
  `E_UNBOUNDED_SCAN`.
- `cli.py`: `--since` es `required=True` en `search_parser` (falta → `E_USAGE` exit 2 en la
  validación previa, sin crear el home ni leer `config.toml`, con hint `--since 3mo`); `--since` y
  `--until` se resuelven una vez por invocación en la validación previa (`_resolve_search_times`,
  `E_BAD_TIME` exit 2, D-04: un solo `now` compartido con `_build_filters`); `_enforce_search_max_age`
  en `_run_command()` tras cargar/validar `config.toml` y antes de `RunLock`/drivers compara los
  instantes contra `now - max_age_seconds` y emite `E_TIME_OUT_OF_RANGE` (exit 4) nombrando la
  opción, `[search].max_age = "<valor>"` y `~/.mailquery/config.toml` con recomendación `3mo`;
  `search --help` actualizado (Examples todos con `--since`; Notes con `--since` obligatorio,
  `[search].max_age` default `"1y"`/`"none"`, `E_TIME_OUT_OF_RANGE`, `3mo`; sin `E_UNBOUNDED_SCAN`).
- `search.py`: retirados `_require_bounded_scan` y toda emisión de `E_UNBOUNDED_SCAN`; se conservan
  `[search].max_scan` (`E_SCAN_TOO_LARGE`), `scan.candidates`, `scan.messages_read` y la extensión
  `--to`/`--cc` de Windows.
- Tests: grupos nuevos `UT-CLI-22` (7) y `UT-SR-24` (8) en verde en solitario; retirados
  `UT-SR-03.01…03`, `UT-SR-23.11`, `OL-24.01`, `OL-24.02` y el caso `E_UNBOUNDED_SCAN` de
  `UT-GRP-05.05`; `UT-SR-03.04…06` y `E_SCAN_TOO_LARGE` de `UT-GRP-05.05` actualizados con
  `--since`; `UT-CLI-09.01`, `UT-ATC-09.04`, `DOC-25.01/02` y `OL-24.03`/`OL-30` adaptados;
  `--since` añadido a todas las llamadas CLI de `search` del alcance.
- Gates: suite final 2004 tests con solo los 7 transitorios de MCP esperados (4 de
  `tests/test_smoke.py` —`test_smoke_mcp_02/04/06/07`— y 3 de `tests/test_mcp_server.py` —
  `test_ut_mcp_09_02/13_01/13_02`) y 1 fallo preexistente del commit base fuera de alcance
  (`test_doc_15_08_reconciliation_table`, fila RC-12 del orquestador); cobertura cli 92.8 %,
  search 94.4 %, errors 97.1 % (gate ≥ 85 % ✅); `git diff --check` limpio; diff limitado al
  alcance de escritura.

## Pendiente (para el orquestador o los siguientes milestones)

- M03: README/`config.example.toml`/SKILL.md (documentación de `--since` obligatorio, `[search].max_age`,
  recomendación `3mo`, retiro de `E_UNBOUNDED_SCAN`); regenerar `src/mailquery.egg-info/PKG-INFO`.
- M04: MCP (`tests/test_mcp_server.py` y el caso MCP de `tests/test_smoke.py`, que cierran los 7
  transitorios; esquema de `search` con `since` en `required`).
- Orquestador (integración): corregir el estado de la fila `RC-12` en `docs/changes/search-max-age.md`
  (hoy `implementado (configuración M01; …)` rompe `test_doc_15_08`); aplicar las propuestas de
  `work/M02-proposals.md`.

## Próximo comando

```bash
PYTHON="$(git rev-parse --git-common-dir)/../.venv/bin/python"
"$PYTHON" -B -m unittest discover -s tests -t . > /tmp/mailquery-plan-logs/search-max-age/m03-suite.log 2>&1; echo "exit=$?"; tail -n 25 /tmp/mailquery-plan-logs/search-max-age/m03-suite.log
```

## Fallos abiertos

Los 8 de la suite final (7 transitorios MCP + `test_doc_15_08` preexistente) — ver
`docs/plan/search-max-age/evidence/M02.md` para la lista explícita de nombres.