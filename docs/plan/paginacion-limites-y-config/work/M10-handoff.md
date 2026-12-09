# Relevo de M10

## Hecho

- Parte A: `mailquery.__version__ = "3.0.0a8"`; ayudas de `search`, `mcp` y `mcp serve`
  actualizadas; `SKILL.md` repo y embebido idénticos; `scripts/install.*` con
  `[commands.attachments]`; `README*`, `docs/INTERFACES.md`, recetas y threat-model
  alineados; `test_packaging.py`, `test_group_count.py` (DOC-11.01) e
  `test_integration.py` actualizados; DOC-32 creado.
- Parte B (`0f0012c`): `doctor --json` devuelve la clave `version` con
  `mailquery.__version__`, con y sin `--failures` y en la ruta de tiempo de agotado de
  Outlook; `_emit_doctor_report` no hace crecer `cli.py` (3.288 → 3.286 líneas).
  Aserciones del orden de claves del payload alineadas en `test_doctor.py`,
  `test_outlook.py` y los dos goldens `doctor.json` (marcador `<VERSION>` en
  `_normalize`); DOC-32.06 verifica `version == "3.0.0a8"`.
- Compuertas: DOC-32, `test_doctor`, `test_packaging`, `test_integration` y la clase de
  doctor de Outlook en verde; suite con los 16 fallos de entorno conocidos; cobertura de
  `src/mailquery/cli.py` 92,7 %; `verify-milestone` PASS.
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
- Contradicción pendiente para el orquestador: `DOC-11.01` vive en
  `docs/tests/docs-packaging.md`, no en `groups.md` (ya corregida en las propuestas).
- La parte B tocó, además de su alcance enumerado, `tests/test_outlook.py`,
  `tests/test_integration.py` y los dos goldens `doctor.json`, porque sus aserciones
  exigían el orden exacto de claves del payload de `doctor`; ambos archivos `.py`
  mantienen su conteo de líneas.