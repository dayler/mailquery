# M09 — Versión `3.0.0a7`, verificación MCP y documentación de `init`, `config` y `mailboxes`

- **Especificación:** `docs/changes/init-y-config-cli.md` (**completa esta unidad de cambio**).
- **Ola / lote:** 7 / 3. **Rama de lote:** `feature/empaquetado-init-config-batch-3`. **Rama de milestone:** `feature/empaquetado-init-config-m09`, creada desde el tip del lote.
- **Commit base:** `5fb8da0` (tip de `feature/empaquetado-init-config-batch-3`). **Línea base de suite:** `Ran 2235 tests — FAILED (failures=14, errors=2, skipped=11)` en `5fb8da0`; los 16 fallos son los de Full Disk Access de macOS en `tests/test_smoke.py` (D-09).
- **Depende de:** M06, M07, M08. **Usado por:** — (cierra Lote 3 y la unidad `init-y-config-cli`).
- **ACs:** AC-161 (completo), manteniendo verde AC-146 (`PKG-04`) tras actualizar `skills/mailquery/SKILL.md`.

## Objetivo

Subir `mailquery.__version__` a `3.0.0a7`, promover `"config"` e `"init"` a `cli.COMMANDS` (10 comandos), actualizar todos los documentos consumidores de `init-y-config-cli` (sincronizando `src/mailquery/data/SKILL.md`) y verificar la exclusión estricta de `init` y `config` en `mailquery mcp serve`.

## Alcance

- Actualizar `src/mailquery/__init__.py`: incrementar `__version__` de `"3.0.0a6"` a `"3.0.0a7"`.
- Promover `"config"` e `"init"` a `cli.COMMANDS` en `src/mailquery/cli.py` (10 comandos, eliminando `_ALL_COMMANDS`, crecimiento neto `<= 0`) y actualizar in-place `self.assertEqual(len(COMMANDS), 8)` ⇒ `10` en `tests/test_integration.py` (líneas 2190 y 2397, 0 líneas añadidas).
- Actualizar documentos consumidores de `init-y-config-cli`:
  - `README.md` y `README.es.md` (contenido equivalente en ambos idiomas): documentar `mailquery init` (flujo guiado, `--dry-run`, `--yes --account`, `--advanced`), `mailquery config` (los 6 subcomandos), `mailquery mailboxes --text` y `--account`, y la regla de que solo `init` y `config set/add/remove` modifican `config.toml` (sin texto obsoleto de "La aplicación nunca modifica este archivo" sin la excepción).
  - `skills/mailquery/SKILL.md`: documentar `init`, `config` y `mailboxes --text`/`--account` dejando explícitamente prohibido que el agente ejecute `mailquery init` o subcomandos de escritura de `mailquery config` (`set`, `add`, `remove`).
  - Copiar el `skills/mailquery/SKILL.md` actualizado a `src/mailquery/data/SKILL.md` (D-07).
  - `docs/INTERFACES.md`: documentar `init`, `config` y `mailboxes --text`/`--account`.
- Añadir grupos `DOC-31` y `UT-MCP-26` en `tests/test_harness_docs.py`.

## Fuera de alcance

- Edición de `docs/prd/*` o `docs/changes/*` (conciliación final en dos commits en orden de IDs ejecutada por el orquestador tras cerrar Lote 3).

## Ámbito de escritura

- `src/mailquery/__init__.py`
- `src/mailquery/cli.py` (crecimiento neto `<= 0`)
- `src/mailquery/data/SKILL.md`
- `README.md`
- `README.es.md`
- `skills/mailquery/SKILL.md`
- `docs/INTERFACES.md`
- `tests/test_harness_docs.py`
- `tests/test_integration.py` (solo actualización in-place de `len(COMMANDS)` en 2 líneas, crecimiento neto `0`)
- `docs/plan/empaquetado-init-config/M09-version-mcp-y-docs-init-config.md`
- `docs/plan/empaquetado-init-config/evidence/M09.md`
- `docs/plan/empaquetado-init-config/work/M09-handoff.md`
- `docs/plan/empaquetado-init-config/work/M09-proposals.md`

## Especificación

Rangos de `docs/changes/init-y-config-cli.md`:

- `### 4. Actualización de reglas del PRD` (líneas 98–104)
- `**AC-161.**` (línea 172)
- `## Documentos consumidores` y `## Checklist de conciliación` (líneas 211–232)

## Puntos de entrada en el código

- `src/mailquery/__init__.py`: `__version__` (línea 11 en commit `80e002e`).
- `src/mailquery/cli.py`: `COMMANDS` (línea 96).
- `src/mailquery/mcp_server.py`: `TOOL_NAMES` (línea 41), `tool_definitions` (120), `build_argv` (135).
- `tests/test_integration.py`: `len(COMMANDS)` (líneas 2190 y 2397).

