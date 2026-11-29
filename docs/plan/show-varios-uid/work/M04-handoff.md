# M04 — Nota de relevo (cerrada)

**Estado:** cerrado. El relevo se retomó el 2026-11-29 sobre `df3207b` y M04, M05, M06,
M07, la conciliación del PRD y los SMOKE de la fase 3 están completos; el detalle está en
`evidence/M04.md` a `evidence/M07.md`.

## Lo que decía esta nota y cómo se resolvió

1. **Parser** con `nargs="+"` y reordenado previo del argv de `show` para los uids entre
   opciones: hecho en `_reorder_show_argv` y `_show_selection`.
2. **Validación previa** en el orden `--fields`, número de uids y formato: hecho en
   `_show_selection`, con el prefijo de un driver no instalado como fallo por uid.
3. **Duplicados, orden, una ejecución, fallos por uid y de la llamada, tope de cuerpo**:
   hechos en `_show_call` y en `run_show`.
4. **Salida con `messages[]`, `failed[]` y `not_delivered[]`**, sin `message` ni `count`:
   hecha, con los warnings de la llamada primero y `event=end` con `count`.
5. **`tests/show_helpers.py` estricto** y `run_show_message` adaptado: hecho.
6. **UT-CLI-16 con sus 22 casos** y los tests y goldens existentes a la forma nueva:
   hecho, con 8 goldens regenerados.
