# Decisiones, riesgos y respuestas del dueño — salida-compacta

## Decisiones abiertas

Ninguna.

## Decisiones aplicadas

- **D-01. Conciliación previa de `show-varios-uid`.** Resuelta el 2026-11-29: `show-varios-uid` está `conciliado` en `develop` (`c96132a`) y la unidad sigue `aprobado` sin cambios desde `cff21c8`. La fase 0 pasa a 🟢 con los rangos de línea de código recolocados a `c96132a`.
- **D-08. Recolocación de IDs de grupo.** `show-varios-uid` ocupó `UT-FLD-09`, `OL-39`, `UT-MD-10`, `UT-MCP-15` y `DOC-21` antes de este plan. Los grupos de esta unidad pasan a `UT-FLD-10`, `OL-41`, `UT-MD-11`, `UT-MCP-16` y `DOC-22`; `UT-GRP-12`, `UT-OUT-04` y `UT-CLI-17` siguen libres y se mantienen. Ningún ID retirado se reutiliza.
- **D-09. Troceado de los catálogos.** Al pasar de 300 líneas con los grupos nuevos se parte por prefijo: `UT-GRP` va a `docs/tests/groups.md`; `UT-OL-ATT` va a `docs/tests/outlook-attachments.md`; los grupos de estructura `DOC-14`/`DOC-15` van a `docs/tests/docs-structure.md`. `TEST-CATALOG.md` recoge los tres archivos y la unidad los lista como documentos consumidores `pendiente`.
- **D-11. Intercambio de IDs pendiente del turno de conciliación.** `cuerpo-sin-citas` llegó antes a la conciliación y tomó los IDs más bajos (su D-12). Al recibir el turno, esta unidad pasa de `RF-91`/`RF-92` a `RF-92`/`RF-93` y de `AC-93`…`AC-96` a `AC-106`…`AC-109` en la unidad, los tests, `docs/tests/` y los archivos de este plan; el PRD queda en versión 2.13 con rangos `RF-01`…`RF-91`, `ADR-01`…`ADR-52` y `AC-01`…`AC-105`, y los próximos libres son `RF-92`, `ADR-53` y `AC-106`. No es una desviación: es el intercambio que prevé `docs/changes/PROTOCOLO.md` y lo aplica la unidad que llega después, al integrar `develop` y antes de conciliar. Hasta entonces la unidad conserva sus IDs aprobados.
- **D-10. Archivo de catálogo de `UT-MD`.** Los grupos `UT-MD` viven en `docs/tests/plugin-runtime.md`, no en `plugins.md` como decían los briefs; `UT-MD-11` se define allí y `plugins.md` no cambia.

- **D-02.** La versión del paquete no cambia: `src/mailquery/__init__.py` ya anuncia `3.0.0a4` y la unidad es `3.0.0 (mayor)`.
- **D-03.** El workflow de CI (`.github/workflows/tests.yml`) no cambia: ya corre solo en PR y push a `develop` con `cancel-in-progress: true` y límites de 20 y 15 minutos.
- **D-04. Reconocimiento temprano de `--compact` en errores de parseo.** En `cli.py`, `_wants_compact(raw_argv)` recorre `raw_argv` desde el inicio mientras ve opciones globales antes del primer token posicional (subcomando) o del primer fallo: si encuentra `--compact`, devuelve `True`; si encuentra `--log-level` (o `--log-level=...`), valida su valor contra `LOG_LEVELS` y detiene el escaneo si falta o es inválido (así `--log-level --compact` y `--log-level bogus --compact` no activan `--compact`); al encontrar un subcomando o una opción desconocida, detiene el escaneo. Así `mailquery --compact --unknown` y `mailquery --compact --log-level bogus search` salen compactos, mientras que `mailquery search --compact`, `mailquery --log-level --compact search` y `mailquery --log-level bogus --compact search` salen indentados.
- **D-05. Documentación entre hitos.** Los documentos consumidores fuera de `docs/tests/` (`README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`) los actualiza M04; la deuda que dejan M01, M02 y M03 se admite hasta el cierre del lote 1.
- **D-06. SMOKE.** Los grupos `SMOKE` usan un cliente real y CI los salta; se ejecutan en la fase 3 donde haya cliente disponible y se anotan en `REGISTRO.md`.
- **D-07. Evidencia cruda.** Cada subagente confirma `work/M<NN>-evidencia.md` y `work/M<NN>-propuestas.md` en su rama; el orquestador escribe `evidence/M<NN>.md`.

## Riesgos

- **R-01. Movimiento de líneas tras `show-varios-uid`.** Cuando `show-varios-uid` se integre en `develop`, `search.py`, `cli.py`, `mcp_server.py`, `tests/test_fields.py` y los goldens de `show` habrán cambiado. Mitigación: D-01; la fase 0 recoloca los puntos de entrada antes de lanzar M01 y M02.
- **R-02. Arrastre de tests que leen `mailbox` como dict.** Varios tests existentes y goldens acceden a `row["mailbox"]["path"]` o `group["mailbox"]["account"]`. Mitigación: M01 actualiza todos esos accesos y regenera los goldens revisando el diff uno por uno.
- **R-03. Tests MCP que comparan el texto indentado de errores o el argv exacto.** Añadir `--compact` al argv del hijo y compactar `_error_result` afecta a tests existentes de `test_mcp_server.py`. Mitigación: M03 actualiza esos casos junto con `UT-MCP-16`.
- **R-04. Tamaño de `docs/tests/*.md`.** `output-shape.md`, `outlook-runtime.md`, `plugins.md` y `docs-packaging.md` pueden superar 300 líneas. Mitigación: tarea 4 de la fase 0.
- **R-05. Unidades en paralelo.** `cuerpo-sin-citas` y `agrupar-por-conversacion` también tocan `search.py`, `cli.py`, `tests/test_fields.py` y los documentos consumidores. Mitigación: integrar `develop` antes de abrir el lote 1 y respetar el orden de conciliación de IDs.

## Respuestas del dueño

Ninguna todavía.
