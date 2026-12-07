# Propuestas M05 — Escritor atómico y validador de `config.toml`

Cambios propuestos para documentos compartidos; los aplica el orquestador.

## `docs/tests/cli-config.md` y `docs/tests/acceptance-matrix.md`

Registrar el grupo `UT-CFG-09` (AC-155, RF-105) con los casos:

**Tabla: Casos propuestos de UT-CFG-09**

| ID | Caso | AC |
|---|---|---|
| `UT-CFG-09.01` | Primera creación en `home` inexistente; `home` 0700 y `config.toml` 0600 en POSIX, sin respaldo | AC-155 |
| `UT-CFG-09.02` | Modificación crea `config.toml.bak-<YYYYMMDDHHMMSS>` 0600 y reemplaza atómicamente con 0600 | AC-155 |
| `UT-CFG-09.03` | Sin cambios: `changed=False`, sin respaldo, `mtime` intacto | AC-155 |
| `UT-CFG-09.04` | `--dry-run`: texto completo o diff unificado sin escribir ni respaldar | AC-155 |
| `UT-CFG-09.05` | Validación en memoria: TOML/tipo/rango inválido falla con `E_CONFIG_INVALID` sin tocar el disco | AC-155, RF-105 |
| `UT-CFG-09.06` | Aislamiento: `~/.mailquery/<driver>.toml` no se lee ni se escribe | RF-105 |
| `UT-CFG-09.07` | Catálogo escalar: tipos, rangos y `E_CONFIG_INVALID` | AC-155, RF-105 |
| `UT-CFG-09.08` | Serializador: orden determinista, secciones y escapes TOML | AC-155 |
| `UT-CFG-09.09` | `load_raw_config`: archivo ausente, TOML inválido e ilegible | AC-155 |
| `UT-CFG-09.10` | Fallos de respaldo/escritura atómica se reportan como `E_CONFIG_INVALID` | AC-155 |

`.07`–`.10` cubren el catálogo, el serializador y las rutas de error necesarias
para alcanzar la cobertura de la compuerta.

## `docs/changes/init-y-config-cli.md`

- Contribución parcial a `RC-08`: `src/mailquery/config_writer.py` implementa la
  validación en memoria, la detección de sin cambios, el respaldo con marca de
  tiempo, los permisos `0600`/`0700`, el reemplazo atómico y el aislamiento de
  `<driver>.toml`. La unidad no se completa: faltan `mailquery config` (M07) e
  `mailquery init` (M08).
- Nota para conciliación: `validate_config_text` expone `home` y `registry`
  opcionales para validar bloques con prefijo de driver; conviene documentarlo
  en la interfaz del escritor compartido.

## Observación de proceso

`verify-milestone.py` no admite una lista de fallos conocidos y marca la suite
como `FAIL` por los 16 fallos de D-09. Si el orquestador quiere una compuerta
automática, puede evaluar la suite por su lista de fallos y usar
`verify-milestone.py` sin `--suite-log` para los chequeos de código y límites.