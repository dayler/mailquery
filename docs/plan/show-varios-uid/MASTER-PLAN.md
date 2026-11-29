# Plan — Varios mensajes por llamada y fila mínima en show

- **Unidad:** `docs/changes/show-varios-uid.md` (el plan la completa).
- **Rama de la unidad:** `feature/show-varios-uid`, creada desde `develop`.
- **Archivos del plan:** reglas para subagentes en [`REGLAS.md`](REGLAS.md); fases, lotes, presupuesto y gates en [`INTEGRACION.md`](INTEGRACION.md); trazabilidad en [`TRAZABILIDAD.md`](TRAZABILIDAD.md); decisiones, riesgos y respuestas del dueño en [`DECISIONES.md`](DECISIONES.md); registro de ejecución en [`REGISTRO.md`](REGISTRO.md); evidencia en `evidence/M<NN>.md`; notas de relevo, propuestas y evidencia cruda en `work/`.

## Validación

- **Veredicto del plan:** listo (2026-11-28, 1 revisión independiente de un máximo de 3; 0 bloqueantes, 9 no bloqueantes y 4 preguntas, todas corregidas en el plan sin preguntas al dueño)
- **Aprobación:** aprobado por Ariel Salazar Hinojosa (2026-11-28)
- **Veredicto de la implementación:** verificado (fecha 2026-11-29, 2 revisiones independientes de un máximo de 2. Ronda 1 sobre `e298dda`: 3 bloqueantes, 7 no bloqueantes y 0 preguntas, corregidos en `64b2c48` y `f27c6dc`. Ronda 2 sobre `f27c6dc`: 0 bloqueantes, 6 no bloqueantes y 1 pregunta, corregidos en `75faebc` y `aa94d07`; Q-01 se acepta como limitación documentada. Suite final: 1849 tests, `OK (skipped=8)`. Matriz del PR verde, 15/15 jobs, en la corrida `46261424916`.)

## Preguntas sin resolver

Ninguna.

## Leyenda

⚪ pendiente · 🟡 en progreso · 🟢 completado · 🔴 bloqueado

## Milestones

**Tabla: Milestones**

| Milestone | Estado | Depende de | ACs | Oleada | Lote | Unidad |
|---|---|---|---|---|---|---|
| [M01 — Preparación de los tests de `show`](M01-preparacion-tests.md) | 🟢 | — | — (refactor de tests) | 1 | 1 | contribuye |
| [M02 — Uid completo en los warnings de un mensaje](M02-uid-en-warnings.md) | 🟢 | M01 | AC-91 (textos de los warnings) | 2 | 1 | contribuye |
| [M03 — Fila mínima y `body_truncated`](M03-fila-minima.md) | 🟢 | M02 | AC-89, AC-48, AC-35 | 3 | 1 | contribuye |
| [M04 — Varios uids en `show`](M04-varios-uids.md) | 🟢 | M03 | AC-85 (macOS), AC-86, AC-87, AC-88, AC-91 (orden), AC-92 | 4 | 2 | contribuye |
| [M05 — Varios uids con Outlook y con plugins](M05-outlook-plugins.md) | 🟢 | M04 | AC-85 (Windows), AC-68 | 5 | 2 | contribuye |
| [M06 — `uid` de `show` en el servidor MCP](M06-mcp.md) | 🟢 | M04 | AC-90, AC-72, AC-73 | 5 | 2 | contribuye |
| [M07 — Documentación](M07-documentacion.md) | 🟢 | M04 | — (documentos consumidores) | 5 | 2 | la completa con M05 y M06 |

- **Lote 2 cerrado:** M04 a M07 integrados en `feature/show-varios-uid-lote-2` y el lote en la rama de la unidad; `develop` (`0c9ab0a`) integrado en la rama; fase 3 cerrada con la conciliación del PRD y la matriz verde del PR.

## Dependencias y oleadas

**Figura: Grafo de dependencias**

```mermaid
graph LR
  M01[M01 tests] --> M02[M02 warnings]
  M02 --> M03[M03 fila mínima]
  M03 --> M04[M04 varios uids]
  M04 --> M05[M05 Outlook y plugins]
  M04 --> M06[M06 MCP]
  M04 --> M07[M07 documentación]
```

- **Oleadas 1 a 4:** M01, M02, M03 y M04, de una en una: comparten `src/mailquery/search.py` o los archivos de tests que leen la salida de `show` (D-11).
- **Oleada 5:** M05, M06 y M07 en paralelo, cada uno en su worktree; sus alcances de escritura son disjuntos.

## Propiedad de archivos

- **M01:** `tests/show_helpers.py` (nuevo) y los archivos de tests de su brief, solo en las lecturas de la salida de `show`.
- **M02:** `src/mailquery/search.py`; `tests/test_search.py`, `tests/test_outlook.py`, `tests/test_multidriver.py`, `tests/test_show_native_id.py` y los demás tests y goldens que su brief lista.
- **M03:** `src/mailquery/search.py`; `tests/test_fields.py` y los demás tests y goldens que su brief lista.
- **M04:** `src/mailquery/cli.py`, `src/mailquery/search.py`, `tests/show_helpers.py`; `tests/test_cli.py` y los demás tests y goldens que su brief lista.
- **M05:** `src/mailquery/cli.py`, `src/mailquery/search.py`, `tests/test_outlook.py`, `tests/test_multidriver.py`, `tests/test_show_native_id.py`, `tests/fakes/plugin.py`.
- **M06:** `src/mailquery/mcp_server.py`, `tests/test_mcp_server.py`.
- **M07:** `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`, `docs/recipes/01-new-mail-digest.md`, `docs/recipes/02-search-invoices.md`, `tests/test_integration.py`.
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
