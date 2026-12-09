# M10 — Docs, `SKILL.md`, scripts, versión `3.0.0a8` y cierre de pruebas

- **Especificación:** `docs/changes/paginacion-limites-y-config.md` (`AC-178` completo; cierra la unidad `paginacion-limites-y-config`).
- **Ola / lote:** 8 / 3. **Rama de lote:** `feature/paginacion-limites-y-config-batch-3`. **Rama de milestone:** `feature/paginacion-limites-y-config-m10`, creada desde el tip del lote.
- **Commit base:** `bb49e5778fdd6d0283e9ab24e4dd588953856d66`. **Línea base de suite:** `Ran 2318 tests in 139.751s — FAILED (failures=14, errors=2, skipped=11)`.
- **Depende de:** M09 (toda la funcionalidad y contratos implementados). **Usado por:** — (cierra lote 3).
- **ACs:** AC-178 (completo: `--help`, `SKILL.md` + copia embebida, `README.md`/`README.es.md`, `INTERFACES.md`, recetas, threat-model, scripts de instalación, `mailquery.__version__ = "3.0.0a8"` sin repetir alpha en docs, suite completa en verde).

## Objetivo

Actualizar toda la documentación consumidora, las ayudas `--help` finales en `cli_help.py`, `skills/mailquery/SKILL.md` (sincronizado con `src/mailquery/data/SKILL.md`), `README.md` / `README.es.md`, `docs/INTERFACES.md`, recetas, `threat-model.md`, los scripts de instalación deprecados, incrementar `mailquery.__version__` a `"3.0.0a8"`, alinear las aserciones documentales de `tests/` (incluidas `DOC-11.01` y `test_integration.py`) y añadir el grupo `DOC-32`.

## Alcance

- Incrementar `mailquery.__version__` en `src/mailquery/__init__.py` (L11) de `"3.0.0a7"` a `"3.0.0a8"`, sin mencionar `3.0.0a8` en `README*`, `SKILL.md`, `INTERFACES.md` ni `docs/prd/` (§22.3).
- Actualizar `src/mailquery/cli_help.py` (ayudas de `search`, `mcp`, `mcp serve`: `--cursor`, `--raw-cursor`, límites `500`/`200`, `at most 100 groups`, `commands.mcp.max_bytes = 40000` automático y exclusión de `raw_cursor`).
- Actualizar y mantener idénticas byte a byte `skills/mailquery/SKILL.md` y `src/mailquery/data/SKILL.md`: paginación `--cursor`/`next_cursor`, límites `500`/`200` y `100` grupos, tope automático `40000` en MCP, recomendación explícita de `--max-bytes 32768` en CLI por shell, y rutas `[commands.*]` / `[runtime.*]`.
- Actualizar en el mismo cambio `README.md` y `README.es.md` (contenido equivalente en ambos idiomas): `--cursor`/`next_cursor`, `--raw-cursor`, límites `500`/`200`/`100`, `commands.mcp.max_bytes = 40000` en MCP, esquema completo de 3 raíces en `config.toml` y ejemplos de `mailquery config` con rutas nuevas.
- Actualizar `docs/INTERFACES.md` (`config_schema.py`, `cursor.py`, `config_writer.py`, `config_cli.py`, `mcp_server.py`, `search.py` con búsqueda binaria y firmas/errores actuales), `docs/recipes/01-new-mail-digest.md`, `docs/recipes/02-search-invoices.md`, `docs/security/threat-model.md`, `scripts/install.sh` y `scripts/install.ps1` (sustituir `[attachments]` por `[commands.attachments]`).
- Actualizar aserciones documentales obsoletas en:
  - `tests/test_packaging.py` (`DOC-18.01`, `DOC-26.*`, `DOC-27.01` L671: `[logging].json` → `[runtime.logging].json`, `[search].max_age` → `[commands.search].max_age`, `[search].max_scan` → `[commands.search].max_scan`, etc.; `<= 1.050`).
  - `tests/test_group_count.py` (`DOC-11.01`, L1523: `"at most 50 groups"` → `"at most 100 groups"`; sin crecer sobre `1.830`).
  - `tests/test_integration.py` (`DOC-01.03` L1901 `"[attachments]"`, `DOC-19.01` L2327–2347 `[content]`/`[lock]`, `DOC-20.01` L2466 `"50 threads"`, `DOC-24.01`/`.02` L2782, L2786, L2788, L2794, L2796, L2824 `"--until"` / `"no config.toml key"`; sin crecer sobre `2.927`).
- Crear `tests/test_docs_paginacion_config.py` (`DOC-32.01`–`.08`) verificando sincronización `README*`, paridad `SKILL.md` y `config.example.toml` repo/embebido, ausencia de textos obsoletos (`CL-06`), ayudas `--help`, versión `3.0.0a8` (sin repetir en docs) y validez sintáctica de `scripts/install.sh`.

