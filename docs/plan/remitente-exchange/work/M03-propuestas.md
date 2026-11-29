# Propuestas — M03

## Documentos compartidos

**Tabla: Cambios propuestos para documentos compartidos**

| Archivo | Cambio | Motivo |
|---|---|---|
| `docs/tests/outlook-data.md` | Quitar `[pendiente]` de `OL-16.10` y `OL-16.11` | Los dos casos existen y pasan. |
| `docs/tests/outlook-runtime.md` | Quitar `[por actualizar]` de `OL-30.01` y reflejar el barrido con la regla 2 | El barrido alcanza `Account.CurrentUser`, `Recipient.EntryID` y `NameSpace.CompareEntryIDs` con 0 asignaciones y 0 mutaciones. |
| `TRAZABILIDAD.md` | Marcar cubiertos `CR-01`, `CR-06`, `CR-07`, `CR-10` y `CR-11` | Casos verdes y suite completa. |
| `docs/changes/remitente-exchange.md` | `RC-01` a `RC-03` a `implementado`; documentos consumidores `docs/tests/outlook-data.md` y `docs/tests/outlook-runtime.md` a `actualizado`; unidad a `implementado` | Fase 3 del plan. |

## Transición de estado propuesta

- M03: 🟡 → 🟢. Fases 1 a 4 en 🟢; suite sin fallos nuevos; ningún golden cambió; diff dentro del alcance.
