# Post-mortem — ejecución `empaquetado-init-config`

**Fecha:** 2026-12-06
**Registro histórico:** análisis de telemetría de la corrida de agentes que implementó el plan `empaquetado-init-config` (PR #34, integrado en `develop` en `4ff6c12`). Nombra un plan pasado como evento; no constituye requisito ni justificación vigente.

---

## 1. Resumen de la ejecución

Frecuencia: **one-off** (sin tareas programadas en `CronList`). Instantánea tomada al cierre de la ejecución del plan (antes de los turnos del propio análisis post-mortem en la sesión lead `3965e16d`).

**Tabla: Resumen del run `empaquetado-init-config`**

| Métrica | Valor |
|---|---|
| Sesiones (lead + subagentes headless) | 12 (1 lead + 11 hijos) |
| Profundidad de delegación | 1 (sin sub-delegación) |
| Modelos | Lead: `token-plan/auto` (luego `deepseek-v4.1-flash-1017`, `glm-5.3`, `qwen3.8-max`); implementadores M01–M09: `deepseek-v4.1-flash-1017`; reconciliadores: `deepseek-v4-pro` |
| Frecuencia | One-off (sin jobs periódicos) |
| Tiempo de pared (lead) vs. suma activa | 4,70 h pared (281,7 min) / 7,90 h suma de sesiones (28 452 s; hijos 192,5 min, ~26 min ahorrados por paralelismo M03∥M04 y M05∥M06) |
| Llamadas LLM (dedup por `message.id`) | 1 094 (lead: 376; hijos: 718) |
| Prompt total (`input` + `cache_read` + `cache_write`) | **152 602 835** (lead: 76,81 M = 50,3 %; hijos: 75,79 M = 49,7 %) |
| — Input no cacheado | 3 149 395 (2,1 % del prompt) |
| — Cache read | 149 453 440 (**97,9 %** de acierto de caché) |
| — Cache write | 0 |
| Output total | 749 539 (lead: 216 024; hijos: 533 515) |
| Peak de contexto | Lead: **396 841**; hijos: 4 de 11 superaron 150k (máx. M07 con 182 131) |

---

## 2. Desglose por sesión

Todas las métricas provienen de `session-telemetry.py --harness qwen` (deduplicado por último `message.id` y con `input_tokens` descompuesto en no-cacheado + `cache_read`). Los roles fueron verificados contra `LOG.md` y las marcas de tiempo de cada sesión. Límites de referencia: `calls ≤ 100`, `peak ≤ 150 000`.

**Tabla: Desglose de telemetría por sesión**

| Sesión | Rol | Modelo | Calls | Input (k) | Cache read (M) | Prompt (M) | Output (k) | Peak (k) | Dur. (min) | Límite |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `3965e16d` | lead | `auto`→otros | 376 | 1 784,2 | 75,03 | 76,81 | 216,0 | 396,8 | 281,7 | ALERT |
| `70EF80B1` | M01 | `deepseek-v4.1-flash-1017` | 32 | 69,7 | 1,65 | 1,72 | 24,8 | 69,8 | 9,1 | ok |
| `77C769FA` | M02 | `deepseek-v4.1-flash-1017` | 55 | 73,2 | 4,34 | 4,41 | 46,6 | 115,4 | 16,7 | ok |
| `D12E5A0A` | M03 | `deepseek-v4.1-flash-1017` | 37 | 63,0 | 2,63 | 2,69 | 33,2 | 98,5 | 6,3 | ok |
| `3C9C47F5` | M04 | `deepseek-v4.1-flash-1017` | 42 | 140,5 | 4,66 | 4,80 | 49,9 | 155,2 | 13,2 | ALERT |
| `8EFC50F2` | M05 | `deepseek-v4.1-flash-1017` | 48 | 101,7 | 3,79 | 3,89 | 58,8 | 115,9 | 19,7 | ok |
| `1912E320` | M06 | `deepseek-v4.1-flash-1017` | 96 | 126,7 | 8,82 | 8,95 | 46,7 | 137,7 | 24,3 | ok |
| `1752D086` | M07 | `deepseek-v4.1-flash-1017` | 95 | 170,5 | 11,57 | 11,74 | 71,6 | 182,1 | 21,1 | ALERT |
| `16E16629` | M08 | `deepseek-v4.1-flash-1017` | 95 | 161,3 | 11,01 | 11,17 | 76,3 | 172,3 | 23,8 | ALERT |
| `B422ABD1` | M09 | `deepseek-v4.1-flash-1017` | 72 | 136,3 | 6,87 | 7,01 | 55,2 | 149,0 | 18,4 | ok |
| `7AF47DA5` | reconciler-1 | `deepseek-v4-pro` | 80 | 186,6 | 11,32 | 11,51 | 37,0 | 175,3 | 23,1 | ALERT |
| `343EE3C0` | reconciler-2 | `deepseek-v4-pro` | 66 | 135,6 | 7,77 | 7,90 | 33,5 | 146,0 | 16,7 | ok |
| **Total** | **12 sesiones** | — | **1 094** | **3 149,4** | **149,45** | **152,60** | **749,5** | **396,8** | **474,2** *(suma)* | **5 ALERT** |

Ningún subagente excedió el presupuesto de 100 llamadas (máx. M06 con 96); los 4 ALERT en hijos fueron exclusivamente por `peak > 150k`.

---

## 3. Causas raíz cuantificadas

1. **`token-plan/auto` bloqueó la auto-compactación con 70 errores `HTTP 400` (`tool_choice`) — fuga indirecta de ~43–49 M de prompt.**
   - En los logs de segmentos de `3965e16d`, `auto` usó una ventana efectiva de **128 000 tokens** (`context_usage_ratio = input_tokens / 128000`) y disparó `compression.progress` con `trigger: "auto"` desde las `19:24:07` (llamada #77, ~102k tokens).
   - Los **70 intentos** fallaron con el mismo `HTTP 400 invalid_parameter_error`: `"auto does not support parameter(s): tool_choice; please remove them and try again"`. El subagente fork de compactación envía `tool_choice` para forzar salida solo-texto y el endpoint `auto` lo rechaza antes de inferir.
   - **Costo directo = 0 tokens** (`input_tokens: 0, output_tokens: 0` en los 70 eventos `fork.agent.completed`).
   - **Costo indirecto = ~43–49 M de prompt:** al no compactarse nunca, las siguientes **255 llamadas en `auto`** corrieron sin comprimir (de 103k hasta 396,8k, media ~272k/llamada) y consumieron **69,4 M de los 73,6 M** totales de `auto` (94 %). Contenidas a ~80–100k habrían costado ~20–26 M. Ese sobreconsumo de historial sin compactar llevó al agotamiento de cuota (`HTTP 429 insufficient_quota`, Model Studio) a las `23:07`, abortando un turno de 28 iteraciones y 414 s que hubo que repetir.

2. **Sesión de orquestador monolítica (376 llamadas en 4,7 h) — 50,3 % del prompt del run.**
   - Ejecutar los 3 lotes, 9 integraciones, 2 conciliaciones y diagnósticos de CI en una única sesión hace crecer el costo cuadráticamente con el número de turnos porque cada petición reenvía el historial completo.
   - Se descartó fuga por outputs grandes: sobre 427 resultados de herramientas en el lead, `p50 = 0,3 kB`, `p90 = 2,4 kB`, máximo `14,3 kB` (0 resultados >100 kB); las 10 corridas de suite del lead se redirigieron a log y las relecturas de archivo fueron mínimas (`LOG.md` ×2, `config_writer.py` ×2). **La fuga fue la longitud del historial sin rotar ni compactar.**

3. **Cuatro subagentes por encima del límite de 150k (`M04` 155k, `M07` 182k, `M08` 172k, `reconciler-1` 175k).**
   - `M07` y `M08` cargaron briefs de ~600 líneas de código nuevo con 95 llamadas cada uno (11,7 M y 11,2 M de prompt); `reconciler-1` partió el catálogo de criterios en dos archivos (80 llamadas, 11,5 M).
   - Al reforzar disciplina de lectura y acotamiento en los cierres siguientes, `M09` quedó en 149,0k (72 llamadas) y `reconciler-2` en 146,0k (66 llamadas).

4. **Por qué la cifra percibida fue "~182 M" vs. los 152,6 M reales.**
   - En el formato de Qwen, `usage.input_tokens` **ya incluye** `cache_read_input_tokens` (0 de 422 mensajes en el lead tienen `input_tokens < cache_read`). Sumar `input_tokens + cache_read` duplica casi 2× el consumo (~158 M solo en el lead).
   - Además, los totales de cuota del proveedor agregan todas las sesiones activas del mismo día fuera de este run. La métrica exacta del run es **152,6 M de prompt** (97,9 % cache read, **3,15 M de input nuevo real** y 750 k de output).

---

## 4. Plan de acción mecánico

1. **No usar `token-plan/auto` como modelo del orquestador.** Fijar el lead a un modelo concreto que soporte `tool_choice` en el fork de compactación (verificado: `deepseek-flash` compactó correctamente de forma manual en esta misma sesión).
2. **Rotar la sesión del orquestador por lote con `/handoff`.** Al cerrar cada lote (o al acercarse a ~120–150 llamadas en el lead), abrir una sesión nueva con un handoff de ≤40 líneas en lugar de arrastrar un historial único de >350 llamadas.
3. **Partir en dos cualquier brief que supere ~400 líneas de código nuevo** (o un archivo nuevo completo + pruebas extensas) y tratar cualquier `ALERT` de `peak > 150k` en `session-telemetry.py` como disparador efectivo de partición para el trabajo restante.
4. **Contabilizar costos exclusivamente con `session-telemetry.py --harness qwen`** (que deduplica por `message.id` y evita sumar `cache_read` encima de `input_tokens`), nunca sumando campos crudos del JSONL.
5. **Validar cuota disponible del proveedor antes de runs multi-lote** y aislar el modelo del lead del pool compartido cuando sea posible.

---

## 5. Notas técnicas verificadas sobre rotación y delegación (`qwen 1.0.0-preview.2`)

Verificaciones experimentales hechas con agentes dummy sobre la CLI instalada para sustentar el punto 2 del plan de acción:

**Tabla: Límites y mecanismos de delegación verificados**

| Mecanismo / opción | Resultado verificado | Implicación para ejecuciones multi-lote |
|---|---|---|
| Tool nativo `Agent` | Profundidad fija = **1** (`NO_AGENT_TOOL` en nivel 1) | Un sub-lead lanzado con `Agent` no puede lanzar subagentes con `Agent`. |
| `--max-subagent-depth` / `model.maxSubagentDepth` | **No soportados** (el flag devuelve `unknown option`; el campo en `--settings` se ignora sin efecto) | No hay configuración para subir el tope de profundidad del tool `Agent`. |
| `/coordinate` (Agent Teams, experimental) | Profundidad **1**; el lead sigue acumulando mensajes | Útil para corregir teammates vivos con `SendMessage`, pero no elimina el crecimiento de historial del lead ni permite sub-leads. |
| `Workflow` (script JS) | Profundidad **1**, orquestación en JavaScript (**0 historial LLM** entre etapas) | Mejor opción integrada cuando las olas y compuertas son deterministas. |
| `qwen -p` vía `Bash` | Verificado hasta **5 / 5 niveles** (`D1→D5_OK`) | Permite sub-leads reales; usar **profundidad fija = 2 en ancho** (coordinador ligero → sub-lead limpio por lote → implementadores), evitando encadenar lotes en profundidad. |

**Operación de `/handoff` entre lotes:**
- **Modo interactivo:** al cerrar cada lote, ejecutar `/handoff` (escribe un resumen temporal ≤40 líneas y copia el prompt de carga al portapapeles), hacer `/clear` en la sesión y pegar para arrancar el siguiente lote con historial en cero.
- **Modo autónomo (`--continue`):** sin `/clear` ni intervención humana; cada sub-lead de lote escribe el handoff al terminar y muere, y el coordinador despacha el siguiente sub-lead limpio (`qwen -p`) con ese archivo.

