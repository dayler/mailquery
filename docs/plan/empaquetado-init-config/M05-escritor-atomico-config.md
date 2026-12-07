# M05 — Escritor atómico y validador de `config.toml` (`config_writer.py`)

- **Especificación:** `docs/changes/init-y-config-cli.md` (contribuye sin completarla sola).
- **Ola / lote:** 4 / 2. **Rama de lote:** `feature/empaquetado-init-config-batch-2`. **Rama de milestone:** `feature/empaquetado-init-config-m05`, creada desde el tip del lote.
- **Commit base:** `96a2364`. **Línea base de suite:** `Ran 2177 tests — FAILED (failures=14, errors=2, skipped=12)` (batch-2 @ `96a2364`; 16 fallos conocidos de `tests/test_smoke.py` por Full Disk Access en macOS, D-09).
- **Depende de:** M01 (opcional para referencia de plantilla; ejecutable en paralelo con M06). **Usado por:** M07, M08.
- **ACs:** AC-155 (núcleo de validación en memoria, detección de sin cambios, `--dry-run`, respaldo `.bak-<YYYYMMDDHHMMSS>` con `0600`, directorio `0700`, escritura atómica `0600` y aislamiento de `<driver>.toml`).

## Objetivo

Crear el módulo `src/mailquery/config_writer.py` (sin dependencias externas de runtime) que serializa, valida en memoria y escribe `~/.mailquery/config.toml` de forma atómica con respaldo fechado y permisos `0600`, compartido por `mailquery config` (M07) y `mailquery init` (M08).

## Alcance

- Crear `src/mailquery/config_writer.py` (`<= 500` líneas, solo `stdlib`):
  - Catálogo de claves escalares documentadas en §15.1 (`CONFIG_KEYS`: sección, nombre, tipo esperado, valor por defecto desde `mailquery.config`) y helpers para consultar/parsear valores escalares y producir `E_CONFIG_INVALID` (exit `2`) ante clave, tipo o rango inválidos.
  - Cargador de documento TOML actual (`load_raw_config(home) -> dict`) que devuelve `{}` si `config.toml` no existe y falla con `E_CONFIG_INVALID` si existe pero es TOML inválido.
  - Serializador determinista (`render_config_toml(doc: Mapping[str, Any]) -> str`) que preserva todas las secciones configuradas (`[scope."..."]` con o sin `mailbox_list`, `[search]`, `[new]`, `[attachments]`, `[content]`, `[logging]`, `[lock]`) y escapa correctamente nombres de cuentas/carpetas en TOML.
  - Validador en memoria (`validate_config_text(text: str) -> Config`): parsea con `tomllib.loads` y valida mediante `mailquery.config._parse_config` (mismas reglas de §15.1–§15.3) antes de tocar el disco.
  - Escritor atómico (`apply_config_change(home: Path, new_text: str, *, dry_run: bool = False) -> WriteResult`):
    - Valida `new_text` en memoria antes de cualquier operación de disco.
    - Si `config.toml` ya existe y su contenido UTF-8 coincide exactamente con `new_text`: devuelve `changed=False` (no crea respaldo, no escribe, no altera `mtime`).
    - Si `dry_run=True`: devuelve `preview` con el contenido íntegro (si no existía) o `difflib.unified_diff` (si existía), sin crear respaldo ni escribir en disco.
    - Si hay cambios y `dry_run=False`: asegura `home` con permisos `0700`, crea copia de respaldo `home / f"config.toml.bak-{YYYYMMDDHHMMSS}"` con permisos `0600` si `config.toml` existía, escribe en archivo temporal en `home`, cierra el descriptor, aplica `0600` y reemplaza atómicamente con `os.replace`.
    - Nunca lee ni escribe `~/.mailquery/<driver>.toml`.
- Crear `tests/test_config_writer.py` con grupo `UT-CFG-09`.

## Fuera de alcance

- Subcomandos CLI de `mailquery config` (M07).
- Asistente `mailquery init` (M08).
- Modificación de `src/mailquery/config.py` (archivo legacy de 1.240 líneas; solo se importa).

## Ámbito de escritura

- `src/mailquery/config_writer.py` (nuevo)
- `tests/test_config_writer.py` (nuevo)
- `docs/plan/empaquetado-init-config/M05-escritor-atomico-config.md`
- `docs/plan/empaquetado-init-config/evidence/M05.md`
- `docs/plan/empaquetado-init-config/work/M05-handoff.md`
- `docs/plan/empaquetado-init-config/work/M05-proposals.md`

