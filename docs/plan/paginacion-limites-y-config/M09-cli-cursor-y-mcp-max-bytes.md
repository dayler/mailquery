# M09 — MCP `commands.mcp.max_bytes` automático y ocultación de `raw_cursor`

- **Especificación:** `docs/changes/paginacion-limites-y-config.md` (`AC-172` MCP `tools/list` y `AC-175` completo).
- **Ola / lote:** 7 / 3. **Rama de lote:** `feature/paginacion-limites-y-config-batch-3`. **Rama de milestone:** `feature/paginacion-limites-y-config-m09`, creada desde el tip del lote.
- **Commit base:** 8c4599f86cc5d5b1f23f81fc22f9f8fa238c8027. **Línea base de suite:** `Ran 2308 tests in 145.268s — FAILED (failures=14, errors=2, skipped=11)`; los 16 fallos de `tests/test_smoke.py` por `E_PERMISSION` sin Full Disk Access son conocidos.
- **Depende de:** M08 (CLI `--cursor`/`--raw-cursor` y motor de cursor integrados). **Usado por:** M10.
- **ACs:** AC-172 (`tools/list` de `search` expone `cursor` y oculta `raw_cursor`), AC-175 (MCP inyecta `commands.mcp.max_bytes = 40000`, omite en `search --count`, precedencia, recarga por llamada, CLI sin default).

## Objetivo

Ocultar `raw_cursor` en `mcp_server.py` manteniendo `cursor` visible en `search`, activar el tope automático `commands.mcp.max_bytes` (default `40000`) en `_tools_call` para `search` (sin `count: true`), `new` y `show`, actualizar `SERVER_INSTRUCTIONS`, y verificar toda la superficie MCP en `tests/test_mcp_max_bytes.py`.

## Alcance

- En `src/mailquery/mcp_server.py` (`602` líneas base, mantener `<= 800`):
  - Añadir `"raw_cursor"` a `_SKIPPED_ACTIONS` (o `_HIDDEN_PARAMETERS["search"]`) para ocultarlo del esquema MCP de `search` manteniendo `cursor` visible como `string` opcional.
  - Actualizar `SERVER_INSTRUCTIONS` con `[commands.search].allow_include_mailbox`, paginación por `cursor`/`next_cursor`, tope automático `max_bytes` (`40000` por defecto, configurable en `commands.mcp.max_bytes`, excluido en `search --count`) y restricción de `count` a escaneos costosos de cuerpo.
  - En `_tools_call` (manteniendo `build_argv` puro, `D-10`): cuando `tool in {"search", "new", "show"}`, `"max_bytes" not in arguments` y NO ocurra `tool == "search" and arguments.get("count") is True`, leer `load_mcp_config(app_home()).max_bytes` (tolerante a errores → `40000`) e insertar `f"--max-bytes={effective_max}"` en `cli_arguments.index(name) + 1` (siguiendo exactamente el patrón de `_with_doctor_json` en `L223`, inmediatamente después del nombre del subcomando, detrás de `--log-level=<nivel>` si está presente, y **antes** de `--` en `show`). Si `max_bytes` viene explícito en `arguments` (incluyendo junto a `count: true`), mantenerlo sin inyección extra.
- Crear `tests/test_mcp_max_bytes.py` (`<= 1.050`) con `UT-MCP-27.01`–`.09` y `UT-CLI-27.01` (verificando ausencia de tope automático en CLI directa).
- Actualizar en `tests/test_mcp_server.py` (L414, L423 [`UT-MCP-04.02`: `["--compact", "--log-level=debug", "search", "--max-bytes=40000", "--since=1w"]`], L463, L1307, L1539, L1543, L1894, L1957, L1986; sin crecer sobre `1.989`) y `tests/test_mcp_matches.py` (solo L168, L240 `runner.calls`, `<= 1.050`) para reflejar la inyección automática de `--max-bytes=40000` en `_tools_call`.

## Fuera de alcance

- `cli.py`, `cli_validation.py`, `cursor.py`, `search.py` (completados en M08).
- `cli_help.py`, `SKILL.md`, `README*`, `docs/INTERFACES.md`, `scripts/install.*` y `__version__` (M10).

## Alcance de escritura

- `src/mailquery/mcp_server.py` (`<= 800`)
- `tests/test_mcp_max_bytes.py` (nuevo, `<= 1.050`)
- `tests/test_mcp_server.py` (sin crecer sobre `1.989`, solo `runner.calls` afectadas)
- `tests/test_mcp_matches.py` (`<= 1.050`, solo `runner.calls` afectadas)
- `docs/plan/paginacion-limites-y-config/M09-cli-cursor-y-mcp-max-bytes.md`
- `docs/plan/paginacion-limites-y-config/evidence/M09.md`
- `docs/plan/paginacion-limites-y-config/work/M09-handoff.md`
- `docs/plan/paginacion-limites-y-config/work/M09-proposals.md`

## Especificación

Rangos de `docs/changes/paginacion-limites-y-config.md`:

- Bloque 1 (MCP `cursor` vs `raw_cursor`): L32–L35
- Bloque 3 (`commands.mcp.max_bytes` automático): L78–L85
- Requerimientos `RF-108` (opción MCP) y `RF-110`: L129–L130, L153–L165
- Criterios `AC-172` (c) y `AC-175`: L202–L203, L208–L209

## Puntos de entrada en el código

- `src/mailquery/mcp_server.py`: `SERVER_INSTRUCTIONS` (L30), `_HIDDEN_PARAMETERS` (L47), `_SKIPPED_ACTIONS` (L54), `_tools_call` (L466).
- `tests/test_mcp_server.py`: L414, L423 (`UT-MCP-04.02`), L463, L1307, L1539, L1543, L1894, L1957, L1986.
- `tests/test_mcp_matches.py`: L168, L240.

