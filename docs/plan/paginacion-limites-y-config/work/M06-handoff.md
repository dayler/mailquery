# Relevo — M06

## Hecho

- Retirado el shim de `src/mailquery/config_schema.py`: las seis secciones heredadas de primer nivel se rechazan con `E_CONFIG_INVALID` (exit 2) y un `hint` que nombra la ruta nueva; el parseo de `[commands]` y `[runtime]` queda cerrado.
- Actualizado el docstring de `src/mailquery/plugins/api.py` a `[commands.attachments].timeout_seconds` (sin crecer: 876 líneas).
- Migrado `tests/test_config.py` completo al esquema de 3 raíces (1699 líneas exactas).
- Reescrito `UT-CFG-11.08` y añadidos `UT-CFG-11.09`–`.15` en `tests/test_config_reorg.py` (296 líneas).
- Compuertas en verde: `one` (93 + 15), `suite` (2284, solo los 16 fallos de entorno), `cov` (config 96.0%, config_schema 98.7%, api.py 91.6%) y `verify-milestone.py` (PASS).
- Retoma 2026-12-09: `load_logging_config` lee solo `[runtime.logging]` y devuelve defaults si falta; `UT-CFG-11.15` añade `[logging]` con valores no default (commit `edc5b34`).
- Evidencia en `docs/plan/paginacion-limites-y-config/evidence/M06.md`; propuestas en `work/M06-proposals.md`.

## Pendiente

- Nada del alcance de M06. El orquestador aplica las propuestas de catálogo al integrar.

## Siguiente comando

`git log --oneline 0299e6f35cd2044867cf1f8bc17e6ad0bc0d33d8..HEAD` para revisar los commits; luego integrar con `--no-ff`.

## Fallos abiertos

- Ninguno fuera de los 16 casos de `tests/test_smoke.py` por falta de Full Disk Access de macOS.
