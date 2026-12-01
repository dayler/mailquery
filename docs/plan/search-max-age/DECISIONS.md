# Decisiones, riesgos y respuestas del dueño — search-max-age

## Decisiones abiertas

Ninguna.

## Decisiones aplicadas

- **D-01.** `docs/changes/search-max-age.md` (aprobada con IDs finales `RF-96`, `AC-123…AC-128`) quedó commiteada en `develop` en el commit `1651653`, cumpliendo `docs/changes/PROTOCOLO.md` ("Dónde vive").
- **D-02.** Se divide la implementación en 4 milestones en 1 solo lote (`M01` → `M02` → `M03` ∥ `M04`) para mantener cada sesión de subagente holgadamente dentro del presupuesto de 100 llamadas a herramientas, aislar los cambios de `config.py` (`M01`), concentrar `errors.py` + `cli.py` + `search.py` + `DOC-25.01`/`DOC-25.02` en `M02`, y ejecutar documentación (`M03`) y MCP (`M04`) en paralelo en Ola 3 sobre el resultado de `M02`.
- **D-03.** `SearchConfig` expone tanto `max_age: str = "1y"` (valor normalizado o tal cual para mensajes y `hint`) como `max_age_seconds: int | None` (`365 * 86400` por defecto; `None` cuando `"none"`), siguiendo el patrón de `NewConfig.lookback` y `NewConfig.lookback_seconds`.
- **D-04.** Para evitar condiciones de carrera de milisegundos en el borde (`--since 1y` con `[search].max_age = "1y"`), `_build_filters()` y la comprobación contra `[search].max_age` comparten el mismo `now: datetime` capturado una sola vez por invocación de `search`.
- **D-05.** En `src/mailquery/mcp_server.py`, `_tool_definition()` y `build_argv()` se generalizan para incluir y validar cualquier opción del parser con `action.required == True` (no solo el posicional `uid`), cumpliendo RF-85 sin lógica ad-hoc por nombre de parámetro.

## Riesgos

- **R-01. Gran número de tests existentes que invocan `search` sin `--since`.** Al volverse `--since` obligatorio en `search`, múltiples tests unitarios y de integración en `test_search.py`, `test_cli.py`, `test_group_count.py`, `test_outlook.py`, `test_integration.py`, `test_fields.py`, `test_content_wiring.py`, `test_multidriver.py` y `test_readonly.py` deberán añadir `--since` (y adaptar los que probaban `E_UNBOUNDED_SCAN`). Mitigación: concentrar esos archivos en `M02` con un paso dedicado a detectar y actualizar todas las llamadas a `search` antes de correr la suite completa; si el presupuesto de llamadas se acerca a 100, relevar limpiamente mediante `work/M02-handoff.md`.
- **R-02. Orden de validación en `cli.py` para `--since` obligatorio.** Usar `required=True` directamente en `argparse` podría hacer que `argparse` emita su mensaje genérico antes del orden de validación personalizada o con un `hint` menos claro. Mitigación: conservar `required=True` en el argumento (para que `mcp_server.py` detecte `action.required` automáticamente y `search --help` lo marque) o personalizar el manejo de argumento requerido faltante en el parser de `cli.py` para emitir `E_USAGE` (exit 2) con el `hint` que sugiere `--since 3mo` sin crear `~/.mailquery` ni abrir el cliente.
- **R-03. Coherencia de ejemplos en `README.md`, `README.es.md` y `skills/mailquery/SKILL.md`.** Pueden quedar ejemplos antiguos de `mailquery search` sin `--since` o menciones a `E_UNBOUNDED_SCAN`. Mitigación: `M03` ejecuta búsquedas sistemáticas (`grep`) y añade `DOC-26` en `tests/test_packaging.py` que verifica automáticamente la documentación.

## Notas del orquestador

- **2026-12-01 — `docs/INTERFACES.md` (línea ~1256).** Documenta el tipo `SearchConfig(default_limit, max_scan)`; tras M01 el tipo real es `SearchConfig(default_limit, max_scan, max_age, max_age_seconds)`. El archivo no pertenece al alcance de escritura de ningún milestone ni a la lista de documentos compartidos de `RULES.md`. **Decisión:** se amplía el alcance de escritura de M03 para incluir solo esa línea (registrado también en el breve de M03), de modo que el diff acumulado del lote quede íntegro y la documentación de interfaces no quede obsoleta.
- **2026-12-01 — Corrección de M02 en la integración.** El subagente de M02 editó 5 llamadas MCP de `tests/test_smoke.py` fuera de su alcance (`test_smoke.py` solo llamadas CLI), con firmas inválidas (`TypeError`). El orquestador las revirtió a su forma base (`68f0b7f`); los únicos fallos transitorios que quedan en la punta del lote son los 3 de `tests/test_mcp_server.py`, que cierra M04.
- **2026-12-01 — Referencias residuales a `E_UNBOUNDED_SCAN` en documentos permanentes.** Tras M02/M03, `docs/INTERFACES.md` (catálogo de errores ~línea 270, ejemplo de `search` ~2461, reglas de `--text` ~2545-2548) y `docs/ROADMAP.md` (~línea 81) siguen mencionando el código retirado. No son documentos consumidores de la unidad ni alcance de ningún milestone; se dejan como deuda documental para una limpieza posterior, sin bloquear el lote.

## Respuestas del dueño

- **2026-12-01 — ¿Cómo debe comportarse el límite de antigüedad y cuál es su valor por defecto?** Tope duro en `config.toml` con default `"1y"` (y `"none"` para desactivar), sin flag de anulación en CLI ni MCP; la recomendación de `3mo` antes de preguntar al usuario va en la documentación.
- **2026-12-01 — ¿A qué comandos aplica y cómo interactúa con `--since`?** Solo a `search` (incluyendo `--count` y `--group-by`). `--since` es siempre obligatorio (incluso con `max_age = "none"`), y `[search].max_age` garantiza que `--since` y `--until` no superen el límite; si lo superan, falla con `E_TIME_OUT_OF_RANGE` (exit 4).
- **2026-12-01 — ¿Qué ocurre con `E_UNBOUNDED_SCAN` en RF-15?** Se retira `E_UNBOUNDED_SCAN`; toda búsqueda con `--text` (y `--to`/`--cc` en Windows) llega acotada por `--since` y sigue protegida por `[search].max_scan` (`E_SCAN_TOO_LARGE`).
- **2026-12-01 — ¿Cómo resolver V-01 (`DOC-25.01`/`DOC-25.02` en `tests/test_integration.py`)?** Mover `M03` a Ola 3 (dependiendo de `M02`, en paralelo con `M04`) y asignar a `M02` la actualización de `DOC-25.01`/`DOC-25.02` en `tests/test_integration.py`, eliminando los fallos de `DOC-25.01`/`DOC-25.02` en `M03` (mientras `M03` corra en paralelo con `M04`, solo aplican los fallos transitorios de MCP que cierra `M04`).
