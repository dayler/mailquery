# Plan — Salida compacta (--compact y MCP) y campo mailbox como cadena

- **Unidad:** `docs/changes/salida-compacta.md` (el plan la completa).
- **Rama de la unidad:** `feature/salida-compacta`, creada desde `develop` (una vez conciliada `show-varios-uid`).
- **Archivos del plan:** reglas para subagentes en [`REGLAS.md`](REGLAS.md); fases, lotes, presupuesto y gates en [`INTEGRACION.md`](INTEGRACION.md); trazabilidad en [`TRAZABILIDAD.md`](TRAZABILIDAD.md); decisiones, riesgos y respuestas del dueño en [`DECISIONES.md`](DECISIONES.md); registro de ejecución en [`REGISTRO.md`](REGISTRO.md); evidencia en `evidence/M<NN>.md`; notas de relevo, propuestas y evidencia cruda en `work/`.

## Validación

- **Veredicto del plan:** listo (2026-11-28, 2 revisiones independientes de un máximo de 3; ronda 1: 3 bloqueantes y 5 no bloqueantes corregidos; ronda 2: 0 bloqueantes, 3 no bloqueantes corregidos y 1 rechazado)
- **Aprobación:** aprobado por Ariel Salazar Hinojosa (2026-11-29)
- **Veredicto de la implementación:** verificado (fecha 2026-11-29, 1 revisión independiente: 0 bloqueantes, 15 no bloqueantes y 1 pregunta —el cambio del ancla `RC-11` de `tope-de-bytes`, aprobado por el lead como desviación equivalente—, todo corregido o resuelto en `4222464`. Suite final: 1922 tests, `OK (skipped=8)`. PRD 2.14 conciliado; matriz del PR verde, 15/15 jobs, en la corrida `46279747964`.)

## Preguntas sin resolver

Ninguna.

## Leyenda

⚪ pendiente · 🟡 en progreso · 🟢 completado · 🔴 bloqueado

## Milestones

**Tabla: Milestones**

| Milestone | Estado | Depende de | ACs | Oleada | Lote | Unidad |
|---|---|---|---|---|---|---|
| [M01 — Campo `mailbox` como cadena y `--group-by mailbox`](M01-mailbox-cadena.md) | 🟢 | — | AC-106, AC-107 | 1 | 1 | contribuye |
| [M02 — Flag global `--compact` y serialización compacta en CLI](M02-compact-cli.md) | 🟢 | — | AC-108, AC-75 (ayuda CLI) | 1 | 1 | contribuye |
| [M03 — Salida compacta automática en el servidor MCP](M03-compact-mcp.md) | 🟢 | M02 | AC-109, AC-71, AC-72, AC-73 | 2 | 1 | contribuye |
| [M04 — Documentación](M04-documentacion.md) | 🟢 | M01, M02 | AC-75 (docs), documentos consumidores | 2 | 1 | la completa con M03 |

## Dependencias y oleadas

**Figura: Grafo de dependencias**

```mermaid
graph LR
  M01[M01 mailbox cadena] --> M04[M04 documentación]
  M02[M02 --compact CLI] --> M03[M03 MCP compacto]
  M02 --> M04
```

- **Oleada 1:** M01 y M02 en paralelo, cada uno en su worktree; sus alcances de escritura son disjuntos.
- **Oleada 2:** M03 y M04 en paralelo, cada uno en su worktree; sus alcances de escritura son disjuntos.

## Propiedad de archivos

- **M01:** `src/mailquery/search.py`, `tests/test_fields.py`, `tests/test_group_count.py`, `tests/test_search.py`, `tests/test_outlook.py`, `tests/test_multidriver.py`, `tests/test_content_wiring.py`, `tests/test_integration.py` (solo goldens y aserciones de `mailbox`), `tests/fixtures/expected/`.
- **M02:** `src/mailquery/output.py`, `src/mailquery/cli.py`, `tests/test_output.py`, `tests/test_cli.py`, `tests/test_doctor.py`.
- **M03:** `src/mailquery/mcp_server.py`, `tests/test_mcp_server.py`.
- **M04:** `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`, `tests/test_integration.py` (solo grupo `DOC-23` y actualizaciones de `DOC-01`/`DOC-04`).
- **Cada milestone:** su brief y sus archivos de `work/`.
- **Orquestador (documentos compartidos):** los de la lista de `REGLAS.md`.

## Protocolo de lanzamiento

1. **Antes de lanzar.** Ningún milestone se lanza si el veredicto del plan no es listo, si "Preguntas sin resolver" tiene entradas o si el plan no está aprobado. El orquestador comprueba que la fase 0 de `INTEGRACION.md` está 🟢 (incluida la conciliación previa de `show-varios-uid`, D-01) y que las dependencias del milestone están 🟢 e integradas en la rama del lote; crea o resetea el worktree del milestone al tip del lote y toma la línea base de la suite.
2. **Contexto.** El subagente recibe su brief, `REGLAS.md`, el commit base y la línea base de la suite; copia esos dos datos en su brief en su primer commit. Lee `CLAUDE.md`, `REGLAS.md` y su brief enteros, y después los rangos que el brief cita. No lee este plan ni la unidad entera.
3. **Entrega.** Commits en la rama del milestone, con `work/M<NN>-evidencia.md` (evidencia cruda), `work/M<NN>-propuestas.md` (cambios para documentos compartidos y transición de estado propuesta) y, si releva, `work/M<NN>-handoff.md`. El mensaje final es el índice que fija `CLAUDE.md`: cita las rutas y no pega esos archivos.
4. **Semáforos.** El subagente cambia los de las fases de su brief al empezar (🟡) y al terminar (🟢) cada fase, o 🔴 con el motivo. El orquestador cambia el del milestone en la tabla de milestones (🟡 al lanzar, 🟢 al cerrar su gate, 🔴 al bloquearse) y el de cada fase de `INTEGRACION.md` al abrirla y cerrarla.
5. **Cierre del milestone.** El orquestador verifica con los gates, `git diff --stat` y búsquedas dirigidas; escribe `evidence/M<NN>.md` a partir de la evidencia cruda; aplica las propuestas a los documentos compartidos; quita las marcas `[pendiente]` y `[por actualizar]` de `docs/tests/` que el milestone resuelve; integra en el lote con `--no-ff`; sincroniza la tabla de milestones, `TRAZABILIDAD.md` y `REGISTRO.md`.
6. **Defectos y huecos.** Un defecto hallado tras el cierre devuelve el milestone a 🟡 y se anota en `REGISTRO.md`. Una contradicción o un hueco vuelve al orquestador antes de improvisar; la respuesta del dueño se anota en `DECISIONES.md` y en el brief.
7. **Relanzamientos.** Según `CLAUDE.md`; cada uno se anota en `REGISTRO.md`.
