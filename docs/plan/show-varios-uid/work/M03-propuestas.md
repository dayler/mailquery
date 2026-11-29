# M03 — Propuestas al orquestador

## Estado propuesto

🟢. Las cuatro fases están cerradas; la suite completa da 1787 tests con
`OK (skipped=9)` (el noveno es un salto condicional de SMOKE sobre el store real).

## `docs/tests/`

- Quitar `[pendiente]` de UT-FLD-09 (hecho al cerrar).
- Quitar `[por actualizar]` y ajustar la redacción de UT-SR-11.01, UT-SR-11.08,
  UT-SR-17.02, UT-CW-06.01, UT-CW-08.04, UT-FLD-04.01, UT-FLD-04.04, UT-FLD-07.01,
  UT-FLD-08.03, TC-01.07 y TC-02.03 (hecho).
- Siguen marcados los casos de M04 (forma `messages[]`, `message.uid`,
  `show --help`), M06 (`uid` como `array`) y M07 (documentos consumidores):
  UT-ATC-01.01, DOC-01.05, DOC-04.01, UT-SNI-01.01, UT-SNI-01.02, OL-36.01,
  UT-MD-07.02, UT-MCP-04.04, UT-MCP-06.03 y TC-03.01.

## Unidad de cambio

- RC-06, RC-07, RC-25, RC-27 y RC-28 (fila mínima, fin de `W_BODY_TRUNCATED`,
  truncado) siguen `pendiente` hasta que M07 ponga al día los documentos consumidores.

## Para M04

- `show` devuelve hoy `{"message", "warnings"}` con el mensaje ya con la fila mínima;
  M04 añade `messages[]`, `failed[]` y `not_delivered[]`.
- La ayuda de `--fields` sigue describiendo la fila completa: M04 la sustituye.
