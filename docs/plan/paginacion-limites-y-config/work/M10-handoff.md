# Relevo de M10

## Hecho

- `mailquery.__version__ = "3.0.0a8"`; ayudas de `search`, `mcp` y `mcp serve` actualizadas.
- `SKILL.md` repo y embebido idénticos, con cursor, límites, MCP `40000`, `--max-bytes 32768` y 3 raíces.
- `scripts/install.sh` y `scripts/install.ps1` usan `[commands.attachments]`.
- `README.md`/`README.es.md`, `docs/INTERFACES.md`, recetas y threat-model alineados.
- `test_packaging.py`, `test_group_count.py` (DOC-11.01) e `test_integration.py` actualizados; DOC-32 creado.
- Compuertas: los cinco módulos del milestone en verde; suite y cobertura con los 16 fallos de entorno conocidos; `verify-milestone` PASS.
- Evidencia en `evidence/M10.md`; propuestas en `work/M10-proposals.md`.

## Pendiente

- El orquestador aplica `work/M10-proposals.md` en `docs/tests/` y en la unidad de cambio.
- Reconciliación del PRD y cierre del lote (fuera del alcance de M10).

## Siguiente comando

```bash
python3 scripts/run-test.py one tests/test_docs_paginacion_config.py
```

## Fallos abiertos

- Ninguno propio. La suite conserva los 16 fallos/errores de entorno por falta de Full
  Disk Access en macOS.
- Contradicciones documentadas: `doctor --json` no expone la versión de la aplicación;
  `DOC-11.01` vive en `docs/tests/docs-packaging.md`, no en `groups.md`.
