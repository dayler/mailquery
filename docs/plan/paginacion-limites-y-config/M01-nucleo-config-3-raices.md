# M01 — Núcleo de configuración en 3 raíces y `McpConfig`

- **Especificación:** `docs/changes/paginacion-limites-y-config.md` (contribuye a `AC-175`, `AC-176` sin completarlos solo).
- **Ola / lote:** 1 / 1. **Rama de lote:** `feature/paginacion-limites-y-config-batch-1`. **Rama de milestone:** `feature/paginacion-limites-y-config-m01`, creada desde el tip del lote.
- **Commit base:** `8b1d8ff897da25254a9fb237231e927ae3f80976`. **Línea base de suite:** `Ran 2265 tests in 148.187s — FAILED (failures=14, errors=2, skipped=11)` (16 fallos conocidos de `tests/test_smoke.py` por falta de Full Disk Access).
- **Depende de:** —. **Usado por:** M02, M04 (y toda la pila posterior).
- **ACs:** AC-175 (parsing y validación de `commands.mcp.max_bytes`), AC-176 (esquema válido de 3 raíces y `McpConfig`).

## Objetivo

Reorganizar el parseo de `~/.mailquery/config.toml` en las tres raíces de dominio (`[scope]`, `[commands]`, `[runtime]`), añadir `McpConfig(max_bytes=40000)` en un módulo nuevo `config_schema.py` reduciendo `config.py` por debajo de su límite base, y mantener un shim temporal de lectura para las secciones heredadas hasta el corte limpio de M06.

## Alcance

- Crear `src/mailquery/config_schema.py` con el parseo y validación de las 3 raíces (`[scope]`, `[commands]` con `url_display` y subtablas `search`/`new`/`attachments`/`mcp`, y `[runtime]` con `logging`/`lock`), incluida `McpConfig(max_bytes: int = 40000, rango 4096..10000000)` y `load_logging_config` / lectura tolerante de `commands.mcp.max_bytes` para `mcp serve` (sin lanzar ante archivo ausente o inválido).
- Extraer helpers de parseo de `src/mailquery/config.py` (`_parse_config`, `_unknown_top_level`, `_parse_logging`..`_parse_lock`, dataclasses y constantes) hacia `config_schema.py`, reexportando en `config.py` los símbolos públicos esperados por el resto del código (`Config`, `LoggingConfig`, `SearchConfig`, `NewConfig`, `AttachmentsConfig`, `ContentConfig`, `LockConfig`, `McpConfig`, `load_config`, `load_logging_config`, `load_mcp_config`).
- Incluir en `config_schema.py` un adaptador temporal marcado para retirada en M06 que acepte las 6 secciones heredadas (`[search]`, `[new]`, `[attachments]`, `[content]`, `[logging]`, `[lock]`) siempre que no colisionen con `[commands]`/`[runtime]`, para no romper la suite existente durante M01–M05 (`D-02`).
- Crear `tests/test_config_reorg.py` con el grupo `UT-CFG-11` (.01–.08).

## Fuera de alcance

- `config_writer.py` y `mailquery config` (M02).
- `mailquery init` (M03).
- Cadenas runtime en `state.py`/`engine.py`/`cli.py` y migración de fixtures existentes (M04, M05).
- Retirada definitiva del shim heredado y rechazo `E_CONFIG_INVALID` de las 6 secciones antiguas (M06).
- Inyección automática de `max_bytes` en `mcp_server.py` (M09).

## Alcance de escritura

- `src/mailquery/config_schema.py` (nuevo, `<= 800` líneas)
- `src/mailquery/config.py` (debe quedar por debajo de sus `1.238` líneas base)
- `tests/test_config_reorg.py` (nuevo, `<= 1.050` líneas)
- `docs/plan/paginacion-limites-y-config/M01-nucleo-config-3-raices.md`
- `docs/plan/paginacion-limites-y-config/evidence/M01.md`
- `docs/plan/paginacion-limites-y-config/work/M01-handoff.md`
- `docs/plan/paginacion-limites-y-config/work/M01-proposals.md`

## Especificación

Rangos de `docs/changes/paginacion-limites-y-config.md` en el commit base:

- Bloque 3 (`commands.mcp.max_bytes`): L78–L89
- Bloque 4 (reorganización 3 raíces): L91–L110
- Requerimientos `RF-110` y `RF-111`: L153–L180
- Decisiones de arquitectura `ADR-58`: L186–L187
- Criterios `AC-175` y `AC-176`: L208–L211

## Puntos de entrada en el código

- `src/mailquery/config.py`: `DEFAULT_*` (L37–L108), `LoggingConfig`..`Config` (L133–L220), `load_config` (L282), `load_logging_config` (L319), `_parse_config` (L344), `_unknown_top_level` (L370), `_parse_logging`..`_parse_lock` (L451–L698).

## Refactors previos

Extraer la lógica de esquemas y parseo de tablas de `src/mailquery/config.py` (`1.238` líneas) a `src/mailquery/config_schema.py` para respetar la regla de no crecimiento de archivos legacy (`D-08`) preservando la API pública mediante reexportación en `config.py`.

