# Relevo M02

## Hecho

- `config_writer.py`: catálogo de 19 claves en `[commands]`/`[runtime]`, navegación anidada, renderizado de escalares directos antes de subtablas y rechazo de claves heredadas en `lookup_config_key` con `E_CONFIG_INVALID` y `hint` a la ruta nueva.
- `config_cli.py`: ayudas con rutas nuevas y `set` anidado para `commands.*` y `runtime.*`.
- Tests actualizados y ampliados: `test_config_writer.py` (14), `test_config_cli.py` (15), `test_ut_pol_03` (1).
- Compuertas: los tres `one` en verde; `suite` y `cov` solo con los 16 fallos de entorno conocidos; `verify-milestone.py` PASS.
- Evidencia en `evidence/M02.md` y propuestas en `work/M02-proposals.md`.

## Pendiente

- Nada bloqueante. El orquestador debe aplicar las propuestas de catálogo y matriz.

## Siguiente comando

- Revisar el diff y aplicar `work/M02-proposals.md`; después continuar con M03.

## Fallos abiertos

- Ninguno propio. Persisten los 16 `test_smoke_*` de la línea base por falta de Full Disk Access (`E_PERMISSION`).
