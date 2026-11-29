# Reglas para subagentes — remitente-exchange

**Límites:** los de `CLAUDE.md`, sin cambios.

## Ramas y worktrees

- Rama del milestone: `feature/remitente-exchange-m<NN>`, creada desde el tip de la rama del lote (`feature/remitente-exchange-lote-1`). Nunca desde `develop`.
- Worktree: `../mailquery-wt/remitente-exchange-m<NN>`, uno por milestone activo, reseteado al tip del lote; no se crea otro por intento.
- El subagente no integra, no empuja y no abre PR. Commits en inglés, sin atribuciones a herramientas ni a modelos.

## Documentos compartidos

Solo los escribe el orquestador; el subagente propone sus cambios en `work/M<NN>-propuestas.md`:

- `MASTER-PLAN.md`, `INTEGRACION.md`, `REGLAS.md`, `TRAZABILIDAD.md`, `DECISIONES.md`, `REGISTRO.md` y `evidence/` de este plan.
- `docs/changes/remitente-exchange.md`.
- `docs/tests/` y `docs/prd/`.

## Directorio de logs

`../../mailquery-logs/remitente-exchange/M<NN>/` (desde el worktree; `../mailquery-logs/remitente-exchange/M<NN>/` desde el checkout principal), fuera de todo checkout. Se crea antes del primer comando y se guarda en `$LOG`.

## Formas de comando

El intérprete es el del venv del checkout principal: desde el worktree, `../../mailquery/.venv/Scripts/python.exe` en Windows y `../../mailquery/.venv/bin/python` en macOS (desde el checkout principal, `.venv/Scripts/python.exe` o `.venv/bin/python`). Abajo, `python` es ese intérprete.

Suite completa, sin `-v` en la conversación:

```bash
python -B -m unittest discover -s tests -t . > "$LOG/suite.log" 2>&1; echo "exit=$?"; tail -n 4 "$LOG/suite.log"; grep -E "^(FAIL|ERROR):" "$LOG/suite.log" | head -n 40
```

```powershell
python -B -m unittest discover -s tests -t . *> "$LOG\suite.log"; "exit=$LASTEXITCODE"; Get-Content "$LOG\suite.log" -Tail 4; Select-String -Path "$LOG\suite.log" -Pattern '^(FAIL|ERROR):' | Select-Object -First 40
```

- Un grupo solo: se añade `-k <grupo>` (por ejemplo `-k test_ol_16`) y se cambia el nombre del log.
- Cobertura: `python -B -m coverage run -m unittest discover -s tests -t .` con la misma redirección, y después `python -m coverage report --include=<módulos tocados>`.
- Gates de solo lectura: `-k test_tc_03` y `-k test_ol_30`. Estructura de los documentos: `-k doc_14` y `-k doc_15`.
- Espacios: `git diff --check <base del lote>`; resumen: `git diff --stat <base del lote>`.

## Evidencia cruda

El subagente la escribe en `work/M<NN>-evidencia.md` y la confirma en su rama; no escribe en `evidence/`, que redacta el orquestador a partir de ella. El mensaje final cita la ruta y no pega el archivo:

- Comando y línea de resumen de la suite completa, con el commit.
- Comando y línea de resumen de cada grupo del milestone ejecutado solo.
- Goldens creados o cambiados y el motivo, o "ninguno".
- Tests nuevos con su ID y el criterio (CR-01 a CR-11) que cubren; tests existentes cambiados con su ID y el motivo.
- Salida de `git diff --check` y de `git diff --stat` contra la base del lote.
- Cobertura de los módulos de `src/` tocados.
- Riesgos, deuda aceptada, decisiones aplicadas y pendientes.

## Redacción

La evidencia y los logs copiados no llevan rutas del perfil del usuario (se escriben como `~`), direcciones de correo, nombres de cuentas ni contenido de mensajes reales.

## Tests

- Solo `unittest`; nombres `test_<grupo>_<caso>_<descripción>` (por ejemplo `test_ol_16_04_...`); ningún test usa el `HOME` ni el `~/.mailquery` del usuario; todo subproceso fija `HOME` y, en Windows, `USERPROFILE` a un directorio temporal.
- Outlook se prueba sobre el doble de `tests/fakes/outlook.py`; Apple Mail, sobre el fixture de `tests/fixtures/make_fixtures.py`.
- Los tests pueden citar los IDs de requisito del PRD y de caso de `docs/tests/`; el código de `src/` no cita ningún ID ni documento (ni el plan ni `CR-*`).
- Las diferencias de plataforma van como aserción condicional, sin saltos nuevos.
- Ningún golden existente debe cambiar con esta unidad.
