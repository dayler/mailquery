# M04 — Evidencia de `--max-bytes`

- **Worktree:** `/tmp/mailquery-wt/tope-de-bytes-m04` (rama `feature/tope-de-bytes-m04`).
- **Commit base:** `8ecc68b`.
- **Intérprete:** `~/.venv/bin/python` del checkout principal (ruta absoluta en cada comando).
- **Logs:** `/tmp/mailquery-logs/tope-de-bytes/M04/`.

## 1. Suite completa

**Tabla: Corridas de la suite completa**

| Momento | Commit | Comando | Línea de resumen |
|---|---|---|---|
| Línea base | `8ecc68b` | `python -B -m unittest discover -s tests -t .` (log `suite-baseline.log`) | `Ran 1943 tests in 182.244s` — `OK (skipped=9)` |
| Tras M04 | `6c6ec35` (contenido de la corrida, confirmado después) | el mismo (log `suite-final.log`) | `Ran 1946 tests in 160.220s` — `OK (skipped=8)` |

- `1946 − 1943 = 3` tests: los tres casos nuevos de `DOC-24`; ningún otro test cambió.
- Sin fallos ni errores en ninguna de las dos corridas.
- El brief declara `OK (skipped=8)` en el tip del lote; en este worktree la corrida basal
  dio `skipped=9` y la final `skipped=8`. La diferencia es un salto dinámico de smoke
  (`tests/test_smoke.py` se salta casos según los fixtures), no un salto nuevo ni un
  test que pase a fallar: la corrida final salta menos que la basal.

## 2. Gates por grupo (solo, exit code y resumen)

**Tabla: Gates de M04**

| Gate | Comando (`-k`) | Exit | Resumen |
|---|---|---|---|
| `doc_24` | `doc_24` | 0 | `Ran 3 tests` — `OK` |
| `doc_01` | `doc_01` | 0 | `Ran 5 tests` — `OK` |
| `doc_02` | `doc_02` | 0 | `Ran 3 tests` — `OK` |
| `doc_03` | `doc_03` | 0 | `Ran 3 tests` — `OK` |
| `doc_04` | `doc_04` | 0 | `Ran 3 tests` — `OK` |
| `doc_05` | `doc_05` | 0 | `Ran 4 tests` — `OK` |
| `test_tc_03` | `test_tc_03` | 0 | `Ran 2 tests` — `OK` |

Comando de cada fila:
`python -B -m unittest discover -s tests -t . -k <gate>` con el log en
`$LOG/<gate>.log`.

## 3. Tests y goldens

- **Tests nuevos:** `DOC-24.01`, `DOC-24.02` y `DOC-24.03` en
  `tests/test_integration.py` (clase `ByteCapDocumentationTests`), requisitos
  RF-73 y RF-94 según `docs/tests/docs-packaging.md`.
- **Tests existentes cambiados:** ninguno.
- **Goldens creados o cambiados:** ninguno.

**Tabla: Cobertura de los casos DOC-24**

| Caso | Qué fija |
|---|---|
| `.01` | Los dos README documentan `--max-bytes N`, `4096`/`10000000`, `max_bytes` en MCP, `W_RESULTS_TRUNCATED`, la continuación con `--until`, el avance parcial del cursor en `new`, `not_delivered[]` y el corte por grupo completo, en su idioma; la exclusión de `--count` incluye `--max-bytes` y no conserva `` `--fields`, `--group-by` or `--limit` `` (EN) ni `` `--fields`, `--group-by` ni `--limit` `` (ES). |
| `.02` | La skill documenta `--max-bytes`, `max_bytes`, `--until`, el cursor parcial en `new`, `not_delivered[]` en `show` y la exclusión de `--count`; no conserva `` `--fields`, `--group-by` or `--limit` ``, `--count cannot be combined with --fields, --group-by or --limit` ni la frase antigua `(the uids that did not fit the cap)`. |
| `.03` | `search --help`, `new --help` y `show --help` muestran literalmente `maximum UTF-8 byte size of the JSON response (4096 to 10000000); cuts at a complete item and indicates how to continue`, y `search --help` no contiene `it cannot be combined with --fields, --group-by or --limit`. |

Los casos `.01` y `.02` no importan constantes del módulo bajo prueba: las cadenas
van literales en el test, y las frases obsoletas se comprueban con `assertNotIn`
(la vuelta del texto antiguo haría fallar el gate).

## 4. Espacios y resumen del diff

`git diff --check 8ecc68b` no imprime nada (exit 0).

**Tabla: `git diff --stat 8ecc68b` en `6c6ec35` (código, documentación y tests)**

| Archivo | Líneas |
|---|---|
| `README.es.md` | +64 −2 |
| `README.md` | +63 −2 |
| `docs/plan/tope-de-bytes/M04-documentacion.md` | +5 −1 |
| `skills/mailquery/SKILL.md` | +46 −10 |
| `tests/test_integration.py` | +102 −0 |
| **Total** | **5 archivos, +280 −15** |

Los archivos de `work/` y el resto del brief se confirman en commits posteriores;
el `git diff --stat 8ecc68b` final lo mide el orquestador.

## 5. Textos obsoletos de CL-06

**Tabla: Búsqueda de los textos obsoletos de CL-06**

| Texto buscado | `README.md` | `README.es.md` | `skills/mailquery/SKILL.md` | `src/mailquery/cli.py` |
|---|---|---|---|---|
| `--count cannot be combined with --fields, --group-by or --limit` | no | no | no | no |
| `it cannot be combined with --fields, --group-by or --limit` | no | no | no | no |
| `` con `--fields`, `--group-by` o `--limit` `` | no | no | no | no |
| `` `--fields`, `--group-by` or `--limit` `` | no | no | no | no |
| `` `--fields`, `--group-by` ni `--limit` `` | no | no | no | no |

`cli.py` conserva el mensaje actualizado `--count cannot be combined with
--fields, --group-by, --limit or --max-bytes`; el texto antiguo no aparece.

## 6. Cobertura

No aplica: M04 no toca `src/`.

## 7. Riesgos, deuda aceptada y decisiones aplicadas

- **`show --max-bytes` depende de M02.** En `8ecc68b` la opción ya está en el
  parser, en la ayuda de `show` y en la validación previa, y `run_show` recibe
  `max_bytes`, pero el corte de la respuesta de `show` por bytes todavía no se
  aplica en el código base (no hay test del corte en `8ecc68b`). La documentación
  describe el contrato de RF-94 de la unidad, que M02 completa; si M02 cambia los
  textos literales de `hint`/`not_delivered[]`, hay que reejecutar `-k doc_24`.
  M04 no edita `src/`.
- **`max_bytes` en MCP** se genera del parser (`integer`) porque M01 ya añadió la
  opción; la paridad Outlook/MCP es M03 y no se documenta nada específico de
  Outlook en M04.
- **Paridad EN/ES:** los tres párrafos nuevos de `search`, `new` y `show` y el
  párrafo de `mcp serve` y warnings existen en los dos README con el mismo
  contenido; `DOC-24.01` comprueba las cadenas equivalentes en ambos.
- **Títulos de tablas:** la tabla de comandos de `skills/mailquery/SKILL.md` se
  modificó y recibió su título `**Table: mailquery commands**`.
- **Sin cambios en `src/`:** la cobertura de módulos tocados no aplica.

## 8. Pendientes

- Aplicar `work/M04-propuestas.md` (documentos compartidos, fuera del alcance de M04).
- Ver `work/M04-handoff.md`.