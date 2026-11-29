# M02 — Evidencia

- **Rama:** `feature/filtros-de-exclusion-m02`, worktree `/tmp/mailquery-wt/filtros-de-exclusion-m02`.
- **Commit base del lote:** `c4e8ff9` (`docs(plan): close M01 and record its evidence`).
- **Línea base de la suite:** 1976 tests, `OK (skipped=8)`, 0 fallos, en `c4e8ff9`.
- **Intérprete:** `~/dev/github/mailquery/.venv/bin/python`.
- **Commits de trabajo:** `5fdce22` (encabezado del brief), `6657204` (tests de Outlook), `05ac091` (tests multi-driver) y el commit que añade esta evidencia.

## Comandos y resúmenes

Cada grupo se ejecutó solo con la forma de `REGLAS.md` (`-k <grupo>`); los logs están en `/tmp/mailquery-logs/filtros-de-exclusion/M02/`.

**Tabla: Gates por grupo**

| Gate | Comando | Salida | Resultado |
|---|---|---|---|
| `ol_44` | `python -B -m unittest discover -s tests -t . -k ol_44` | `Ran 3 tests in 0.107s` / `OK` | exit 0 |
| `ut_md_13` | `python -B -m unittest discover -s tests -t . -k ut_md_13` | `Ran 2 tests in 0.158s` / `OK` | exit 0 |
| `test_tc_03` | `python -B -m unittest discover -s tests -t . -k test_tc_03` | `Ran 2 tests in 2.254s` / `OK` | exit 0 |

**Tabla: Suite completa**

| Ejecución | Comando | Resumen | Resultado |
|---|---|---|---|
| Gate | `python -B -m unittest discover -s tests -t .` | `Ran 1981 tests in 163.129s` / `OK (skipped=9)` | exit 0 |
| Repetición (conteo de skips) | `python -B -m unittest discover -s tests -t .` | `Ran 1981 tests in 182.234s` / `OK (skipped=8)` | exit 0 |

- 0 fallos en las dos ejecuciones. Frente a la línea base, la suite pasa de 1976 a 1981 tests: +5 = 3 (`OL-44`) + 2 (`UT-MD-13`).
- La primera ejecución registró `skipped=9`: el skip conocido de `test_smoke` dependiente de condiciones del entorno, ya documentado en M01; la repetición da 8, igual que la línea base. Ninguno es de M02.
- Los grupos y la suite se ejecutaron sobre el commit `05ac091` (solo documentación después).

## Tests

**Tabla: Tests nuevos**

| ID | AC | Archivo | Casos |
|---|---|---|---|
| OL-44.01 | AC-117 | `tests/test_outlook.py` | `search --not-from` sobre el doble de Outlook: subcadena con mayúsculas, comodín, acentos en el nombre visible, OR entre valores, combinación con `--from` y coma como un solo patrón. Esperados literales de uids, `count` y `scan.candidates`. |
| OL-44.02 | AC-117, AC-118 | `tests/test_outlook.py` | `search --not-subject` sobre el doble de Outlook: términos AND del asunto, OR entre valores y U+200B entre las letras de un término. Esperados literales de uids, `count` y `scan.candidates`. |
| OL-44.03 | AC-120 | `tests/test_outlook.py` | `search --since 2w --to ana --not-from jira` sobre el doble de Outlook: los items excluidos nunca reciben `GetItemFromID`, `scan.candidates == 3` y `scan.messages_read == 3`; sin la exclusión, 5 y 5. |
| UT-MD-13.01 | AC-117 | `tests/test_multidriver.py` | Plugin `plugin_api = 1`: `search --not-from` y `--not-subject` descartan filas, `count == 2` y `scan.candidates == 2`; los argumentos de `query` del contrato no cambian y no aparece capacidad nueva. |
| UT-MD-13.02 | AC-117 | `tests/test_multidriver.py` | Multi-driver (nativo + plugin): exclusiones antes de merge (uids literales y `count == 12`), `--count` (12), `--group-by from` (suma 12, sin remitentes excluidos) y `--limit 3` con `W_RESULTS_TRUNCATED` literal de 9 restantes. |

**Tabla: Tests existentes cambiados**

| ID | Archivo | Motivo |
|---|---|---|
| Ninguno | — | — |

- Todos los esperados son literales (uids, `count`, `scan.candidates`, `scan.messages_read`, warnings y llamadas al doble); no se importan constantes del módulo probado como esperado.
- `OL-44` mide las aperturas con la misma técnica que `OL-24` (`GetItemFromID` del registro del doble) y `UT-MD-13` usa los dobles de `tests/fakes/plugin.py` con filas construidas en el test.

## Goldens

Ninguno creado ni cambiado.

## Cobertura de los módulos tocados

No aplica: no se tocó `src/`; solo tests y documentos del plan.

## Espacios y resumen del diff

- `git diff --check c4e8ff9` ⇒ sin salida, exit 0 (ejecutado en el árbol de los commits de tests y de nuevo en el árbol final).
- `git diff --stat c4e8ff9 05ac091` ⇒ 3 archivos, `308 insertions(+), 1 deletion(-)`:
  - `docs/plan/filtros-de-exclusion/M02-outlook-plugins.md`: 1 línea (encabezado del brief).
  - `tests/test_outlook.py`: 160 inserciones.
  - `tests/test_multidriver.py`: 147 inserciones.
- Después de `05ac091` solo se añaden documentos del plan (`work/M02-evidencia.md`, `work/M02-propuestas.md`, `work/M02-handoff.md`) y el estado de fases del brief; el total del árbol final se cita en el mensaje de entrega.

## Decisiones aplicadas

- **D-06.** Las exclusiones se aplican dentro de `_apply_pattern_filters` (antes de `_filter_recipients` y de `candidates += len(rows)`). `OL-44.03` lo demuestra en Windows: con `--to ana`, los items excluidos no reciben `GetItemFromID` y no cuentan en `scan.candidates` ni en `scan.messages_read`, mientras que sin la exclusión el mismo comando los abre y los cuenta (5 y 5).
- El núcleo aplica las exclusiones sobre las filas de cualquier driver, sin capacidad nueva: `UT-MD-13.01` fija los argumentos de `query` del plugin y `UT-MD-13.02` lo comprueba con nativo + plugin.

## Riesgos, deuda aceptada y pendientes

- **Ningún fallo del núcleo ni del doble de Outlook.** Los tests pasaron sin tocar `src/` ni `tests/fakes/`.
- **Skip extra de la primera suite.** Condición de `test_smoke`, no de M02; la repetición da `skipped=8`, igual que la línea base.
- **Relojes relativos.** `OL-44` construye los mensajes sintéticos con `datetime.now(timezone.utc)` y un `--since` relativo de la misma ejecución (misma técnica que `OL-24`); no lee el `HOME` ni `~/.mailquery` del usuario.
- **Datos sintéticos.** Remitentes y asuntos son ficticios y solo existen en el test; la evidencia no repite direcciones ni nombres de cuenta.
- Propuestas al orquestador (catálogos y unidad) en `work/M02-propuestas.md`.