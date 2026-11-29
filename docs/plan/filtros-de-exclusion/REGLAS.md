# Reglas para subagentes — filtros-de-exclusion

**Límites:** los de `CLAUDE.md`, sin cambios.

## Ramas y worktrees

- Rama del milestone: `feature/filtros-de-exclusion-m<NN>`, creada desde el tip de la rama del lote (`feature/filtros-de-exclusion-lote-1`). Nunca desde `develop`.
- Worktree: `/tmp/mailquery-wt/filtros-de-exclusion-m<NN>`, uno por milestone activo, reseteado al tip del lote; no se crea otro por intento.
- Antes del primer commit en cada worktree, crear `/tmp/mailquery-wt/filtros-de-exclusion-m<NN>/.vscode/diff/vulsCount.txt` con el texto `0/0`: el hook `pre-commit` de Mend lo lee relativo a `pwd` y sin él todo commit falla. `.vscode/` está en `.gitignore`.
- El subagente no integra, no empuja y no abre PR. Commits en inglés, sin atribuciones a herramientas ni a modelos.

## Documentos compartidos

Solo los escribe el orquestador; el subagente propone sus cambios en `work/M<NN>-propuestas.md`:

- `MASTER-PLAN.md`, `INTEGRACION.md`, `REGLAS.md`, `TRAZABILIDAD.md`, `DECISIONES.md`, `REGISTRO.md` y `evidence/` de este plan.
- `docs/changes/filtros-de-exclusion.md`.
- `docs/tests/` y `docs/prd/`.

## Directorio de logs

`/tmp/mailquery-logs/filtros-de-exclusion/M<NN>/`, fuera de todo checkout. Se crea antes del primer comando y se guarda en `$LOG`.

## Formas de comando

El intérprete es el del venv del checkout principal: `../mailquery/.venv/Scripts/python.exe` en Windows y `../mailquery/.venv/bin/python` en macOS. Abajo, `python` es ese intérprete.

Suite completa, sin `-v` en la conversación:

```bash
python -B -m unittest discover -s tests -t . > "$LOG/suite.log" 2>&1; echo "exit=$?"; tail -n 4 "$LOG/suite.log"; grep -E "^(FAIL|ERROR):" "$LOG/suite.log" | head -n 40
```

```powershell
python -B -m unittest discover -s tests -t . *> "$LOG\suite.log"; "exit=$LASTEXITCODE"; Get-Content "$LOG\suite.log" -Tail 4; Select-String -Path "$LOG\suite.log" -Pattern '^(FAIL|ERROR):' | Select-Object -First 40
```

- Un grupo solo: se añade `-k <grupo>` (por ejemplo `-k ut_sr_18`) y se cambia el nombre del log.
- Cobertura: `python -B -m coverage run -m unittest discover -s tests -t .` con la misma redirección, y después `python -m coverage report --include=<módulos tocados>`.
- Gates de solo lectura: `-k test_tc_03`. Estructura de los documentos: `-k doc_14` y `-k doc_15`.
- Espacios: `git diff --check <base del lote>`; resumen: `git diff --stat <base del lote>`.

## Evidencia cruda

El subagente la escribe en `work/M<NN>-evidencia.md` y la confirma en su rama; no escribe en `evidence/`, que redacta el orquestador a partir de ella. El mensaje final cita la ruta y no pega el archivo:

- Comando y línea de resumen de la suite completa, con el commit.
- Comando y línea de resumen de cada grupo del milestone ejecutado solo.
- Goldens creados o cambiados y el motivo, o "ninguno".
- Tests nuevos con su ID y el AC que cubren; tests existentes cambiados con su ID y el motivo.
- Salida de `git diff --check` y de `git diff --stat` contra la base del lote.
- Cobertura de los módulos de `src/` tocados (o "no aplica" si no se toca `src/`).
- Riesgos, deuda aceptada, decisiones aplicadas y pendientes.

## Redacción

La evidencia y los logs copiados no llevan rutas del perfil del usuario (se escriben como `~`), direcciones de correo, nombres de cuentas ni contenido de mensajes reales.

## Tests

- Solo `unittest`; nombres `test_<grupo>_<caso>_<descripción>` (por ejemplo `test_ut_sr_23_01_...`); ningún test usa el `HOME` ni el `~/.mailquery` del usuario; todo subproceso fija `HOME` y, en Windows, `USERPROFILE` a un directorio temporal.
- Tests de `--not-from` y `--not-subject`: `UT-SR-23` en `docs/tests/search.md`; `UT-CLI-21` en `docs/tests/cli-config.md`; `OL-44` en `docs/tests/outlook-data.md`; `UT-MD-13` en `docs/tests/plugin-runtime.md`; `UT-MCP-19` en `docs/tests/mcp-server.md`; `DOC-25` en `docs/tests/docs-packaging.md`. Esos grupos entran `[pendiente]` en la fase 0 y no se renumeran.
- Apple Mail se prueba sobre el fixture de `tests/fixtures/make_fixtures.py` en cualquier sistema; Outlook, sobre el doble de `tests/fakes/outlook.py`; los plugins, sobre `tests/fakes/plugin.py`.
- Los tests pueden citar los IDs de requisito y de caso; el código de `src/` no cita ningún ID ni documento.
- Las diferencias de plataforma van como aserción condicional, sin saltos nuevos.
- Los textos que la unidad fija se comparan literalmente.