## Decisiones aplicables

- **D-02:** Estrategia Expand-Migrate-Contract (shim temporal heredado en M01 hasta M05, retirado en M06).
- **D-08:** Ningún archivo legacy sobre su límite puede crecer.

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Extraer parseo de esquemas a `config_schema.py`, implementar 3 raíces, `McpConfig` y shim temporal, reexportar en `config.py` | ✅ |
| 2 | Implementar `tests/test_config_reorg.py` (`UT-CFG-11.01`–`.08`) y verificar `run-test.py one` + `tests/test_config.py` | ✅ |
| 3 | Correr compuerta final (`suite`, `cov`, `verify-milestone.py`), redactar evidencia y propuestas para `docs/tests/cli-config.md` | ✅ |

## Pruebas

- Nuevo archivo `tests/test_config_reorg.py`, próximo grupo libre `UT-CFG-11` (`Requisitos: RF-110, RF-111, AC-175, AC-176`):
  - `UT-CFG-11.01` (P): `Config` vacío/ausente toma defaults exactos (`commands.mcp.max_bytes = 40000`, `commands.url_display = "neutralize"`, `runtime.lock.backoff_factor = 2.0`).
  - `UT-CFG-11.02` (P): Tabla completa de 3 raíces (`[scope."..."]`, `[commands]` + subtablas, `[runtime]` + subtablas) parsea sus 19 claves escalares correctamente.
  - `UT-CFG-11.03` (B): `commands.mcp.max_bytes` acepta los bordes `4096` y `10000000`, y rechaza `4095`, `10000001`, `"4096"` y `True` con `E_CONFIG_INVALID` (exit 2).
  - `UT-CFG-11.04` (P): `load_mcp_config(home)` lee `commands.mcp.max_bytes` por llamada y retorna `40000` si falta el archivo o el valor es inválido sin lanzar excepción.
  - `UT-CFG-11.05` (N): Subtabla o clave desconocida dentro de `[commands]` o `[runtime]` ⇒ `E_CONFIG_INVALID` (exit 2).
  - `UT-CFG-11.06` (N): Mezclar en el mismo archivo una sección heredada (p. ej. `[search]`) y su equivalente nueva (`[commands.search]`) ⇒ `E_CONFIG_INVALID`.
  - `UT-CFG-11.07` (P): `[commands].url_display` antes y después de subtablas `[commands.search]` y tipos escalares inválidos (`commands = "bad"`).
  - `UT-CFG-11.08` (P): Shim temporal mantiene compatibilidad con `tests/test_config.py` hasta su retirada en M06.
- Comandos: `python3 scripts/run-test.py one tests/test_config_reorg.py` y `python3 scripts/run-test.py one tests/test_config.py`.

## Documentación

Ninguna en código/README (solo propuestas de catálogo en `work/M01-proposals.md`).

## Actualizaciones de especificación

Proponer en `work/M01-proposals.md` la definición del grupo `UT-CFG-11.01`–`.08` para añadirlo a `docs/tests/cli-config.md`, registrar `tests/test_config_reorg.py` y el prefijo `UT-CFG-11` en `docs/tests/TEST-CATALOG.md` y actualizar `docs/tests/acceptance-matrix.md`.

## Compuertas

- `python3 scripts/run-test.py one tests/test_config_reorg.py`
- `python3 scripts/run-test.py one tests/test_config.py`
- `python3 scripts/run-test.py suite /tmp/mailquery-plan-paginacion-limites-y-config-logs/m01-suite.log`
- `python3 scripts/run-test.py cov /tmp/mailquery-plan-paginacion-limites-y-config-logs/m01-cov.log --include=src/mailquery/config_schema.py,src/mailquery/config.py`
- `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La indicada en la sección "Evidencia" de `RULES.md`, incluyendo conteo de líneas de `config.py` (<= 1238) y `config_schema.py` (<= 800).

## Definición de hecho

- `config_schema.py` parsea todas las claves de `[scope]`, `[commands]` (incluido `mcp.max_bytes = 40000`) y `[runtime]` y `config.py` encoge respecto de su línea base.
- `UT-CFG-11.01`–`.08` y toda la suite existente pasan en verde sin regresiones.
- `verify-milestone.py`, evidencia y propuestas quedan confirmados en `feature/paginacion-limites-y-config-m01`.

## Bitácora de progreso

**Tabla: Bitácora de progreso de M01**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-09 | 1 | `config_schema.py` (763 líneas) con 3 raíces, `McpConfig` y shim; `config.py` reducido a 706 líneas. |
| 2026-12-09 | 2 | `tests/test_config_reorg.py` (287 líneas): 8 tests en verde; `tests/test_config.py`, `test_config_writer.py`, `test_config_cli.py` e `test_init_wizard.py` en verde. |
| 2026-12-09 | 3 | `suite` 2273 tests sin fallos nuevos, cobertura 95.0%/98.8% y `verify-milestone.py` PASS; evidencia, propuestas y relevo en `docs/plan/paginacion-limites-y-config/`. |
