# M04 — Relevo

- **Hecho:** mensajes/hints de `state.py`, `attachments/engine.py` y `search_filters.py` migrados a las 3 raíces;
  fixtures TOML y aserciones de hint/error de los 12 archivos no-CLI y las 2 aserciones de `tests/test_cli.py`
  migradas. Módulos focalizados, `suite`, `cov` y `verify-milestone.py` ejecutados.
- **Pendiente:** nada de implementación. El orquestador debe aplicar `work/M04-proposals.md` en `docs/tests/`.
- **Siguiente comando sugerido:** `git log --oneline 5efb349f2b7dd6a1d2d05072b7d66261799bda4a..HEAD` para revisar
  los commits del milestone en la rama.
- **Fallos abiertos:** ninguno fuera de los 16 fallos conocidos de `tests/test_smoke.py` por `E_PERMISSION`
  (falta de Full Disk Access en macOS).
- **Referencias:** evidencia en `evidence/M04.md`, propuestas en `work/M04-proposals.md`.
