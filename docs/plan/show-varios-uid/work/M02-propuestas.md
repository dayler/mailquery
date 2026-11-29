# M02 — Propuestas al orquestador

## Estado propuesto

🟢. Las cuatro fases están cerradas; la suite completa da 1778 tests con
`OK (skipped=8)` y los cuatro grupos nuevos pasan solos.

## `docs/tests/`

- Quitar `[pendiente]` de UT-SR-18, OL-39, UT-MD-09 y UT-SNI-02 (hecho por el
  orquestador al cerrar).
- Quitar `[por actualizar]` de TC-01.08, TC-01.09, TC-01.10, TC-02.04 y TC-02.05: sus
  goldens se regeneraron en este milestone y vuelven a coincidir con el código (hecho).
- Quedan `[por actualizar]` UT-SR-11.08, UT-CW-06.01, UT-CW-08.04, UT-FLD-04.01,
  UT-FLD-04.04, UT-FLD-07.01, UT-SNI-01.01, UT-SNI-01.02, OL-36.01, UT-MD-07.02,
  UT-MCP-04.04, UT-MCP-06.03, TC-01.07, TC-02.03, TC-03.01, UT-ATC-01.01, DOC-01.05 y
  DOC-04.01, que resuelven M03, M04, M06 y M07.
- Observación para el cierre: las filas de OL-39 hablan de `new`, pero el `lookback`
  máximo de `new` es `1d` y los items del doble de Outlook están fechados días atrás, así
  que el caso comprueba `show` y `search --fields snippet`; el camino de `new` queda
  cubierto por UT-SR-18.02, .03 y .04.

## Unidad de cambio

- RC-24 y RC-26 (uid en los warnings y textos de S/MIME) siguen `pendiente` hasta que M07
  ponga al día los documentos consumidores.
- Sin desviaciones de texto: los warnings salen como fija la unidad.

## Para M03 y M04

- M03: quitar `W_BODY_TRUNCATED` del cuerpo y pasar a la fila mínima; los tests y goldens
  de la fila por defecto están listados en `work/M01-evidencia.md`.
- M04: `run_show` ya devuelve `{"message", "warnings"}` con los warnings de la llamada
  primero; el orquestador de varios uids puede reutilizar esa separación.