---
aliases: ["Sección 17", "Comportamiento ante errores"]
tags: [prd]
---

## 17. Comportamiento ante errores

Comunes a todos los plugins (los propios de cada plataforma están en §12.6; los de configuración en §15.3, los de `show` en §12.4 y los de `attachment` en §12.11):

**Tabla: Comportamiento ante errores comunes a todos los plugins**

| Situación | Comportamiento |
|-----------|----------------|
| Fecha inválida o futura | Se ordena por lo que informe el cliente; se reporta ISO 8601. Una fecha nula, ≤ 0 o no representable se reporta como `null` y la consulta continúa. `new` ignora los mensajes con fecha nula, no representable o futura (§12.3). |
| Cero resultados | Exit 0 con `count: 0` (no es error). |
| Lock ocupado | Un comando de datos reintenta tomar el lock de ejecución con pausas crecientes según `[runtime.lock]`: por defecto 5 reintentos, con pausas de 150, 300, 600, 1200 y 2400 ms (4,65 s en total; RF-89). Si sigue ocupado después del último reintento, `E_LOCKED`, exit 5, con el hint `still held after <R> retries: <ruta>; retry later ([runtime.lock] in ~/.mailquery/config.toml sets the retries)`. Con `retries = 0`, un solo intento y `E_LOCKED` con el hint `wait for the running invocation to finish and retry (the harness should only retry exit code 5)`. También `E_LOCKED`, exit 5, cuando otro proceso mantiene bloqueada la caché de ids nativos más de 5 s, con el mensaje y el hint de RF-80. |
| Cliente ocupado de forma transitoria | `apple_mail` y `outlook`: reintento único; si persiste, `E_CLIENT_BUSY` (exit 5) en ambos (en `apple_mail` el bloqueo del `Envelope Index` llega como `Reason.BUSY` y puede llevar `plugin_code`). Un plugin que informa `busy` ⇒ `E_CLIENT_BUSY` (exit 5) sin reintento del núcleo. |
| Outlook cerrado (Windows) | `E_CLIENT_NOT_RUNNING`, exit 6; nunca se lanza. |
| Plugin declarado incompatible o no disponible | En `search`, `new` y `mailboxes`, si queda algún plugin sano, se registra el fallo, se emite `W_PLUGIN_UNAVAILABLE` y el comando continúa con `exit 0`; si todos fallan, `ok: false` con `errors[]` y el código del primer fallo. En `show`/`attachment` dirigido a un `uid` de ese plugin o en `doctor`, falla o se reporta según §12.8 y §12.11 (RF-114). Un driver no instalado siguen siendo `E_DRIVER_UNKNOWN` (exit 2). |
| Llamada a Outlook colgada más de 30 s (Windows) | RF-31. |
| Operación de un driver que supera el timeout (30 s de metadatos, `[commands.attachments].timeout_seconds` por adjunto extraído) | `E_CLIENT_TIMEOUT` (exit 3), sin reintento automático; staging limpio (RNF-21). |
| `state.json` corrupto o con uids inválidos | `E_STATE_CORRUPT` (§11.2). |
| Uid que ya no existe (rebuild del índice en macOS; mensaje movido en Windows) | `new` es tolerante (cursor por fecha); `show` debe repetir la búsqueda. |
| Disco lleno al escribir estado | Exit 1; el cursor previo queda intacto (escritura atómica). |

---
