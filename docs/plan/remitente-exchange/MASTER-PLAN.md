# Plan — Dirección del usuario como remitente o destinatario de Exchange en Outlook

- **Unidad:** `docs/changes/remitente-exchange.md` (el plan la completa).
- **Rama de la unidad:** `feature/remitente-exchange`, creada desde `develop`.
- **Archivos del plan:** reglas para subagentes en [`REGLAS.md`](REGLAS.md); fases, lotes, presupuesto y gates en [`INTEGRACION.md`](INTEGRACION.md); trazabilidad en [`TRAZABILIDAD.md`](TRAZABILIDAD.md); decisiones, riesgos y respuestas del dueño en [`DECISIONES.md`](DECISIONES.md); registro de ejecución en [`REGISTRO.md`](REGISTRO.md); evidencia en `evidence/M<NN>.md`; notas de relevo, propuestas y evidencia cruda en `work/`.

## Validación

- **Veredicto del plan:** listo (fecha 2026-11-28, revisiones 2)
- **Aprobación:** aprobado (Ariel Salazar Hinojosa, 2026-11-29)
- **Veredicto de la implementación:** verificado (fecha 2026-11-29, 1 revisión independiente, 0 bloqueantes, 8 no bloqueantes y 1 pregunta, todo corregido o resuelto en `b5589ea`, `62ca318` y `563c4e0`; suite final `1761 tests, OK (skipped=8)` — dos pruebas SMOKE fallaron por la escritura concurrente de otra sesión en `~/.mailquery` y pasan al repetirlas solas; matriz del PR 15/15 en la corrida `46249576061`)

## Preguntas sin resolver

Ninguna.

## Leyenda

⚪ pendiente · 🟡 en progreso · 🟢 completado · 🔴 bloqueado

## Milestones

**Tabla: Milestones**

| Milestone | Estado | Depende de | ACs | Oleada | Lote | Unidad |
|---|---|---|---|---|---|---|
| [M01 — Lista blanca COM y doble de Outlook](M01-whitelist-y-doble.md) | 🟢 | — | CR-09 | 1 | 1 | contribuye |
| [M02 — Resolución de identidad Exchange en el driver](M02-resolucion-identidad-outlook.md) | 🟢 | M01 | CR-01 (driver), CR-02, CR-03, CR-04, CR-05, CR-07 (driver), CR-08 | 2 | 1 | contribuye |
| [M03 — Comandos CLI, gate de solo lectura y regresión](M03-comandos-gate-y-regresion.md) | 🟢 | M02 | CR-01 (CLI), CR-06, CR-07 (CLI), CR-10, CR-11 | 3 | 1 | la completa |

## Dependencias y oleadas

**Figura: Grafo de dependencias**

```mermaid
graph LR
  M01["M01 whitelist y doble"] --> M02["M02 driver Outlook"]
  M02 --> M03["M03 CLI, solo lectura y regresión"]
```

- **Oleadas 1 a 3:** M01, M02 y M03 en serie: M02 depende del proxy y del doble de M01, M03 verifica el driver completo de M02, y los tres editan `tests/test_outlook.py` (D-05).

## Propiedad de archivos

- **M01:** `src/mailquery/backends/outlook_com.py`, `tests/fakes/outlook.py`, `tests/test_outlook.py` (solo `OL-01`).
- **M02:** `src/mailquery/backends/outlook.py`, `tests/test_outlook.py` (solo `OL-16`).
- **M03:** `tests/test_outlook.py` (`OL-16` CLI y `OL-30`), `tests/fakes/outlook.py` (solo si el barrido de `OL-30` necesita un item del usuario sin SMTP).
- **Cada milestone:** su brief y sus archivos de `work/`.
- **Orquestador (documentos compartidos):** los de la lista de `REGLAS.md`.

## Protocolo de lanzamiento

1. **Antes de lanzar.** Ningún milestone se lanza si el veredicto del plan no es listo, si "Preguntas sin resolver" tiene entradas o si el plan no está aprobado. El orquestador comprueba que la fase 0 de `INTEGRACION.md` está 🟢 y que la dependencia del milestone está 🟢 e integrada en la rama del lote; crea o resetea el worktree del milestone al tip del lote y toma la línea base de la suite.
2. **Contexto.** El subagente recibe su brief, `REGLAS.md`, el commit base y la línea base de la suite; copia esos dos datos en su brief en su primer commit. Lee `CLAUDE.md`, `REGLAS.md` y su brief enteros, y después los rangos que el brief cita. No lee este plan ni la unidad entera.
3. **Entrega.** Commits en la rama del milestone, con `work/M<NN>-evidencia.md` (evidencia cruda), `work/M<NN>-propuestas.md` (cambios para documentos compartidos y transición de estado propuesta) y, si releva, `work/M<NN>-handoff.md`. El mensaje final es el índice que fija `CLAUDE.md`: cita las rutas y no pega esos archivos.
4. **Semáforos.** El subagente cambia los de las fases de su brief al empezar (🟡) y al terminar (🟢) cada fase, o 🔴 con el motivo. El orquestador cambia el del milestone en la tabla de milestones (🟡 al lanzar, 🟢 al cerrar su gate, 🔴 al bloquearse) y el de cada fase de `INTEGRACION.md` al abrirla y cerrarla.
5. **Cierre del milestone.** El orquestador verifica con los gates, `git diff --stat` y búsquedas dirigidas; escribe `evidence/M<NN>.md` a partir de la evidencia cruda; aplica las propuestas a los documentos compartidos; quita las marcas `[pendiente]` y `[por actualizar]` de `docs/tests/` que el milestone resuelve; integra en el lote con `--no-ff`; sincroniza la tabla de milestones, `TRAZABILIDAD.md` y `REGISTRO.md`.
6. **Defectos y huecos.** Un defecto hallado tras el cierre devuelve el milestone a 🟡 y se anota en `REGISTRO.md`. Una contradicción o un hueco vuelve al orquestador antes de improvisar; la respuesta del dueño se anota en `DECISIONES.md` y en el brief.
7. **Relanzamientos.** Según `CLAUDE.md`; cada uno se anota en `REGISTRO.md`.
