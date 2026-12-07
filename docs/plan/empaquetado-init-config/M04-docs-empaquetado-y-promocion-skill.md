# M04 — Documentación de empaquetado/harness y promoción de `skill`

- **Especificación:** `docs/changes/empaquetado-e-instaladores-harness.md` (**completa esta unidad de cambio junto con M03**).
- **Ola / lote:** 3 / 1. **Rama de lote:** `feature/empaquetado-init-config-batch-1`. **Rama de milestone:** `feature/empaquetado-init-config-m04`, creada desde el tip del lote.
- **Commit base:** `7105bca`. **Línea base de suite:** `Ran 2168 tests — FAILED (failures=14, errors=2, skipped=11)` (batch-1 @ `7105bca`; los 16 fallos conocidos son los tests de `tests/test_smoke.py` por permisos macOS de Full Disk Access).
- **Depende de:** M02 (ejecutable en paralelo con M03). **Usado por:** M06 (cierra Lote 1 junto con M03).
- **ACs:** AC-151 (parte documental), manteniendo verde AC-146 (`PKG-04`) tras actualizar `skills/mailquery/SKILL.md`.

## Objetivo

Actualizar los 5 documentos consumidores de `empaquetado-e-instaladores-harness`, sincronizar `src/mailquery/data/SKILL.md` con `skills/mailquery/SKILL.md`, promover `"skill"` a `cli.COMMANDS` (8 comandos) y añadir el grupo de pruebas `DOC-30`.

## Alcance

- Actualizar documentos consumidores de `empaquetado-e-instaladores-harness` (en rangos acotados; respetar D-08 sin usar términos prohibidos por `_STALE_TEXT_PATTERNS`):
  - `README.md` y `README.es.md` (contenido equivalente en ambos idiomas): instalación principal desde PyPI (`pipx install mailquery` / `uv tool install mailquery`), `pipx install .` como desarrollo, `mailquery mcp install`, `mailquery skill install` (`--json`, `--print`), mención de scripts deprecados y actualización del listado de comandos sin texto obsoleto ("seven commands" / "siete comandos").
  - `skills/mailquery/SKILL.md`: documentar instalación desde PyPI, `mailquery mcp install`, `mailquery skill install` y añadir la regla explícita de que el agente nunca debe modificar `~/.mailquery/config.toml` ni ejecutar comandos de configuración de operador.
  - Copiar el `skills/mailquery/SKILL.md` actualizado a `src/mailquery/data/SKILL.md` (D-07).
  - `skills/README.md`: documentar `mailquery skill install` y señalar que los scripts están deprecados.
  - `docs/INTERFACES.md`: documentar `mcp install`, `skill install` y excepciones no-JSON.
- Promover `"skill"` a `cli.COMMANDS` en `src/mailquery/cli.py` (eliminando `_ALL_COMMANDS`, crecimiento neto `<= 0`) y actualizar in-place `self.assertEqual(len(COMMANDS), 7)` ⇒ `8` en `tests/test_integration.py` (líneas 2190 y 2397, crecimiento neto `0`).
- Crear `tests/test_harness_docs.py` con el grupo `DOC-30`.

## Fuera de alcance

- Deprecación de los 5 scripts de instalación (M03, en paralelo).
- Documentación y pruebas de `mailquery init`, `mailquery config`, `mailquery mailboxes --text`/`--account` y subida de `__version__` a `3.0.0a7` (M09).
- Edición de `docs/prd/*` o `docs/changes/*` (conciliación final por el orquestador).

## Ámbito de escritura

- `src/mailquery/cli.py` (crecimiento neto `<= 0`)
- `src/mailquery/data/SKILL.md`
- `README.md`
- `README.es.md`
- `skills/mailquery/SKILL.md`
- `skills/README.md`
- `docs/INTERFACES.md`
- `tests/test_harness_docs.py` (nuevo)
- `tests/test_integration.py` (solo actualización in-place de `len(COMMANDS)` en 2 líneas, crecimiento neto `0`)
- `docs/plan/empaquetado-init-config/M04-docs-empaquetado-y-promocion-skill.md`
- `docs/plan/empaquetado-init-config/evidence/M04.md`
- `docs/plan/empaquetado-init-config/work/M04-handoff.md`
- `docs/plan/empaquetado-init-config/work/M04-proposals.md`

## Especificación

