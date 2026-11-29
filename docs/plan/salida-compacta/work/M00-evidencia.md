# Evidencia cruda — fase 0

- **Intérprete:** `/Users/dayler/dev/github/mailquery/.venv/bin/python`
- **Commit base:** `c96132a` (`develop`, 2026-11-29)
- **Suite:** `python -B -m unittest discover -s tests -t .` → `Ran 1849 tests in 155.188s` / `OK (skipped=8)`; sin `FAIL` ni `ERROR`. Log: `/tmp/mailquery-logs/salida-compacta/M00/baseline.log`.
- **D-01:** `docs/changes/show-varios-uid.md` está `conciliado (2026-11-29)` en `develop`; `docs/changes/salida-compacta.md` no cambió desde `cff21c8` (`git diff --stat cff21c8..develop --` vacío).
- **IDs comprobados:** `show-varios-uid` ocupó `UT-FLD-09`, `OL-39`, `UT-MD-10`, `UT-MCP-15` y `DOC-21`. Libres y asignados: `UT-FLD-11`, `UT-GRP-12`, `OL-42`, `UT-MD-12`, `UT-OUT-04`, `UT-CLI-19`, `UT-MCP-17`, `DOC-23`.
- **Catálogos partidos:** `groups.md` (`UT-GRP`, 146 líneas), `outlook-attachments.md` (`UT-OL-ATT`, 58), `docs-structure.md` (`DOC-14`/`DOC-15`, 45). Restos: `output-shape.md` 179, `outlook-runtime.md` 257, `docs-packaging.md` 258.
- **Casos marcados `[por actualizar]`:** `UT-FLD-03.02`, `UT-FLD-04.04`, `UT-GRP-02.05`, `UT-CW-01.04`, `TC-01.04`, `TC-01.10`, `UT-MCP-04.01`–`.08`, `UT-MCP-05.03`, `.04`, `.06`, `UT-MCP-06.01`–`.06`, `.08`, `DOC-01.05`, `DOC-04.01`.
