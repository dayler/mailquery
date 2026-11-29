# Plan — Tope de bytes por respuesta

- **Unidad:** `docs/changes/tope-de-bytes.md` (el plan la completa).
- **Rama de la unidad:** `feature/tope-de-bytes`, creada desde `develop` (una vez conciliadas `show-varios-uid` y `salida-compacta`).
- **Archivos del plan:** reglas para subagentes en [`REGLAS.md`](REGLAS.md); fases, lotes, presupuesto y gates en [`INTEGRACION.md`](INTEGRACION.md); trazabilidad en [`TRAZABILIDAD.md`](TRAZABILIDAD.md); decisiones, riesgos y respuestas del dueño en [`DECISIONES.md`](DECISIONES.md); registro de ejecución en [`REGISTRO.md`](REGISTRO.md); evidencia en `evidence/M<NN>.md`; notas de relevo, propuestas y evidencia cruda en `work/`.

## Validación

- **Veredicto del plan:** listo (fecha 2026-11-29, revisiones 1 de un máximo de 3; 0 bloqueantes aceptados — V-01 rechazado como precondición de ejecución ya cubierta por Fase 0 🔴 / D-01 — y 4 no bloqueantes corregidos)
- **Aprobación:** aprobado por Ariel Salazar Hinojosa (2026-11-29)
- **Veredicto de la implementación:** verificado (fecha 2026-11-29, 1 revisión independiente: 1 bloqueante (la parte `new` de AC-115 sin test), 7 no bloqueantes y 1 pregunta, todo corregido o resuelto. Suite final: 1960 tests, `OK (skipped=8)`. PRD 2.15 conciliado; versión `3.0.0a5`; matriz del PR con 15/15 jobs verdes en la corrida `46293950817`, sobre `5b9b82a`.)

## Preguntas sin resolver

Ninguna.

## Leyenda

⚪ pendiente · 🟡 en progreso · 🟢 completado · 🔴 bloqueado

## Milestones

**Tabla: Milestones**

| Milestone | Estado | Depende de | ACs | Oleada | Lote | Unidad |
|---|---|---|---|---|---|---|
| [M01 — CLI, medición UTF-8 y `--max-bytes` en `search` y `new`](M01-cli-medicion-search-new.md) | 🟢 | — | AC-110 (macOS CLI y `--compact`), AC-111, AC-112, AC-113, AC-115 (`search`, `--group-by`, `new`), AC-116 (CLI y `--help`), AC-52 | 1 | 1 | contribuye |
| [M02 — `--max-bytes` en `show`](M02-show-max-bytes.md) | 🟢 | M01 | AC-114, AC-115 (`show`) | 2 | 1 | contribuye |
| [M03 — Paridad en Outlook y servidor MCP](M03-outlook-y-mcp.md) | 🟢 | M01 | AC-110 (Windows y `mcp serve`), AC-116 (MCP) | 2 | 1 | contribuye |
| [M04 — Documentación de `--max-bytes`](M04-documentacion.md) | 🟢 | M01 | — (documentos consumidores, `--help` y textos obsoletos de CL-06) | 2 | 1 | la completa con M02 y M03 |

## Dependencias y oleadas

**Figura: Grafo de dependencias**

```mermaid
graph LR
  M01["M01 CLI, medición, search y new"] --> M02["M02 show --max-bytes"]
  M01 --> M03["M03 Outlook y MCP"]
  M01 --> M04["M04 documentación"]
```

- **Oleada 1:** M01 en solitario; introduce `--max-bytes` en el parser y la validación previa de `search`, `new` y `show`, los helpers de serialización y medición UTF-8 exacta, y el corte en `search` (plano y `--group-by`) y `new`.
- **Oleada 2:** M02, M03 y M04 en paralelo, cada uno en su worktree; sus alcances de escritura son disjuntos.

## Propiedad de archivos

- **M01:** `src/mailquery/output.py`, `src/mailquery/cli.py`, `src/mailquery/search.py`, `tests/test_search.py`, `tests/test_group_count.py`, `tests/test_cli.py`.
- **M02:** `src/mailquery/search.py`, `tests/test_search.py`.
- **M03:** `tests/test_outlook.py`, `tests/test_mcp_server.py` (`src/mailquery/mcp_server.py` solo si el generador necesitara ajuste).
- **M04:** `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `tests/test_integration.py`.
- **Cada milestone:** su brief y sus archivos de `work/`.
- **Orquestador (documentos compartidos y cierre):** los de la lista de `REGLAS.md`, más `src/mailquery/__init__.py` en fase 3 (incremento de pre-release a `3.0.0a5`, D-02).

## Protocolo de lanzamiento

1. **Antes de lanzar.** Ningún milestone se lanza si el veredicto del plan no es listo, si "Preguntas sin resolver" tiene entradas o si el plan no está aprobado. El orquestador comprueba que la fase 0 de `INTEGRACION.md` está 🟢 (dependencias `show-varios-uid` y `salida-compacta` conciliadas en `develop`, D-01), que las dependencias del milestone están 🟢 e integradas en la rama del lote y que la línea base está tomada; crea o resetea el worktree del milestone al tip del lote.
2. **Contexto.** El subagente recibe su brief, `REGLAS.md`, el commit base y la línea base de la suite; copia esos dos datos en su brief en su primer commit. Lee `CLAUDE.md`, `REGLAS.md` y su brief enteros, y después los rangos que el brief cita. No lee este plan ni la unidad entera.
3. **Entrega.** Commits en la rama del milestone, con `work/M<NN>-evidencia.md` (evidencia cruda), `work/M<NN>-propuestas.md` (cambios para documentos compartidos y transición de estado propuesta) y, si releva, `work/M<NN>-handoff.md`. El mensaje final es el índice que fija `CLAUDE.md`: cita las rutas y no pega esos archivos.
4. **Semáforos.** El subagente cambia los de las fases de su brief al empezar (🟡) y al terminar (🟢) cada fase, o 🔴 con el motivo. El orquestador cambia el del milestone en la tabla de milestones (🟡 al lanzar, 🟢 al cerrar su gate, 🔴 al bloquearse) y el de cada fase de `INTEGRACION.md` al abrirla y cerrarla.
5. **Cierre del milestone.** El orquestador verifica con los gates, `git diff --stat` y búsquedas dirigidas; escribe `evidence/M<NN>.md` a partir de la evidencia cruda; aplica las propuestas a los documentos compartidos; quita las marcas `[pendiente]` y `[por actualizar]` de `docs/tests/` que el milestone resuelve; integra en el lote con `--no-ff`; sincroniza la tabla de milestones, `TRAZABILIDAD.md` y `REGISTRO.md`.
6. **Defectos y huecos.** Un defecto hallado tras el cierre devuelve el milestone a 🟡 y se anota en `REGISTRO.md`. Una contradicción o un hueco vuelve al orquestador antes de improvisar; la respuesta del dueño se anota en `DECISIONES.md` y en el brief.
7. **Relanzamientos.** Según `CLAUDE.md`; cada uno se anota en `REGISTRO.md`.
