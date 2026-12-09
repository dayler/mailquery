# Relevo M03 — Asistente `mailquery init` e `init_view` para 3 raíces

- **Estado:** completo; compuertas `suite`, `cov` y `verify-milestone` ejecutadas.
- **Commit base:** `5efb349f2b7dd6a1d2d05072b7d66261799bda4a`.
- **Commits del milestone:** `6323fc7` (código y tests) y el commit de evidencia, propuestas y relevo.

## Hecho

- `init_wizard.py`: `_ADVANCED_KEYS` con `commands.search.max_age`, `commands.attachments.enabled` y `commands.url_display`; ayuda de `--advanced` actualizada; `_store_advanced` escribe rutas con puntos de profundidad arbitraria.
- `init_view.py`: `render_summary` resuelve claves anidadas de 2 o 3 segmentos y conserva compatibilidad con `tests/test_cli_style.py`.
- `tests/test_init_wizard.py`: TOML de 3 raíces, preservación de `[commands.mcp]` y `[runtime.logging]`, verificaciones de `--advanced` y del resumen, y ayuda con las claves nuevas.

## Pendiente

- Ninguno de implementación. El orquestador debe aplicar `work/M03-proposals.md` en `docs/tests/`.

## Siguiente comando

```
python3 scripts/run-test.py one tests/test_init_wizard.py
```

## Fallos abiertos

Solo los 16 fallos conocidos de `tests/test_smoke.py` por `E_PERMISSION` (entorno macOS sin Full Disk Access).