## Fuera de alcance

- Modificar `docs/prd/*` o conciliar `docs/changes/paginacion-limites-y-config.md` (lo ejecuta el orquestador en el cierre local del lote 3 con `docs/assets/reconciler-brief.md`).

## Alcance de escritura

- `src/mailquery/__init__.py` (`<= 800`)
- `src/mailquery/cli_help.py` (`<= 800`)
- `src/mailquery/data/SKILL.md`
- `skills/mailquery/SKILL.md`
- `README.md`
- `README.es.md`
- `docs/INTERFACES.md`
- `docs/recipes/01-new-mail-digest.md`
- `docs/recipes/02-search-invoices.md`
- `docs/security/threat-model.md`
- `scripts/install.sh` (`<= 800`)
- `scripts/install.ps1`
- `tests/test_packaging.py` (`<= 1.050`)
- `tests/test_integration.py` (sin crecer sobre `2.927`, `DOC-01.03`, `DOC-19.01`, `DOC-20.01`, `DOC-24.01`/`.02`, y `_normalize` en la parte B)
- `tests/test_group_count.py` (sin crecer sobre `1.830`, solo `DOC-11.01` L1523)
- `tests/test_docs_paginacion_config.py` (nuevo, `<= 1.050`)
- `src/mailquery/cli.py` (parte B, `D-18`: solo `_emit_doctor_report`, sin crecimiento)
- `tests/test_doctor.py` (parte B: solo aserciones del payload de `doctor`)
- `tests/test_outlook.py` (parte B: solo `UT-DR-10.02`, sin crecimiento)
- `tests/fixtures/expected/doctor.json` y `tests/fixtures/expected/outlook/doctor.json` (parte B)
- `docs/plan/paginacion-limites-y-config/M10-docs-skill-scripts-y-version-alpha.md`
- `docs/plan/paginacion-limites-y-config/evidence/M10.md`
- `docs/plan/paginacion-limites-y-config/work/M10-handoff.md`
- `docs/plan/paginacion-limites-y-config/work/M10-proposals.md`

## Especificación

Rangos de `docs/changes/paginacion-limites-y-config.md`:

- Bloque 5 (Documentación, ayudas CLI, MCP, SKILL, versión alpha y pruebas): L112–L120
- Requerimiento `RF-111` (Consistencia documental y versión): L179–L180
- Criterio `AC-178`: L214–L218

## Puntos de entrada en el código

- `src/mailquery/__init__.py`: `__version__` (L11).
- `src/mailquery/cli_help.py`: ayuda de `search` (`L54–L90`, `"at most 50 groups"` en `L79`) y `mcp`.
- `tests/test_packaging.py`: `DOC-18.01` (`L296+`), `DOC-26` (`L482+`), `DOC-27.01` (`L671`).
- `tests/test_group_count.py`: `DOC-11.01` (`L1523`).
- `tests/test_integration.py`: `DOC-01.03` (`L1901`), `DOC-19.01` (`L2327–2347`), `DOC-20.01` (`L2466`), `DOC-24.01`/`.02` (`L2782–L2824`).
- `scripts/install.sh`: L46, L321; `scripts/install.ps1`: L16, L394.

## Refactors previos

Ninguno (justificado en `D-07`: agrupación de sincronización documental, ayudas, scripts y versión alpha `3.0.0a8`).

## Decisiones aplicables

- **D-07:** Cobertura conjunta de documentos consumidores, `DOC-11.01`, `test_integration.py`, scripts y versión alpha `3.0.0a8`.
- **D-08:** `tests/test_integration.py <= 2927`, `tests/test_group_count.py <= 1830`, `tests/test_packaging.py <= 1050`.

## Fases

**Tabla: Fases de M10**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `__init__.py` (`3.0.0a8`), `cli_help.py`, `SKILL.md` (repo + embebido) y `scripts/install.*` | ✅ |
| 2 | Actualizar `README.md`, `README.es.md`, `docs/INTERFACES.md`, `docs/recipes/*` y `docs/security/threat-model.md` | ✅ |
| 3 | Actualizar `test_packaging.py`, `test_group_count.py` (`DOC-11.01`) y `test_integration.py`; crear `tests/test_docs_paginacion_config.py` (`DOC-32`); correr compuertas | ✅ |

## Pruebas

