# M01 — Propuestas al orquestador

## Estado propuesto

🟢. Las cinco fases del brief están cerradas, la suite completa da los mismos totales
que la línea base y no se tocó `src/`.

## `docs/tests/`

- Ningún grupo nuevo ni caso retirado.
- Los casos cuyo objeto es la salida por defecto de `show` quedan como estaban, sin
  `[por actualizar]`, porque su esperado cambia en M03: UT-FLD-04.04, UT-FLD-07.01,
  UT-CW-06.01, UT-SNI-01.01, UT-SR-11.01 y UT-SR-17.02. Todos están ya marcados
  `[por actualizar]` en la fase 0 salvo UT-SR-11.01 y UT-SR-17.02, que conviene añadir
  a la lista de marcas cuando M03 los cambie.
- Sin cambios en `docs/tests/` por este milestone.

## Unidad de cambio

- Sin cambios: M01 es un refactor de tests sin comportamiento nuevo.

## Para M03 y M04

- M03: la lista de tests dejados para la fila mínima está en `work/M01-evidencia.md`.
- M04: `tests/show_helpers.py` debe quedarse solo con la forma `messages[]` y adaptar
  `run_show_message` a la forma que devuelva `run_show`.