# M01 — Recursos embebidos en el wheel (`importlib.resources`)

- **Especificación:** `docs/changes/empaquetado-e-instaladores-harness.md` (contribuye sin completarla sola).
- **Ola / lote:** 1 / 1. **Rama de lote:** `feature/empaquetado-init-config-batch-1`. **Rama de milestone:** `feature/empaquetado-init-config-m01`, creada desde el tip del lote.
- **Commit base:** `73d29cb`. **Línea base de suite:** `Ran 2157 tests in 149.579s — FAILED (failures=14, errors=2, skipped=12)` (develop @ `73d29cb`; los 16 fallos/errores son los conocidos de `tests/test_smoke.py` por permisos de macOS).
- **Depende de:** —. **Usado por:** M02, M05.
- **ACs:** AC-146 (completo: recursos embebidos `config.example.toml` y `SKILL.md` leídos vía `importlib.resources` desde wheel aislado, idénticos byte a byte a los del repositorio).

## Objetivo

Empaquetar `config.example.toml` y `SKILL.md` como recursos embebidos en `src/mailquery/data/` accesibles mediante `importlib.resources`, y exponer helpers de lectura en `src/mailquery/resources.py` sin depender del directorio de trabajo ni de un clon del repositorio.

## Alcance

- Crear el subpaquete `src/mailquery/data/` (`__init__.py`, `config.example.toml` copiado de `docs/config.example.toml`, `SKILL.md` copiado de `skills/mailquery/SKILL.md`).
- Configurar `[tool.setuptools.package-data]` en `pyproject.toml` para incluir `config.example.toml` y `SKILL.md` en el wheel (`"mailquery.data" = ["config.example.toml", "SKILL.md"]`).
- Crear `src/mailquery/resources.py` con funciones puras de lectura vía `importlib.resources.files("mailquery.data")`:
  - `read_config_example() -> str` (UTF-8)
  - `read_skill_markdown() -> str` (UTF-8)
  - `skill_resource_path() -> str` (ruta resuelta del recurso embebido o indicador `"package:mailquery.data/SKILL.md"` si el paquete se carga desde zip/wheel no descomprimido).
- Añadir grupo de pruebas `PKG-04` en `tests/test_packaging.py`.

## Fuera de alcance

- Subcomandos `mailquery mcp install` y `mailquery skill install` (M02).
- Deprecación de scripts de instalación (M03) y actualización de READMEs / `SKILL.md` (M04).

## Ámbito de escritura

- `pyproject.toml`
- `src/mailquery/resources.py` (nuevo)
- `src/mailquery/data/__init__.py` (nuevo)
- `src/mailquery/data/config.example.toml` (nuevo)
- `src/mailquery/data/SKILL.md` (nuevo)
- `tests/test_packaging.py`
- `docs/plan/empaquetado-init-config/M01-recursos-embebidos.md`
- `docs/plan/empaquetado-init-config/evidence/M01.md`
- `docs/plan/empaquetado-init-config/work/M01-handoff.md`
- `docs/plan/empaquetado-init-config/work/M01-proposals.md`

## Especificación

Rangos de `docs/changes/empaquetado-e-instaladores-harness.md`:

- `### 1. Recursos embebidos en el paquete y deprecación de scripts` (líneas 32–38)
- `**RF-101. Recursos embebidos en el paquete y scripts de instalación deprecados.**` (líneas 124–134)
- `**AC-146.**` (línea 169)

## Puntos de entrada en el código

- `pyproject.toml` (`[tool.setuptools]`, líneas 44–53 en commit `80e002e`)
- `docs/config.example.toml` (fuente de verdad de la plantilla)
- `skills/mailquery/SKILL.md` (fuente de verdad de la skill)
- `tests/test_packaging.py` (873 líneas en commit `80e002e`; tope `<= 1.050` líneas)

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03 (Justificación de tamaño de M01).** Incluye 4 archivos bajo `src/` porque `data/__init__.py` es un marcador vacío y `config.example.toml` / `SKILL.md` son copias estáticas verificadas por un único grupo (`PKG-04`).
- **D-07 (Paridad de `src/mailquery/data/SKILL.md`).** `src/mailquery/data/SKILL.md` y `src/mailquery/data/config.example.toml` deben coincidir byte a byte con `skills/mailquery/SKILL.md` y `docs/config.example.toml`.