## Refactors previos

Ninguno (eliminar `_ALL_COMMANDS` en `cli.py` reduce líneas).

## Decisiones aplicables

- **D-03 (Justificación de tamaño de M09).** Toca 5 archivos de código/datos/tests porque `__init__.py` (1 línea de versión), `cli.py` (-1 línea neta), `test_integration.py` (2 líneas in-place) y `data/SKILL.md` (copia directa de `skills/mailquery/SKILL.md`) son ajustes triviales inseparables del cierre documental.
- **D-05 (Promoción de `cli.COMMANDS`).** Promover `"config"` e `"init"` a `cli.COMMANDS` (10 comandos) y actualizar in-place las dos aserciones de `len(COMMANDS)` en `tests/test_integration.py`.
- **D-07 (Paridad de `src/mailquery/data/SKILL.md`).** Sincronizar `src/mailquery/data/SKILL.md` con `skills/mailquery/SKILL.md`.
- **D-08 (Términos prohibidos por `_STALE_TEXT_PATTERNS`).** No usar `preflight`, `standard library only` ni `solo biblioteca estándar` en `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` ni `docs/INTERFACES.md`.

## Fases

**Tabla: Fases de M09**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Subir `__version__` a `3.0.0a7`, promover `config` e `init` a `cli.COMMANDS` y actualizar `test_integration.py` (2 líneas) | 🟢 |
| 2 | Actualizar `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `src/mailquery/data/SKILL.md` y `docs/INTERFACES.md` | 🟢 |
| 3 | Añadir `DOC-31` y `UT-MCP-26` en `tests/test_harness_docs.py` y verificar con `run-test.py one` | 🟢 |
| 4 | Compuerta final (`suite`, `verify-milestone.py`), evidencia y propuestas de cierre de unidad 2 | 🟢 |

## Pruebas

- Grupo nuevo `DOC-31` (AC-161) en `tests/test_harness_docs.py`:
  - `.01` `README.md` y `README.es.md` documentan `mailquery init`, `mailquery config` y `mailquery mailboxes --text` / `--account`.
  - `.02` `skills/mailquery/SKILL.md` y `docs/INTERFACES.md` documentan `init`, `config` y `mailboxes --text`/`--account`, y `SKILL.md` prohíbe al agente ejecutar `init` o subcomandos de escritura de `config`.
  - `.03` `mailquery.__version__ == "3.0.0a7"` y `mailquery --version` reporta `3.0.0a7`.
- Grupo nuevo `UT-MCP-26` (AC-161, RF-105, RF-106) en `tests/test_harness_docs.py`:
  - `.01` `tools/list` de `mailquery mcp serve` sigue exponiendo únicamente las 6 herramientas de lectura (`search`, `new`, `show`, `attachment`, `mailboxes`, `doctor`) y nunca incluye `init`, `config`, `skill` ni `mcp install`.
  - `.02` `build_argv("init", {})` y `build_argv("config", {})` fallan con `E_USAGE` (exit `2`).
- Comando puntual: `python3 scripts/run-test.py one tests/test_harness_docs.py`

## Documentación

`README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`.

## Actualizaciones de especificación (propuestas)

Registrar en `work/M09-proposals.md`:
- En `docs/changes/init-y-config-cli.md`: pasar `RC-01`…`RC-11` a `implementado`, marcar los 4 documentos consumidores como `actualizado` y proponer estado de unidad `implementado`.
- Definiciones de `DOC-31` y `UT-MCP-26` para `docs/tests/`.

## Compuertas

- Grupo: `python3 scripts/run-test.py one tests/test_harness_docs.py`
- Gate read-only: `python3 scripts/run-test.py one tests/test_readonly.py`
- Suite completa: `python3 scripts/run-test.py suite /tmp/mailquery-plan-empaquetado-init-config-logs/m09-suite.log`
- Cierre consolidado: `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La requerida en `RULES.md`, más: confirmación de `PKG-04` verde tras sincronizar `SKILL.md`, `test_readonly.py` verde y salida de `mailquery --version`.

## Criterio de terminado

- `__version__ == "3.0.0a7"`, `cli.COMMANDS` tiene los 10 comandos, todos los documentos consumidores actualizados y `src/mailquery/data/SKILL.md` sincronizado.
- `DOC-31`, `UT-MCP-26`, `PKG-04`, `test_readonly.py`, suite completa y `verify-milestone.py` verdes.

## Registro de avance

**Tabla: Registro de avance de M09**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-06 | 1–3 | Versión, `COMMANDS` (10), documentación y grupos DOC-31/UT-MCP-26; grupo y PKG-04 verdes. |
| 2026-12-06 | 4 | Suite 2240 (16 smoke conocidos), `verify-milestone.py` PASS sin log, evidencia y propuestas. |
