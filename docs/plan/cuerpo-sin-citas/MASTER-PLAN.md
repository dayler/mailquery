# Plan — Cuerpo sin texto citado en show, search y new

- **Unidad:** `docs/changes/cuerpo-sin-citas.md` (el plan la completa).
- **Rama de la unidad:** `feature/cuerpo-sin-citas`, creada desde `develop` (una vez conciliada `show-varios-uid`).
- **Archivos del plan:** reglas para subagentes en [`REGLAS.md`](REGLAS.md); fases, lotes, presupuesto y gates en [`INTEGRACION.md`](INTEGRACION.md); trazabilidad en [`TRAZABILIDAD.md`](TRAZABILIDAD.md); decisiones, riesgos y respuestas del dueño en [`DECISIONES.md`](DECISIONES.md); registro de ejecución en [`REGISTRO.md`](REGISTRO.md); evidencia en `evidence/M<NN>.md`; notas de relevo, propuestas y evidencia cruda en `work/`.

## Validación

- **Veredicto del plan:** listo (2026-11-28, 3 revisiones independientes de un máximo de 3; 0 bloqueantes, 3 no bloqueantes en la última ronda, 0 preguntas)
- **Aprobación:** aprobado por Ariel Salazar Hinojosa (2026-11-29)
- **Veredicto de la implementación:** verificado (fecha 2026-11-29, 1 revisión independiente: 2 bloqueantes (AC-100 truncado en el PRD y siete definiciones duplicadas en `output.py`), 12 no bloqueantes y 1 pregunta, todo corregido o resuelto en `cee4f4b`. Suite final: 1897 tests, `OK (skipped=8)`. PRD 2.13 conciliado; matriz del PR verde, 15/15 jobs, en la corrida `46273621601`.)

## Preguntas sin resolver

Ninguna.

## Leyenda

⚪ pendiente · 🟡 en progreso · 🟢 completado · 🔴 bloqueado

## Milestones

**Tabla: Milestones**

| Milestone | Estado | Depende de | ACs | Oleada | Lote | Unidad |
|---|---|---|---|---|---|---|
| [M01 — Primitivas de marcado de citas en HTML y texto plano](M01-marcado-citas.md) | 🟢 | — | AC-94 (marcas), AC-95, AC-96 (HTML), AC-97 (marcas y prefijos), AC-98 (marcas), AC-100 | 1 | 1 | contribuye |
| [M02 — Motor de corte, marcadores, A2 por segmento y truncado seguro](M02-motor-corte.md) | 🟢 | M01 | AC-93 (A2 y corte), AC-94 (marcadores), AC-96 (`<hr>` sin prueba + envolvente), AC-97 (decisión), AC-98 (decisión), AC-99, AC-100 (corte texto plano), AC-102 (truncado) | 2 | 1 | contribuye |
| [M03 — Segmentos y pruebas de respuesta en Apple Mail y Outlook](M03-backends-nativos.md) | 🟢 | M01 | AC-93 (plataformas), AC-96 (pruebas nativas) | 2 | 1 | contribuye |
| [M04 — Integración en el núcleo y CLI (`--keep-quoted`)](M04-nucleo-cli.md) | 🟢 | M02, M03 | AC-93, AC-96 (flujo completo), AC-97 (flujo completo), AC-99, AC-101, AC-102, AC-103 (CLI), AC-104, AC-89, AC-92 | 3 | 2 | contribuye |
| [M05 — Plugins (`plugin_api = 1`) y servidor MCP (`keep_quoted`)](M05-plugins-mcp.md) | 🟢 | M04 | AC-103 (MCP), AC-105 | 4 | 2 | contribuye |
| [M06 — Documentación](M06-documentacion.md) | 🟢 | M04 | AC-104 (paridad documental), AC-92, RF-73 (documentos consumidores) | 4 | 2 | la completa con M05 |

## Dependencias y oleadas

**Figura: Grafo de dependencias**

```mermaid
graph LR
  M01[M01 marcado citas] --> M02[M02 motor corte]
  M01 --> M03[M03 backends nativos]
  M02 --> M04[M04 núcleo y CLI]
  M03 --> M04
  M04 --> M05[M05 plugins y MCP]
  M04 --> M06[M06 documentación]
```

