# Evidencia cruda — M01 (`mailbox` como cadena)

- **Commit base:** `c96132a`. **Rama:** `feature/salida-compacta-m01` desde `feature/salida-compacta-lote-1`.
- **Suite completa:** `python -B -m unittest discover -s tests -t .` → `Ran 1858 tests in 158.972s` / `OK (skipped=8)`; sin fallos nuevos frente a la línea base (1849, `OK (skipped=8)`). Log: `/tmp/mailquery-logs/salida-compacta/M01/suite.log`.
- **Grupos solos:** `-k ut_fld_10 -k ut_grp_12 -k ol_41 -k ut_md_11 (hoy ut_fld_11, ol_42, ut_md_12)` → `Ran 9 tests`, `OK`.
- **Gate de solo lectura:** `-k test_tc_03` → `Ran 2 tests`, `OK`.
- **Cobertura:** `coverage run -m unittest discover` y `coverage report --include=src/mailquery/search.py` → `src/mailquery/search.py 1250 55 458 26 94.6%`. Bajo cobertura fallan los dos SMOKE de presupuesto p95 (`test_smoke_new_07`, `test_smoke_new_10`) por la instrumentación, no por el cambio; la suite sin cobertura pasa entera.
- **Goldens:** uno regenerado a mano, `tests/fixtures/expected/show_smime_encrypted.json`: el objeto `mailbox` de seis claves pasa a `"iCloud (fixture@icloud.com)/INBOX"` (RF-92). El resto no cambia porque solo ese golden lleva `mailbox`.
- **`git diff --check`:** limpio. **`git diff --stat`:** `search.py`, el golden y seis módulos de test; nada fuera del alcance de escritura.
- **Tests nuevos:** `UT-FLD-11.01`–`.03`, `UT-GRP-12.01`–`.03`, `OL-42.01`, `UT-MD-12.01` (AC-106, AC-107).
- **Tests existentes cambiados:** accesos `mailbox["account"]`/`["path"]`/`["name"]`/`["url"]` sustituidos por la cadena completa en `test_search.py`, `test_content_wiring.py`, `test_group_count.py`, `test_integration.py`, `test_multidriver.py` y `test_outlook.py`; constante `MAILBOX_FIELDS` de `test_integration.py` retirada al quedar sin uso.
- **Decisiones aplicadas:** D-05 (README/skill/INTERFACES quedan para M04), D-08, D-10.
- **Riesgos y deuda:** la etiqueta con `/` sigue produciendo cadenas ambiguas, como documenta la unidad; `mailboxes` no cambia.
