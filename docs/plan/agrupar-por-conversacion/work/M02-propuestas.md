# Propuestas — M02

## Cambios en documentos compartidos

1. `docs/tests/outlook-data.md`: quitar la marca `[pendiente]` de `OL-37.01` a `OL-37.04` (los tests existen y pasan).
2. `docs/changes/agrupar-por-conversacion.md`: `RC-12` sigue `pendiente`; M02 aporta la parte de Outlook y cierra cuando M01 y M03 hayan cerrado.

## Transición de estado propuesta

- M02: 🟡 → 🟢.
- Fase 1 de `INTEGRACION.md`: sigue 🟡 (M03, M04 y M05 pendientes).
- Lote 1: sigue abierto hasta integrar M01, M02 y M03.

## Notas para el orquestador

- `src/mailquery/backends/outlook_com.py` no cambia: la lectura usa `Columns.Add`, `Table.GetArray` y `PropertyAccessor.GetProperty`.
- No hay goldens nuevos ni modificados en este milestone.