## Fases

**Tabla: Fases de M01**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Crear `src/mailquery/data/` y `src/mailquery/resources.py`, actualizar `pyproject.toml` | 🟢 |
| 2 | Añadir `PKG-04` en `tests/test_packaging.py` y ejecutar `run-test.py one` | 🟢 |
| 3 | Compuerta final (`suite`, `cov`, `verify-milestone.py`), evidencia y propuestas | 🟢 |

## Pruebas

- Grupo nuevo `PKG-04` (AC-146, RF-101) en `tests/test_packaging.py`:
  - `test_pkg_04_01_embedded_resources_match_repo_byte_for_byte`: verifica que `read_config_example()` y `read_skill_markdown()` coinciden byte a byte (UTF-8) con `docs/config.example.toml` y `skills/mailquery/SKILL.md`, y que `skill_resource_path()` devuelve una cadena no vacía.
  - `test_pkg_04_02_built_wheel_reads_resources_isolated`: funciona offline sin requerir `setuptools` instalado: comprueba `[tool.setuptools.package-data]` en `pyproject.toml`, prepara un árbol limpio de paquete `mailquery` (solo `.py` y archivos declarados en `package-data`) en un directorio temporal, lanza un subproceso con `PYTHONPATH=<árbol>` y `cwd=<directorio vacío fuera del repo>` y confirma que `mailquery.resources.read_config_example()` y `read_skill_markdown()` devuelven exactamente los mismos bytes que el repositorio (si `setuptools.build_meta` está importable en el entorno, valida también la lista de miembros del wheel real).
- Comando puntual: `python3 scripts/run-test.py one tests/test_packaging.py`

## Documentación

Ninguna (los documentos consumidores se actualizan en M04).

## Actualizaciones de especificación (propuestas)

Registrar en `work/M01-proposals.md`: contribución a `RC-02` / `RC-07` / `RC-08` (parcial, pendiente M02–M04) y definición del grupo `PKG-04` para `docs/tests/packaging.md` y `docs/tests/acceptance-matrix.md`.

## Compuertas

- Grupo: `python3 scripts/run-test.py one tests/test_packaging.py`
- Suite completa: `python3 scripts/run-test.py suite /tmp/mailquery-plan-empaquetado-init-config-logs/m01-suite.log`
- Cobertura: `python3 scripts/run-test.py cov /tmp/mailquery-plan-empaquetado-init-config-logs/m01-cov.log --include=src/mailquery/resources.py`
- Cierre consolidado: `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La requerida en `RULES.md`, más: listado de recursos confirmados dentro del wheel generado y conteo final de líneas de `tests/test_packaging.py` (`<= 1.050`).

## Criterio de terminado

- `src/mailquery/resources.py` y `src/mailquery/data/` creados y declarados en `pyproject.toml`.
- `PKG-04.01` y `PKG-04.02` pasan sin red externa y fuera del directorio del repo.
- Suite completa y `verify-milestone.py` verdes; evidencia y propuestas confirmadas.

## Registro de avance

**Tabla: Registro de avance de M01**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-06 | 1 | Recursos copiados byte a byte, `resources.py` y `package-data` añadidos (`c03db30`). |
| 2026-12-06 | 2 | `PKG-04.01` y `PKG-04.02` en `tests/test_packaging.py`; `Ran 2 tests` OK. |
| 2026-12-06 | 3 | Suite `Ran 2159 tests` con solo los 16 fallos base y 12 skips; cobertura `resources.py` 90 %; evidencia y propuestas escritas. |
