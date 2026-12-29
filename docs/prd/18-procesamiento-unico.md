---
aliases: ["Sección 18", "Procesamiento único e idempotencia"]
tags: [prd]
---

## 18. Procesamiento único e idempotencia

**Caso revisado:** un correo nuevo leído hoy que sigue sin leer mañana, ¿se vuelve a procesar?

**Respuesta:** con el diseño actual, **no**, en ninguna de las dos plataformas. El procesamiento único lo da el cursor de `new`, no el estado de lectura:

1. `new` consulta, para cada plugin sano, `date_received >= (cursors["<driver>"].last_date_received - lookback)`, excluye los uids del anillo de ese driver y emite los mensajes.
2. Al terminar (sin `--peek`), el cursor de cada plugin sano avanza al máximo emitido y sus uids pasan a su anillo; el cursor de un plugin no disponible, no declarado o fallido se conserva intacto (RF-115).
3. El mensaje puede seguir sin leer, marcarse no leído de nuevo o cambiar de flags: `new` no vuelve a mirarlo porque su fecha quedó por debajo del cursor.

Por tanto, el re-procesamiento **solo** aparece si una tarea consulta por estado (`search --unread`, `search --flagged`): esas consultas son fotos del estado actual y repetir es intencional. Para tareas de "procesar una vez", la primitiva es `new`.

**Riesgos y mitigaciones:**

**Tabla: Riesgos y mitigaciones del procesamiento único**

| Riesgo | Efecto | Mitigación |
|--------|--------|------------|
| Borrar/recrear `~/.mailquery/state.json` | Primera corrida: `new` vuelve a emitir la ventana `[más reciente − lookback, más reciente]` (§12.3) | Aceptado por el dueño del producto; `doctor` avisa si el estado no existe; usar `--peek` para pruebas |
| Cambiar `[commands.new].lookback` | Aplica en la siguiente corrida; si se amplía, pueden re-emitirse mensajes que ya salieron del anillo | Aceptado por el dueño del producto |
| Rebuild del índice de Mail (macOS) | Cambian los uid; la fecha se mantiene | El cursor usa la fecha; el anillo solo dedupe el solape |
| Mensaje movido a otra carpeta del alcance dentro de la ventana de lookback (Windows) | Su `EntryID` cambia y, con él, su `uid`; puede re-emitirse una vez | Aceptado y documentado; el harness puede deduplicar por `message_id` si lo necesita |
| Correos con fecha muy anterior al lookback | Podrían no emitirse por `new` | `lookback` de 10 min (configurable) cubre relojes/colas; para backfill usar `search --since` |
| Añadir una carpeta nueva a la config | `new` no emite sus correos históricos | Esperado: usar `search` para el histórico |
| Cambiar la config entre ejecuciones | Declarar o quitar cuentas cambia el alcance; hay un cursor independiente por driver | Documentado: quitar una cuenta deja de leerla y conserva su cursor; añadirla no backfillea (usar `search --since`) |
| Plugin temporalmente no disponible | Su cursor no avanza y los demás plugins sanos sí; si se recupera, continúa desde su marca sin perder mensajes | El cursor por driver y la degradación parcial con `W_PLUGIN_UNAVAILABLE` lo garantizan (RF-114, RF-115) |

**Decisión (confirmada por el usuario):** cursor de `new` como primitiva de procesamiento único. **No** se añade un set persistente de "ya notificados": crecería sin límite, sería frágil ante rebuilds y duplicaría la función del cursor (sobreingeniería para este caso).

---
