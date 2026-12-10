# Relevo M07

- **Hecho:** límites `500` (metadatos) / `200` (cuerpo) implementados en `search.py`, validados antes del home en `cli_validation.py`, ayuda de `cli.py:519` actualizada y `GROUP_MAX_GROUPS = 100`. Tests de `test_group_count.py`, `test_multidriver.py` y `test_cli.py` actualizados; `tests/test_search_limits.py` creado con UT-SR-31 y UT-GRP-14. Compuertas `suite`, `cov` y `verify-milestone.py` corridas.
- **Pendiente:** nada de implementación. El orquestador debe aplicar `work/M07-proposals.md` en `docs/tests/` y revisar el commit de cierre.
- **Siguiente comando:** `git log --oneline 0299e6f35cd2044867cf1f8bc17e6ad0bc0d33d8..HEAD` y `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 --worktree . --base 0299e6f35cd2044867cf1f8bc17e6ad0bc0d33d8`.
- **Fallos abiertos:** ninguno propio. La suite conserva los 16 fallos conocidos de `tests/test_smoke.py` por `E_PERMISSION` (Full Disk Access).