## Refactors previos

Ninguno (`1` archivo `src/`, `2` nuevos grupos máximos, `4` archivos de código/test en total — sin excepción de tamaño requerida).

## Decisiones aplicables

- **D-08:** `test_mcp_server.py` no puede crecer sobre `1.989` líneas.
- **D-10:** Mantener `build_argv` puro; inyectar `--max-bytes=<efectivo>` en `_tools_call` antes de `--` en `show`, excluyendo `search` con `count: true`.

## Fases

**Tabla: Fases de M09**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Actualizar `mcp_server.py` (`_SKIPPED_ACTIONS`, `SERVER_INSTRUCTIONS`, inyección segura en `_tools_call`) | ✅ |
| 2 | Crear `tests/test_mcp_max_bytes.py` y ajustar `runner.calls` en `test_mcp_server.py` y `test_mcp_matches.py` | ✅ |
| 3 | Correr `one`, `suite`, `cov`, `verify-milestone.py`, evidencia y propuestas | ✅ |

## Pruebas

- Nuevo archivo `tests/test_mcp_max_bytes.py`:
  - `UT-MCP-27` (`Requisitos: RF-108, RF-110, AC-167, AC-172, AC-175`):
    - `.01` (P): `search` sin `count`, `new` y `show` omitiendo `max_bytes` en MCP inyectan `--max-bytes=40000` tras el subcomando (detrás de `--log-level=debug` si se pasa, y antes de `--` seguido de `-weird-uid` en `show`).
    - `.02` (P): `search` con `count: true` y sin `max_bytes` NO inyecta `--max-bytes` y ejecuta con éxito en MCP.
    - `.03` (N): `search` con `count: true` y `max_bytes: 10000` explícito reenvía `--max-bytes=10000` y devuelve `E_USAGE`.
    - `.04` (P): `commands.mcp.max_bytes = 24576` en `config.toml` aplica al omitir `max_bytes` en MCP; editar `config.toml` en disco surte efecto desde la siguiente `tools/call` sin reiniciar el servidor.
    - `.05` (P): Pasar `max_bytes: 12000` en la llamada MCP prevalece sobre `commands.mcp.max_bytes`.
    - `.06` (P): `mcp serve` arranca sin error cuando falta `config.toml` o tiene `commands.mcp.max_bytes = "bad"`, y la llamada al hijo reporta `E_CONFIG_INVALID`.
    - `.07` (P): Paginación completa `search` vía MCP encadenando `next_cursor` → `cursor` con truncado automático por `max_bytes` sin exceder `N − 1` bytes en `content[0].text`.
    - `.08` (P): `tools/list` de `search` expone `cursor` (`type: "string"`) y oculta `raw_cursor`.
    - `.09` (P): `SERVER_INSTRUCTIONS` documenta `cursor`/`next_cursor`, `commands.mcp.max_bytes` / `40000`, restricción de `count` y `[commands.search].allow_include_mailbox`.
  - `UT-CLI-27` (`Requisitos: RF-110, AC-175`):
    - `.01` (P): CLI directa `search` / `new` / `show` sin `--max-bytes` no aplica tope automático de `40000`.
- Comandos: `python3 scripts/run-test.py one tests/test_mcp_max_bytes.py`, `python3 scripts/run-test.py one tests/test_mcp_server.py`, `python3 scripts/run-test.py one tests/test_mcp_matches.py`.

## Documentación

`SERVER_INSTRUCTIONS` en `src/mailquery/mcp_server.py`.

## Actualizaciones de especificación

Proponer en `work/M09-proposals.md`: grupo `UT-MCP-27` (`docs/tests/mcp-server.md`), `UT-CLI-27` (`docs/tests/cli-config.md`), registro de `tests/test_mcp_max_bytes.py` / `UT-MCP-27` / `UT-CLI-27` en `docs/tests/TEST-CATALOG.md`, y `docs/tests/acceptance-matrix.md`.

## Compuertas

- `python3 scripts/run-test.py one tests/test_mcp_max_bytes.py`
- `python3 scripts/run-test.py one tests/test_mcp_server.py`
- `python3 scripts/run-test.py one tests/test_mcp_matches.py`
- `python3 scripts/run-test.py suite /tmp/mailquery-plan-paginacion-limites-y-config-logs/m09-suite.log`
- `python3 scripts/run-test.py cov /tmp/mailquery-plan-paginacion-limites-y-config-logs/m09-cov.log --include=src/mailquery/mcp_server.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La de `RULES.md`, incluyendo confirmación de `mcp_server.py <= 800` y `test_mcp_server.py <= 1989`.

## Definición de hecho

- `cursor` expuesto y `raw_cursor` oculto en MCP, inyección automática `commands.mcp.max_bytes` operativa (excluido `search --count`, antes de `--` en `show`) y toda la suite en verde.

## Bitácora de progreso

**Tabla: Bitácora de progreso de M09**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-09 | 1 | `raw_cursor` oculto, `SERVER_INSTRUCTIONS` ampliadas e inyección de `--max-bytes` en `_tools_call`; `mcp_server.py` en 632 líneas. |
| 2026-12-09 | 2 | `test_mcp_max_bytes.py` (10 casos) y `runner.calls` actualizados; `test_mcp_server.py` en 1979 líneas. |
| 2026-12-09 | 3 | `one` en verde (`10`/`98`/`6`); `suite` `Ran 2318 tests — FAILED (failures=14, errors=2, skipped=11)` solo con los fallos conocidos; `cov` 94.3% en `mcp_server.py`; `verify-milestone.py` `PASS`. Evidencia, propuestas y relevo escritos. |
