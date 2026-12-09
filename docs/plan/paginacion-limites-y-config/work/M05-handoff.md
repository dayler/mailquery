# Relevo — M05

- **Hecho:** migración de rutas en `cli.py`, `cli_help.py` y `cli_validation.py`; `docs/config.example.toml` reorganizado en `[commands]`, `[commands.search]`, `[commands.new]`, `[commands.attachments]`, `[commands.mcp]`, `[runtime.logging]`, `[runtime.lock]` y `[scope.*]`, con copia embebida idéntica; fixtures TOML y aserciones migrados en los 9 archivos de `tests/`; `one` en los 9 módulos; compuertas `suite`, `cov` y `verify-milestone.py` en PASS.
- **Pendiente:** ninguno del alcance de M05.
- **Siguiente comando:** ninguno; el orquestador integra la rama.
- **Fallos abiertos:** solo los 16 casos de `tests/test_smoke.py` con `E_PERMISSION` de la línea base, por falta de Full Disk Access en el entorno del agente.
