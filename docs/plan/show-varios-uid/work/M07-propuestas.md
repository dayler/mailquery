# M07 — Propuestas al orquestador

## Estado propuesto

🟢. Suite completa 1832 tests, `OK (skipped=10)`; DOC-21 y las recetas verdes.

## `docs/tests/` y unidad

- Quitar `[pendiente]` de DOC-21 y `[por actualizar]` de DOC-01.05 y DOC-04.01 (hecho).
- Documentos consumidores de la unidad: todos `actualizado` salvo
  `docs/config.example.toml` y `docs/security/threat-model.md`, que siguen `sin cambio`
  (hecho).
- Filas de conciliación RC-24 a RC-26, RC-04, RC-11, RC-13 a RC-19, RC-23, RC-29, RC-30,
  RC-09, RC-10 y RC-08: pasan a `implementado` en la conciliación de la fase 3, no aquí.

## Para la fase 3

- La conciliación del PRD es el último commit de la rama de la unidad, según
  `docs/changes/PROTOCOLO.md`, con la búsqueda de CL-06 en el PRD y en los documentos
  consumidores.
- Los SMOKE se ejecutan donde haya cliente real; en este equipo hay Apple Mail, así que
  los SMOKE de macOS corren y los de Outlook se anotan como saltados por plataforma.
