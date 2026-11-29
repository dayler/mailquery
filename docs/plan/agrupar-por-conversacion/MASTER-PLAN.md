# Plan — Agrupar por conversación y campo `conversation_id`

- **Unidad:** `docs/changes/agrupar-por-conversacion.md` (el plan la completa).
- **Rama de la unidad:** `feature/agrupar-por-conversacion`, creada desde `develop`.
- **Archivos del plan:** reglas para subagentes en [`REGLAS.md`](REGLAS.md); fases, lotes, presupuesto y gates en [`INTEGRACION.md`](INTEGRACION.md); trazabilidad en [`TRAZABILIDAD.md`](TRAZABILIDAD.md); decisiones, riesgos y respuestas del dueño en [`DECISIONES.md`](DECISIONES.md); registro de ejecución en [`REGISTRO.md`](REGISTRO.md); evidencia en `evidence/M<NN>.md`; notas de relevo, propuestas y evidencia cruda en `work/`.

## Validación

- **Veredicto del plan:** listo (fecha 2026-11-28, revisiones 3: 1 inicial + 2 revalidaciones)
- **Aprobación:** aprobado por Ariel Salazar Hinojosa (2026-11-29)
- **Veredicto de la implementación:** verificado (fecha 2026-11-29, 2 revisiones independientes de un máximo de 2. Ronda 1 sobre `668b154`: 1 bloqueante, 4 no bloqueantes y 2 preguntas, todo corregido o resuelto en `1541583`, `4999c64`, `73a984c` y `c492c2a`. Ronda 2 sobre `c492c2a`: 0 bloqueantes, 6 no bloqueantes y 1 pregunta, todo corregido o resuelto en `d3ce46f`, `b166a17` y `626547a`. Suite final: 1750 tests, `OK (skipped=8)`. PR #21 con 15/15 jobs verdes en la corrida `46242337025`.)

## Preguntas sin resolver

Ninguna.

## Leyenda

⚪ pendiente · 🟡 en progreso · 🟢 completado · 🔴 bloqueado

## Milestones

**Tabla: Milestones**

| Milestone | Estado | Depende de | ACs | Oleada | Lote | Unidad |
|---|---|---|---|---|---|---|
| [M01 — Modelo interno y backend Apple Mail](M01-modelo-y-apple-mail.md) | 🟢 | — | AC-82 (Apple Mail), AC-84 (Apple Mail) | 1 | 1 | contribuye |
| [M02 — Backend Outlook clásico (`PR_CONVERSATION_ID`)](M02-backend-outlook.md) | 🟢 | — | AC-82 (Outlook), AC-84 (Outlook tabla/COM) | 1 | 1 | contribuye |
| [M03 — Núcleo, `--group-by thread`, ayuda CLI y documentación sincronizada](M03-nucleo-cli-y-docs.md) | 🟢 | M01, M02 | AC-82 (núcleo/CLI), AC-83 (núcleo/Apple Mail) | 2 | 1 | contribuye |
| [M04 — Plugins, multi-driver, Outlook `--group-by thread` y seguridad](M04-plugins-outlook-y-seguridad.md) | 🟢 | M03 | AC-82 (plugins), AC-83 (Outlook/plugins/multi-driver), AC-84 (Outlook `--limit 0`) | 3 | 2 | contribuye |
| [M05 — Servidor MCP y documentación de interfaces](M05-mcp-e-interfaces.md) | 🟢 | M03 | — (criterios sin ID: `tools/list`, docs) | 3 | 2 | la completa con M04 |

## Dependencias y oleadas

**Figura: Grafo de dependencias**

```mermaid
graph LR
  M01["M01 Apple Mail y modelo"] --> M03["M03 núcleo, CLI y docs"]
  M02["M02 Outlook backend"] --> M03
  M03 --> M04["M04 plugins, Outlook E2E y seguridad"]
  M03 --> M05["M05 MCP e interfaces"]
```

- **Oleada 1:** M01 y M02 en paralelo, cada uno en su worktree; sus alcances de escritura son disjuntos.
- **Oleada 2:** M03 solo, tras integrar M01 y M02 en el lote 1: actualiza `search.py`, `cli.py`, `SKILL.md`, los README, los tests de campos/agrupación y los goldens de `show` en un solo paso para mantener `DOC-10` y `DOC-11` en verde (D-04).
- **Oleada 3:** M04 y M05 en paralelo, cada uno en su worktree; sus alcances de escritura son disjuntos.

## Propiedad de archivos

- **M01:** `src/mailquery/backends/base.py`, `src/mailquery/backends/apple_mail.py`, `tests/fixtures/make_fixtures.py`, `tests/test_backends.py`.
- **M02:** `src/mailquery/backends/outlook.py`, `tests/fakes/outlook.py`, `tests/test_outlook.py`.
- **M03:** `src/mailquery/search.py`, `src/mailquery/cli.py`, `skills/mailquery/SKILL.md`, `README.md`, `README.es.md`, `tests/test_fields.py`, `tests/test_group_count.py`, `tests/test_search.py` (solo `MESSAGE_KEYS` y `ShowTest.SHOW_KEYS`), `tests/test_outlook.py` (solo `_SHOW_FIELDS`), `tests/test_smoke.py` (solo `_check_full_list_shape`), `tests/fixtures/expected/show_*.json`, `tests/fixtures/expected/outlook/show*.json`.
- **M04:** `tests/fakes/plugin.py`, `tests/test_multidriver.py`, `tests/test_outlook.py`, `tests/test_content_wiring.py`.
- **M05:** `tests/test_mcp_server.py`, `docs/INTERFACES.md`, `tests/test_integration.py`.
- **Cada milestone:** su brief y sus archivos de `work/`.
- **Orquestador (documentos compartidos):** los de la lista de `REGLAS.md`.

## Protocolo de lanzamiento

1. **Antes de lanzar.** Ningún milestone se lanza si el veredicto del plan no es listo, si "Preguntas sin resolver" tiene entradas o si el plan no está aprobado. El orquestador comprueba que la fase 0 de `INTEGRACION.md` está 🟢, que las dependencias del milestone están 🟢 e integradas en la rama de su lote y que el lote anterior está integrado; crea o resetea el worktree del milestone al tip del lote y toma la línea base de la suite.
2. **Contexto.** El subagente recibe su brief, `REGLAS.md`, el commit base y la línea base de la suite; copia esos dos datos en su brief en su primer commit. Lee `CLAUDE.md`, `REGLAS.md` y su brief enteros, y después los rangos que el brief cita. No lee este plan ni la unidad entera.
3. **Entrega.** Commits en la rama del milestone, con `work/M<NN>-evidencia.md` (evidencia cruda), `work/M<NN>-propuestas.md` (cambios para documentos compartidos y transición de estado propuesta) y, si releva, `work/M<NN>-handoff.md`. El mensaje final es el índice que fija `CLAUDE.md`: cita las rutas y no pega esos archivos.
4. **Semáforos.** El subagente cambia los de las fases de su brief al empezar (🟡) y al terminar (🟢) cada fase, o 🔴 con el motivo. El orquestador cambia el del milestone en la tabla de milestones (🟡 al lanzar, 🟢 al cerrar su gate, 🔴 al bloquearse) y el de cada fase de `INTEGRACION.md` al abrirla y cerrarla.
5. **Cierre del milestone.** El orquestador verifica con los gates, `git diff --stat` y búsquedas dirigidas; escribe `evidence/M<NN>.md` a partir de la evidencia cruda; aplica las propuestas a los documentos compartidos; quita las marcas `[pendiente]` y `[por actualizar]` de `docs/tests/` que el milestone resuelve; integra en el lote con `--no-ff`; sincroniza la tabla de milestones, `TRAZABILIDAD.md` y `REGISTRO.md`.
6. **Defectos y huecos.** Un defecto hallado tras el cierre devuelve el milestone a 🟡 y se anota en `REGISTRO.md`. Una contradicción o un hueco vuelve al orquestador antes de improvisar; la respuesta del dueño se anota en `DECISIONES.md` y en el brief.
7. **Relanzamientos.** Según `CLAUDE.md`; cada uno se anota en `REGISTRO.md`.
