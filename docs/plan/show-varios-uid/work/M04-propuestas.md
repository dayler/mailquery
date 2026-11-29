# M04 — Propuestas al orquestador

## Estado propuesto

🟢. Las cinco fases están cerradas; la suite completa da 1805 tests con `OK (skipped=10)` y
UT-CLI-16 pasa solo.

## `docs/tests/`

- Quitar `[pendiente]` de UT-CLI-16 (hecho al cerrar).
- Quitar `[por actualizar]` de TC-01.08 a .10, TC-02.04/.05, TC-03.01, UT-SNI-01.01/.02,
  OL-36.01, UT-MD-07.02, UT-ATC-01.01 y ajustar la redacción de TC-01.07, TC-02.03 y
  UT-SR-11.01 (hecho).
- Quedan para M06 UT-MCP-04.04 y UT-MCP-06.03, y para M07 DOC-01.05 y DOC-04.01.

## Unidad de cambio

- RC-04, RC-11, RC-13 a RC-19, RC-23, RC-29 y RC-30 pasan a `implementado` cuando M07
  cierre los documentos consumidores.
- Sin desviaciones de los textos que fija la unidad: la ayuda y el epílogo son los del
  brief (D-10, D-20).

## Para M05, M06 y M07

- M05: los casos de Outlook y de plugins de varios uids van sobre `run_show` por uid con
  el orquestador de `cli.py`; `_apply_show_scope` y `_validate_show_native_ids` ya
  resuelven el scope y la parte nativa por uid.
- M06: el parser ya expone `uid` con `nargs="+"`, así que el esquema de `show` sale
  `array` de `string`; `build_argv` debe emitir `--` y un argumento por elemento.
- M07: los README, la skill, `docs/INTERFACES.md` y las recetas siguen nombrando
  `message`, la fila completa y `W_BODY_TRUNCATED`.