- Nuevo archivo `tests/test_docs_paginacion_config.py` (`DOC-32`, `Requisitos: RF-108..RF-111, AC-178`):
  - `.01` (P): `skills/mailquery/SKILL.md == src/mailquery/data/SKILL.md` y documenta `--cursor`, `next_cursor`, `500`/`200`, `100` grupos, `40000` en MCP, `--max-bytes 32768` para shell y 3 raíces de `config.toml`.
  - `.02` (P): `docs/config.example.toml == src/mailquery/data/config.example.toml` y solo usa `[scope]`, `[commands]` y `[runtime]` (incluido `[commands.mcp] max_bytes = 40000`).
  - `.03` (P): `README.md` y `README.es.md` documentan ambos `--cursor`, `next_cursor`, `--raw-cursor`, límites `500`/`200`/`100`, `commands.mcp.max_bytes`, las 3 raíces y ejemplos de `mailquery config`.
  - `.04` (P): Cero textos obsoletos (`CL-06`) en `README*`, `SKILL.md`, `docs/INTERFACES.md`, `docs/recipes/*`, `docs/security/threat-model.md` y `scripts/install.*`.
  - `.05` (P): Ayudas `--help` (raíz, `search`, `mcp`, `mcp serve`, `init`, `config`) reflejan los nuevos límites, `--cursor`, `--raw-cursor`, `commands.mcp.max_bytes = 40000` y las rutas de 3 raíces.
  - `.06` (P): `mailquery.__version__ == "3.0.0a8"`, visible en `mailquery --version`, `doctor --json` y `mcp serve` `initialize`, y `"3.0.0a8"` NO aparece en `README*`, `SKILL.md`, `INTERFACES.md` ni `docs/prd/`.
  - `.07` (P): Todos los comandos `mailquery search` de ejemplo en `README*` y `SKILL.md` siguen incluyendo `--since` y usan sintaxis válida.
  - `.08` (P): `sh -n scripts/install.sh` (y `shellcheck` si está instalado) pasa sin errores tras la actualización.
- Comandos: `python3 scripts/run-test.py one tests/test_docs_paginacion_config.py`, `python3 scripts/run-test.py one tests/test_packaging.py`, `python3 scripts/run-test.py one tests/test_install_scripts.py`, `python3 scripts/run-test.py one tests/test_group_count.py`, `python3 scripts/run-test.py one tests/test_integration.py`.

## Documentación

`README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `src/mailquery/data/SKILL.md`, `docs/INTERFACES.md`, `docs/recipes/01-new-mail-digest.md`, `docs/recipes/02-search-invoices.md`, `docs/security/threat-model.md` y `src/mailquery/cli_help.py`.

## Actualizaciones de especificación

Proponer en `work/M10-proposals.md`: grupo `DOC-32` (`docs/tests/docs-packaging.md`), actualización de `DOC-11.01` (`docs/tests/groups.md`) y `DOC-01`/`19`/`20`/`24` (`docs/tests/end-to-end.md` / `docs/tests/docs-packaging.md`), registro de `tests/test_docs_paginacion_config.py` / `DOC-32` en `docs/tests/TEST-CATALOG.md`, actualización de `docs/tests/acceptance-matrix.md` y estados finales (`actualizado`) de todos los documentos consumidores en `docs/changes/paginacion-limites-y-config.md`.

## Compuertas

- `python3 scripts/run-test.py one tests/test_docs_paginacion_config.py`
- `python3 scripts/run-test.py one tests/test_packaging.py`
- `python3 scripts/run-test.py one tests/test_install_scripts.py`
- `python3 scripts/run-test.py one tests/test_group_count.py`
- `python3 scripts/run-test.py one tests/test_integration.py`
- `python3 scripts/run-test.py suite /tmp/mailquery-plan-paginacion-limites-y-config-logs/m10-suite.log`
- `python3 scripts/run-test.py cov /tmp/mailquery-plan-paginacion-limites-y-config-logs/m10-cov.log --include=src/mailquery/__init__.py,src/mailquery/cli_help.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La de `RULES.md`, incluyendo salida de `mailquery --version` (`3.0.0a8`), verificación de `CL-06` y conteo de líneas de `test_group_count.py <= 1830` y `test_integration.py <= 2927`.

## Definición de hecho

- Toda la documentación consumidora, ayudas CLI, scripts de instalación y tests documentales quedan actualizados y en verde con versión `3.0.0a8`.

## Bitácora de progreso

**Tabla: Bitácora de progreso de M10**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-09 | 1–3 | Documentos, ayudas, skill, scripts y versión `3.0.0a8` actualizados; DOC-32 creado. Suite con los 16 fallos de entorno conocidos; `suite`, `cov` y `verify-milestone` conforme a los fallos conocidos. Ver `evidence/M10.md` y `work/M10-proposals.md`. |
| 2026-12-09 | 3 (parte B) | `doctor --json` expone `version` con `mailquery.__version__` con y sin `--failures` y en el tiempo de agotado de Outlook; `cli.py` no crece (3.288 → 3.286); orden de claves del payload alineado en `test_doctor.py`, `test_outlook.py` y los dos goldens de `doctor`; DOC-32.06 verifica `version == "3.0.0a8"`. Compuertas en verde salvo los 16 fallos de entorno; cobertura de `cli.py` 92,7 %. |
