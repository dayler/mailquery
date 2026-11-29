# Evidencia — Fase 3 Cierre (conciliación y comprobación real)

Redactada por el orquestador.

## Lectura de solo lectura de un `Envelope Index` real de macOS (D-08)

- Se copió el archivo real a `/tmp` y se abrió con `mode=ro`; el store original no se modificó.
- La tabla `messages` tiene la columna `conversation_id` (32 columnas en la tabla).
- 66.756 mensajes; ninguno con `conversation_id` `NULL`, `0` o `-1` en este equipo.
- 1.634 conversaciones con más de un mensaje y 107 conversaciones presentes a la vez en un `INBOX` y en una carpeta de enviados (`Sent%20Messages`), con el mismo `conversation_id`.
- Los valores son enteros en el rango 1–73.649, que se emiten en decimal.
- Conclusión: recibidos y enviados de un mismo hilo comparten `messages.conversation_id`, como exige la unidad. Este equipo no aporta casos de los centinelas `NULL`, `0` y `-1`; se mantienen como supuesto documentado (R-01) y su tratamiento está cubierto por `UT-BE-05.02` sobre el fixture. No hace falta desviación aprobada.

## SMOKE (D-09)

Los grupos SMOKE se ejecutan en la suite de este equipo contra el correo real (`SMOKE-NEW.11: 20 messages in the last week`, `SMOKE-ATT-AM`, `SMOKE-MCP`); los de Outlook real se saltan por no haber Outlook clásico en macOS y quedan anotados en `REGISTRO.md`.

## Conciliación

- `docs/changes/agrupar-por-conversacion.md` pasa a `conciliado (2026-11-29)`: 21 filas de conciliación en `conciliado`, checklist completo, documentos consumidores sin `pendiente`.
- PRD actualizado en 18 archivos; versión del documento 2.10; historial y próximos IDs libres al día (`AC-85`).
- `-k doc_14` y `-k doc_15` verdes; búsqueda de los textos obsoletos de `CL-06` sin resultados.