Rangos de `docs/changes/empaquetado-e-instaladores-harness.md`:

- `### 4. Actualización de ayuda, contratos y documentación` (líneas 115–121)
- `**AC-151.**` (línea 179)
- `## Documentos consumidores` y `## Checklist de conciliación` (líneas 216–238)

## Puntos de entrada en el código

- `src/mailquery/cli.py`: `COMMANDS` (línea 96 en commit `80e002e`)
- `tests/test_integration.py`: `len(COMMANDS)` (líneas 2190 y 2397)

## Refactors previos

Ninguno (eliminar `_ALL_COMMANDS` en `cli.py` reduce líneas).

## Decisiones aplicables

- **D-05 (Promoción de `cli.COMMANDS`).** Promover `"skill"` a `cli.COMMANDS` (8 comandos) y actualizar in-place las dos aserciones de `len(COMMANDS)` en `tests/test_integration.py`.
- **D-07 (Paridad de `src/mailquery/data/SKILL.md`).** Sincronizar `src/mailquery/data/SKILL.md` con `skills/mailquery/SKILL.md`.
- **D-08 (Términos prohibidos por `_STALE_TEXT_PATTERNS`).** No introducir `preflight`, `standard library only` ni `solo biblioteca estándar` en ningún documento.

## Fases

**Tabla: Fases de M04**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `src/mailquery/data/SKILL.md`, `skills/README.md`, `docs/INTERFACES.md` | 🟢 |
| 2 | Promover `"skill"` a `cli.COMMANDS`, actualizar `test_integration.py` (2 líneas), crear `tests/test_harness_docs.py` (`DOC-30`) | 🟢 |
| 3 | Compuerta final (`suite`, `verify-milestone.py`), evidencia y propuestas de cierre de unidad 1 | 🟢 |

## Pruebas

- Grupo nuevo `DOC-30` (AC-151) en `tests/test_harness_docs.py`:
  - `.01` `README.md` y `README.es.md` documentan instalación desde PyPI, `mailquery mcp install`, `mailquery skill install` y deprecación de scripts.
  - `.02` `skills/mailquery/SKILL.md` y `skills/README.md` documentan `mailquery mcp install`, `mailquery skill install` y la regla explícita de no modificar `~/.mailquery/config.toml`.
  - `.03` `docs/INTERFACES.md` documenta `mcp install` y `skill install`.
- Comando puntual: `python3 scripts/run-test.py one tests/test_harness_docs.py`

## Documentación

`README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `skills/README.md`, `docs/INTERFACES.md`.

## Actualizaciones de especificación (propuestas)

Registrar en `work/M04-proposals.md`:
- En `docs/changes/empaquetado-e-instaladores-harness.md`: pasar `RC-01`…`RC-10` a `implementado`, marcar los 5 documentos consumidores como `actualizado` y proponer estado de unidad `implementado` (una vez integrado M03).
- Definición de `DOC-30` para `docs/tests/docs-packaging.md` y `docs/tests/acceptance-matrix.md`.

## Compuertas

- Grupo: `python3 scripts/run-test.py one tests/test_harness_docs.py`
- Suite completa: `python3 scripts/run-test.py suite /tmp/mailquery-plan-empaquetado-init-config-logs/m04-suite.log`
- Cierre consolidado: `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La requerida en `RULES.md`, más: confirmación de que `PKG-04` sigue verde tras actualizar `SKILL.md` y conteo sin crecimiento de `cli.py` y `test_integration.py`.

## Criterio de terminado

- Todos los documentos consumidores de `empaquetado-e-instaladores-harness` actualizados y `src/mailquery/data/SKILL.md` sincronizado.
- `DOC-30`, `PKG-04`, `test_integration.py`, suite completa y `verify-milestone.py` verdes.

## Registro de avance

**Tabla: Registro de avance de M04**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-06 | 1 | READMEs, SKILL, skills/README e INTERFACES actualizados; `src/mailquery/data/SKILL.md` sincronizado byte a byte; PKG-04 verde tras el cambio. |
| 2026-12-06 | 2 | `"skill"` promovido a `cli.COMMANDS` (8 comandos); `_ALL_COMMANDS` eliminado; `len(COMMANDS)` 7⇒8 en dos líneas; `DOC-30` creado. |
| 2026-12-06 | 3 | Suite, cobertura y verificación consolidada ejecutadas; evidencia y propuestas registradas. |
