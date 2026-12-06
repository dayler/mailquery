# M03 — Deprecación de scripts de instalación

- **Especificación:** `docs/changes/empaquetado-e-instaladores-harness.md` (contribuye junto con M04 a completarla).
- **Ola / lote:** 3 / 1. **Rama de lote:** `feature/empaquetado-init-config-batch-1`. **Rama de milestone:** `feature/empaquetado-init-config-m03`, creada desde el tip del lote.
- **Commit base:** `7105bca` (tip de `feature/empaquetado-init-config-batch-1`). **Línea base de suite:** `Ran 2168 tests — FAILED (failures=14, errors=2, skipped=11)`; los 16 fallos son los conocidos de `tests/test_smoke.py` por permisos de Full Disk Access en macOS (D-09).
- **Depende de:** M02 (ejecutable en paralelo con M04). **Usado por:** — (cierra scripts de Lote 1).
- **ACs:** AC-151 (parte de scripts: aviso de deprecación en los 5 scripts de instalación del repositorio).

## Objetivo

Añadir avisos de deprecación en inglés en los 5 scripts de instalación del repositorio apuntando a la instalación desde PyPI y a los comandos de la CLI (`mailquery init`, `mailquery mcp install`, `mailquery skill install`), manteniendo intacta toda su funcionalidad actual.

## Alcance

- Añadir aviso de deprecación en inglés (indicando que el método recomendado es instalar desde PyPI con `pipx install mailquery` / `uv tool install mailquery` y usar `mailquery init`, `mailquery mcp install` y `mailquery skill install`) en:
  - `scripts/install.sh` (compatible con `sh -n` y `shellcheck --severity=error`; no romper `--help`, `--dry-run`, `--print-config`).
  - `scripts/install.ps1` (sintaxis PowerShell válida; no romper `-DryRun`, `-PrintConfig`).
  - `scripts/install.bat`.
  - `skills/install.sh` (compatible con `sh -n` y `shellcheck --severity=error`; no romper `--help`, `--dry-run`).
  - `skills/install.ps1` (sintaxis PowerShell válida; no romper `-Help`, `-DryRun`).
- Añadir grupo `UT-INS-02` en `tests/test_install_scripts.py`.

## Fuera de alcance

- Documentación (`README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `skills/README.md`, `docs/INTERFACES.md`), sincronización de `src/mailquery/data/SKILL.md` y promoción de `cli.COMMANDS` (M04, en paralelo).

## Ámbito de escritura

- `scripts/install.sh`
- `scripts/install.ps1`
- `scripts/install.bat`
- `skills/install.sh`
- `skills/install.ps1`
- `tests/test_install_scripts.py`
- `docs/plan/empaquetado-init-config/M03-deprecacion-scripts-y-docs-empaquetado.md`
- `docs/plan/empaquetado-init-config/evidence/M03.md`
- `docs/plan/empaquetado-init-config/work/M03-handoff.md`
- `docs/plan/empaquetado-init-config/work/M03-proposals.md`

## Especificación

Rangos de `docs/changes/empaquetado-e-instaladores-harness.md`:

- `### 1. Recursos embebidos en el paquete y deprecación de scripts` (líneas 32–38)
- `**RF-101.**` (líneas 124–134)
- `**AC-151.**` (línea 179)

## Puntos de entrada en el código

- `scripts/install.sh`, `scripts/install.ps1`, `scripts/install.bat`
- `skills/install.sh`, `skills/install.ps1`
- `tests/test_install_scripts.py` (515 líneas en commit `80e002e`)

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-03 (Justificación de tamaño de M03).** Modifica los 5 scripts de instalación + 1 archivo de test (0 archivos en `src/`, 1 grupo `UT-INS-02`) para aplicar un aviso de deprecación uniforme exigido por AC-151.

## Fases

**Tabla: Fases de M03**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Añadir avisos de deprecación en los 5 scripts y validar sintaxis (`sh -n` / `shellcheck`) | 🟢 |
| 2 | Añadir `UT-INS-02` en `tests/test_install_scripts.py` y ejecutar `run-test.py one` | 🟢 |
| 3 | Compuerta final (`suite`, `verify-milestone.py`), evidencia y propuestas | 🟢 |

## Pruebas

- Grupo nuevo `UT-INS-02` (AC-151, RF-101) en `tests/test_install_scripts.py`:
  - `.01`…`.05` (uno por script: `scripts/install.sh`, `scripts/install.ps1`, `scripts/install.bat`, `skills/install.sh`, `skills/install.ps1`): comprueba el aviso de deprecación apuntando a PyPI (`pipx install mailquery` / `uv tool install mailquery`) y a `mailquery init`, `mailquery mcp install` y `mailquery skill install`, y verifica que `--help` / `--dry-run` siguen funcionando en `.sh` (con `sh -n`).
- Comando puntual: `python3 scripts/run-test.py one tests/test_install_scripts.py`

## Documentación

Ninguna (cubierta en M04).

## Actualizaciones de especificación (propuestas)

Registrar en `work/M03-proposals.md`: contribución a `RC-07` / `RC-10` (deprecación de scripts) y definición de `UT-INS-02` para `docs/tests/cli-config.md` y `docs/tests/acceptance-matrix.md`.

## Compuertas

- Grupo: `python3 scripts/run-test.py one tests/test_install_scripts.py`
- Sintaxis shell: `sh -n scripts/install.sh && sh -n skills/install.sh` (y `shellcheck --severity=error scripts/install.sh skills/install.sh` si `shellcheck` está disponible)
- Suite completa: `python3 scripts/run-test.py suite /tmp/mailquery-plan-empaquetado-init-config-logs/m03-suite.log`
- Cierre consolidado: `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La requerida en `RULES.md`, más: resultado de `sh -n` / `shellcheck` y conteo de líneas de `tests/test_install_scripts.py` (`<= 1.050`).

## Criterio de terminado

- Los 5 scripts muestran aviso de deprecación sin romper sus modos existentes.
- `UT-INS-02.01`…`.05`, suite completa y `verify-milestone.py` verdes.

## Registro de avance

**Tabla: Registro de avance de M03**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-06 | 1–3 | Avisos en los 5 scripts, `UT-INS-02.01`–`.05`, `sh -n` válido, `shellcheck` no disponible. Suite `Ran 2173 tests — FAILED (failures=14, errors=2, skipped=12)`, solo los 16 fallos conocidos D-09; evidencia en `evidence/M03.md` y propuestas en `work/M03-proposals.md`. |
