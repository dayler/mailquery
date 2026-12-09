# Relevo — M05

- **Hecho:** migración de rutas en `cli.py`, `cli_help.py` y `cli_validation.py`; `docs/config.example.toml` reorganizado en `[commands]`, `[commands.search]`, `[commands.new]`, `[commands.attachments]`, `[commands.mcp]`, `[runtime.logging]`, `[runtime.lock]` y `[scope.*]`, con copia embebida idéntica; fixtures TOML y aserciones migrados en los 9 archivos de `tests/`; `one` en los 9 módulos y compuertas `suite` y `cov` ejecutadas sin regresiones.
- **Pendiente:** ninguno del alcance de M05.
- **Siguiente comando:** `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4 --worktree . --base 74a88c079d1d64acb3d21e187636588d4d8bd817`.
- **Fallos abiertos:** solo los 16 casos de `tests/test_smoke.py` con `E_PERMISSION` de la línea base, por falta de Full Disk Access en el entorno del agente.
