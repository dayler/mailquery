# Evidencia cruda — M03 (paridad en Outlook y servidor MCP)

- Rama: `feature/tope-de-bytes-m03`. Base del lote: `8ecc68b`.
- Intérprete: `~/.venv/bin/python` del checkout principal (ruta del perfil abreviada).
- Logs: `/tmp/mailquery-logs/tope-de-bytes/M03/`.
- Cambios de `src/`: ninguno; `src/mailquery/mcp_server.py` ya genera `max_bytes` como
  `integer` desde el parser (`type=int`) y `_validate_parameter` rechaza los tipos no
  enteros antes de lanzar el hijo, así que no hizo falta ajustar el generador.
- Goldens: ninguno.

**Tabla: Grupos del milestone ejecutados solos (commit de los tests `a84e45f`)**

| Comando | Resumen |
|---|---|
| `python -B -m unittest tests.test_outlook -k ol_43` | `Ran 2 tests in 0.150s` — `OK` |
| `python -B -m unittest tests.test_mcp_server -k ut_mcp_18` | `Ran 3 tests in 0.545s` — `OK` |
| `python -B -m unittest discover -s tests -t . -k test_tc_03` | `Ran 2 tests in 2.042s` — `OK` |

Logs: `ol43.log`, `utmcp18.log`, `tc03.log`.

**Tabla: Tests nuevos**

| ID | AC | Archivo | Qué comprueba |
|---|---|---|---|
| OL-43.01 | AC-110 | `tests/test_outlook.py` | `search --max-bytes 4096` sobre el doble de Outlook con acentos y emojis: tamaño en bytes UTF-8 de `stdout` con LF `≤ 4096`, `count` = filas entregadas (`1 ≤ count < 8`), `truncated: true`, `warnings[]` con el literal `W_RESULTS_TRUNCATED: <n> more message(s) omitted by --max-bytes` y `hint` literal `pass --until <date_received> de la última fila> to continue, or raise --max-bytes / narrow the filters`; con `--compact`, una sola línea, `≤ 4096` y al menos tantas filas como la salida indentada. |
| OL-43.02 | AC-110 | `tests/test_outlook.py` | Paginación repitiendo `search` con el `--until` del `hint`: todas las páginas `≤ 4096`, la última `truncated: false`, 8 asuntos entregados una sola vez (sin duplicados ni omisiones). |
| UT-MCP-18.01 | AC-116 | `tests/test_mcp_server.py` | `tools/list`: `max_bytes` tipo `integer` con la descripción literal de la ayuda en `search`, `new` y `show`; ausente en `mailboxes`, `attachment` y `doctor`; opcional (no `required`). |
| UT-MCP-18.02 | AC-116 | `tests/test_mcp_server.py` | `tools/call` con `max_bytes` `"4096"`, `true` o `4096.5` ⇒ `E_USAGE` en JSON compacto de una línea (`text` = `json.dumps` compacto) sin proceso hijo (`runner.calls == []`), en las tres herramientas. |
| UT-MCP-18.03 | AC-110 | `tests/test_mcp_server.py` | Servidor real (`mailquery mcp serve` sobre un plugin doble instalado por `entry_points.txt` y filas UTF-8 multibyte): `content[0].text` es JSON compacto válido de una línea, `≤ 4095` bytes UTF-8, `truncated: true`, `count` = filas entregadas, `warnings[]` con el literal de corte y al menos tantas filas como `mailquery search` (indentado) con el mismo `N`. |

Tests existentes modificados: ninguno.

**Tabla: Gates contra la base del lote `8ecc68b`**

| Comando | Resultado |
|---|---|
| `git diff --check 8ecc68b` | sin salida (exit 0) |
| `git diff --stat 8ecc68b` | `docs/plan/tope-de-bytes/M03-outlook-y-mcp.md` (+11/-4), `tests/test_mcp_server.py` (+154), `tests/test_outlook.py` (+125); 3 archivos, 286 inserciones y 4 borrados. |
| Suite completa (commit `a84e45f`, `suite2.log`) | `Ran 1948 tests in 173.128s` — `OK (skipped=8)` (1943 de línea base + 5 nuevos). |

Cobertura de módulos de `src/` tocados: no aplica (no se tocó `src/`).

**Tabla: Riesgos y pendientes**

| Tema | Detalle |
|---|---|
| Datos del doble de Outlook | Fechas fijas (`2026-11-10T12:00Z`) y asuntos únicos por índice: la paginación no depende del reloj. |
| Servidor real de UT-MCP-18.03 | El doble de plugin se registra con un `entry_points.txt` temporal en `PYTHONPATH` (mismo mecanismo que los tests de plugins existentes); no toca el `HOME` del usuario. |
| Suite: primer intento | `suite.log`: `Ran 1948 tests in 160.319s` — `FAILED (failures=2, skipped=9)`. Los dos fallos (`test_smoke_new_07`, `test_smoke_new_10`) comparan una instantánea de `~/.mailquery` real y vieron cambiar el mtime de `tmp/` durante la corrida (actividad concurrente sobre el `HOME` real). Repetidos solos: `Ran 2 tests` — `OK` (`smoke_retry.log`); la segunda suite completa terminó `OK (skipped=8)`. No son fallos del cambio. |
| Pendiente | Redacción de la evidencia en `evidence/` y conciliación de RC-16 (orquestador). |