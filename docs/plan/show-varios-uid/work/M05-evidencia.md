# M05 — Evidencia cruda

- **Commit base:** `d220c8b`. **Línea base:** 1805 tests, `OK (skipped=10)`.
- **Suite completa:** `Ran 1821 tests` · `OK (skipped=10)`.
- **Grupos solos:** `-k test_ol_40` 5 tests `OK`; `-k ut_md_10` 5 tests `OK`.
- **`git diff --check d220c8b`:** sin salida, exit 0.
- **Goldens:** ninguno.
- **`src/`:** sin cambios; los casos corren sobre el orquestador de M04.
- **Tests nuevos:** OL-40.01 a .05 y UT-MD-10.01 a .05.
- **Deuda:** OL-40.05 usa un fallo de COM (`E_INTERNAL`) en vez de `E_CLIENT_TIMEOUT`
  porque el plazo de la llamada solo se puede provocar con el lanzador en subproceso, que
  ya cubren OL-04.01 y OL-04.02.
