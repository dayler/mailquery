# Decisiones, riesgos y respuestas del dueño — salida-compacta

## Decisiones abiertas

- **D-01 (bloquea fase 0).** La unidad está `aprobado` (2026-11-28, en `develop` en `cff21c8`, IDs finales `RF-91`, `RF-92`, `AC-93`…`AC-96`, sin preguntas abiertas), pero declara dependencia sobre `show-varios-uid`, que sigue `aprobado` y aún no está `conciliado`. La fase 0 queda 🔴 hasta que `show-varios-uid` se concilie en `develop` y los briefs recolocen sus líneas si se movieron.

## Decisiones aplicadas

- **D-02.** La versión del paquete no cambia: `src/mailquery/__init__.py` ya anuncia `3.0.0a4` y la unidad es `3.0.0 (mayor)`.
- **D-03.** El workflow de CI (`.github/workflows/tests.yml`) no cambia: ya corre solo en PR y push a `develop` con `cancel-in-progress: true` y límites de 20 y 15 minutos.
- **D-04. Reconocimiento temprano de `--compact` en errores de parseo.** En `cli.py`, `_wants_compact(raw_argv)` recorre `raw_argv` desde el inicio mientras ve opciones globales antes del primer token posicional (subcomando) o del primer fallo: si encuentra `--compact`, devuelve `True`; si encuentra `--log-level` (o `--log-level=...`), valida su valor contra `LOG_LEVELS` y detiene el escaneo si falta o es inválido (así `--log-level --compact` y `--log-level bogus --compact` no activan `--compact`); al encontrar un subcomando o una opción desconocida, detiene el escaneo. Así `mailquery --compact --unknown` y `mailquery --compact --log-level bogus search` salen compactos, mientras que `mailquery search --compact`, `mailquery --log-level --compact search` y `mailquery --log-level bogus --compact search` salen indentados.
- **D-05. Documentación entre hitos.** Los documentos consumidores fuera de `docs/tests/` (`README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`) los actualiza M04; la deuda que dejan M01, M02 y M03 se admite hasta el cierre del lote 1.
- **D-06. SMOKE.** Los grupos `SMOKE` usan un cliente real y CI los salta; se ejecutan en la fase 3 donde haya cliente disponible y se anotan en `REGISTRO.md`.
- **D-07. Evidencia cruda.** Cada subagente confirma `work/M<NN>-evidencia.md` y `work/M<NN>-propuestas.md` en su rama; el orquestador escribe `evidence/M<NN>.md`.

## Riesgos

- **R-01. Movimiento de líneas tras `show-varios-uid`.** Cuando `show-varios-uid` se integre en `develop`, `search.py`, `cli.py`, `mcp_server.py`, `tests/test_fields.py` y los goldens de `show` habrán cambiado. Mitigación: D-01; la fase 0 recoloca los puntos de entrada antes de lanzar M01 y M02.
- **R-02. Arrastre de tests que leen `mailbox` como dict.** Varios tests existentes y goldens acceden a `row["mailbox"]["path"]` o `group["mailbox"]["account"]`. Mitigación: M01 actualiza todos esos accesos y regenera los goldens revisando el diff uno por uno.
- **R-03. Tests MCP que comparan el texto indentado de errores o el argv exacto.** Añadir `--compact` al argv del hijo y compactar `_error_result` afecta a tests existentes de `test_mcp_server.py`. Mitigación: M03 actualiza esos casos junto con `UT-MCP-15`.
- **R-04. Tamaño de `docs/tests/*.md`.** `output-shape.md`, `outlook-runtime.md`, `plugins.md` y `docs-packaging.md` pueden superar 300 líneas. Mitigación: tarea 4 de la fase 0.
- **R-05. Unidades en paralelo.** `cuerpo-sin-citas` y `agrupar-por-conversacion` también tocan `search.py`, `cli.py`, `tests/test_fields.py` y los documentos consumidores. Mitigación: integrar `develop` antes de abrir el lote 1 y respetar el orden de conciliación de IDs.

## Respuestas del dueño

Ninguna todavía.