## Especificación

Rangos de `docs/changes/init-y-config-cli.md`:

- `**Reglas de escritura segura (compartidas por mailquery config set/add/remove y mailquery init):**` (líneas 56–62)
- `**RF-105**` (condiciones de validación estricta, escritura atómica y aislamiento, líneas 120–131)
- `**AC-155.**` (línea 160)

## Puntos de entrada en el código

- `src/mailquery/config.py`: `DEFAULT_*` (líneas 37–107), `_parse_config` (342), `_parse_logging` (449), `_parse_search` (517), `_parse_new` (551), `_parse_attachments` (580), `_parse_content` (642), `_parse_lock` (662), `_parse_scopes` (701) en commit `80e002e`.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-04 (Contención de archivos legacy).** No modificar `src/mailquery/config.py`; reutilizar sus constantes y `_parse_config` desde `src/mailquery/config_writer.py`.

## Fases

**Tabla: Fases de M05**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Implementar `src/mailquery/config_writer.py` (catálogo §15.1, serializador, validador en memoria y escritor atómico) | 🟢 |
| 2 | Crear `tests/test_config_writer.py` (`UT-CFG-09`) y verificar con `run-test.py one` | 🟢 |
| 3 | Compuerta final (`suite`, `cov`, `verify-milestone.py`), evidencia y propuestas | 🟢 |

## Pruebas

- Grupo nuevo `UT-CFG-09` (AC-155, RF-105) en `tests/test_config_writer.py`:
  - `.01` Primera creación en `home` inexistente: crea `home` (`0700` en POSIX) y `config.toml` (`0600` en POSIX), sin `.bak-*`.
  - `.02` Modificación de `config.toml` existente: crea `config.toml.bak-<YYYYMMDDHHMMSS>` (`0600` en POSIX) con el contenido anterior y reemplaza atómicamente `config.toml` (`0600` en POSIX).
  - `.03` Sin cambios efectivos: devuelve `changed=False`, no crea respaldo y conserva `mtime_ns` intacto.
  - `.04` `--dry-run`: devuelve contenido completo (primera vez) o diff unificado (modificación) sin crear respaldo ni modificar disco.
  - `.05` Validación previa en memoria: un TOML o valor fuera de rango (§15.1) falla con `E_CONFIG_INVALID` sin crear respaldo ni tocar `config.toml`.
  - `.06` Aislamiento de plugins: un archivo `~/.mailquery/gmail.toml` preexistente permanece byte a byte intacto y nunca es leído ni escrito.
- Comando puntual: `python3 scripts/run-test.py one tests/test_config_writer.py`

## Documentación

Ninguna.

## Actualizaciones de especificación (propuestas)

Registrar en `work/M05-proposals.md`: contribución a `RC-08` (escritor atómico) y definición de `UT-CFG-09` para `docs/tests/cli-config.md` y `docs/tests/acceptance-matrix.md`.

## Compuertas

- Grupo: `python3 scripts/run-test.py one tests/test_config_writer.py`
- Suite completa: `python3 scripts/run-test.py suite /tmp/mailquery-plan-empaquetado-init-config-logs/m05-suite.log`
- Cobertura: `python3 scripts/run-test.py cov /tmp/mailquery-plan-empaquetado-init-config-logs/m05-cov.log --include=src/mailquery/config_writer.py`
- Cierre consolidado: `python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4`

## Evidencia

La requerida en `RULES.md`, más: verificación de permisos `0700`/`0600` en POSIX y confirmación de que `src/mailquery/config.py` no fue modificado.

## Criterio de terminado

- `src/mailquery/config_writer.py` cumple todas las reglas de escritura segura de AC-155 con 0 dependencias externas.
- `UT-CFG-09.01`…`.06`, suite completa y `verify-milestone.py` verdes.

## Registro de avance

**Tabla: Registro de avance de M05**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-12-06 | 1–3 | `config_writer.py` (500 líneas) y `UT-CFG-09.01`–`.10`; suite `Ran 2187 — FAILED (failures=14, errors=2, skipped=11)` solo D-09; cobertura 96.1 %; `verify-milestone` código `PASS`; evidencia `evidence/M05.md`, propuestas `work/M05-proposals.md`. |