- **Oleada 1:** M01.
- **Oleada 2:** M02 y M03 en paralelo, cada uno en su worktree; sus alcances de escritura son disjuntos.
- **Oleada 3:** M04 (integra los segmentos y el motor de corte en `search.py` y `cli.py`).
- **Oleada 4:** M05 y M06 en paralelo, cada uno en su worktree; sus alcances de escritura son disjuntos.

## Propiedad de archivos

- **M01:** `src/mailquery/output.py`, `tests/test_content.py`, `tests/fixtures/quotes/` (fixtures anonimizados nuevos).
- **M02:** `src/mailquery/output.py`, `tests/test_content.py`.
- **M03:** `src/mailquery/backends/base.py`, `src/mailquery/emlx.py`, `src/mailquery/backends/apple_mail.py`, `src/mailquery/backends/outlook.py`, `tests/fakes/outlook.py`, `tests/test_body_sources.py`, `tests/test_emlx.py`, `tests/test_outlook.py`.
- **M04:** `src/mailquery/search.py`, `src/mailquery/cli.py`, `tests/test_search.py`, `tests/test_fields.py`, `tests/test_content_wiring.py`, `tests/test_cli.py`, `tests/test_outlook.py` (actualizaciones de `_SHOW_FIELDS` y `OL-20`), `tests/test_integration.py` (solo goldens y lecturas afectadas por `quoted_chars`), `tests/fixtures/expected/`.
- **M05:** `src/mailquery/mcp_server.py` (si hiciera falta), `tests/test_mcp_server.py`, `tests/test_multidriver.py`, `tests/fakes/plugin.py`.
- **M06:** `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`, `docs/recipes/01-new-mail-digest.md`, `docs/recipes/02-search-invoices.md`, `docs/security/threat-model.md`, `tests/test_integration.py` (solo grupo `DOC-22` y actualizaciones de `DOC-01`/`DOC-04` si corresponde).
- **Cada milestone:** su brief y sus archivos de `work/`.
- **Orquestador (documentos compartidos):** los de la lista de `REGLAS.md`.

## Protocolo de lanzamiento

1. **Antes de lanzar.** Ningún milestone se lanza si el veredicto del plan no es listo, si "Preguntas sin resolver" tiene entradas o si el plan no está aprobado. El orquestador comprueba que la fase 0 de `INTEGRACION.md` está 🟢 (incluida la conciliación previa de `show-varios-uid`, D-01), que las dependencias del milestone están 🟢 e integradas en la rama de su lote y que el lote anterior está integrado; crea o resetea el worktree del milestone al tip del lote y toma la línea base de la suite.
2. **Contexto.** El subagente recibe su brief, `REGLAS.md`, el commit base y la línea base de la suite; copia esos dos datos en su brief en su primer commit. Lee `CLAUDE.md`, `REGLAS.md` y su brief enteros, y después los rangos que el brief cita. No lee este plan ni la unidad entera.
3. **Entrega.** Commits en la rama del milestone, con `work/M<NN>-evidencia.md` (evidencia cruda), `work/M<NN>-propuestas.md` (cambios para documentos compartidos y transición de estado propuesta) y, si releva, `work/M<NN>-handoff.md`. El mensaje final es el índice que fija `CLAUDE.md`: cita las rutas y no pega esos archivos.
4. **Semáforos.** El subagente cambia los de las fases de su brief al empezar (🟡) y al terminar (🟢) cada fase, o 🔴 con el motivo. El orquestador cambia el del milestone en la tabla de milestones (🟡 al lanzar, 🟢 al cerrar su gate, 🔴 al bloquearse) y el de cada fase de `INTEGRACION.md` al abrirla y cerrarla.
5. **Cierre del milestone.** El orquestador verifica con los gates, `git diff --stat` y búsquedas dirigidas; escribe `evidence/M<NN>.md` a partir de la evidencia cruda; aplica las propuestas a los documentos compartidos; quita las marcas `[pendiente]` y `[por actualizar]` de `docs/tests/` que el milestone resuelve; integra en el lote con `--no-ff`; sincroniza la tabla de milestones, `TRAZABILIDAD.md` y `REGISTRO.md`.
6. **Defectos y huecos.** Un defecto hallado tras el cierre devuelve el milestone a 🟡 y se anota en `REGISTRO.md`. Una contradicción o un hueco vuelve al orquestador antes de improvisar; la respuesta del dueño se anota en `DECISIONES.md` y en el brief.
7. **Relanzamientos.** Según `CLAUDE.md`; cada uno se anota en `REGISTRO.md`.
