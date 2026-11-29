# Propuestas — M01

## Cambios en documentos compartidos

1. `docs/tests/state-backends.md`: quitar la marca `[pendiente]` de `UT-BE-05.01`, `UT-BE-05.02` y `UT-BE-05.03` (los tests existen y pasan).
2. `docs/changes/agrupar-por-conversacion.md`: `RC-11` y `RC-12` siguen `pendiente`; M01 aporta la parte de `MessageRow` y de Apple Mail, y cierran cuando M02 (Outlook) y M03 (núcleo, CLI y documentación) hayan cerrado.

## Transición de estado propuesta

- M01: 🟡 → 🟢.
- Fase 1 de `INTEGRACION.md`: sigue 🟡 (M03, M04 y M05 pendientes).
- Lote 1: sigue abierto hasta integrar M01, M02 y M03.

## Notas para el orquestador

- `src/mailquery/store.py` no cambia, como exige AC-84.
- No hay goldens nuevos ni modificados en este milestone.
